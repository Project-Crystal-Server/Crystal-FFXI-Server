/*
===========================================================================

  Copyright (c) 2026 Project Crystal Dev Team

  This program is free software: you can redistribute it and/or modify
  it under the terms of the GNU General Public License as published by
  the Free Software Foundation, either version 3 of the License, or
  (at your option) any later version.

  This program is distributed in the hope that it will be useful,
  but WITHOUT ANY WARRANTY; without even the implied warranty of
  MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
  GNU General Public License for more details.

  You should have received a copy of the GNU General Public License
  along with this program.  If not, see http://www.gnu.org/licenses/

===========================================================================
*/

#include "common/database.h"
#include "common/logging.h"
#include "common/settings.h"
#include "common/timer.h"
#include "common/utils.h"
#include "map/entities/char_entity.h"
#include "map/enums/chat_message_type.h"
#include "map/map_session.h"
#include "map/packets/basic.h"
#include "map/packets/c2s/0x015_pos.h"
#include "map/packets/s2c/0x017_chat_std.h"
#include "map/utils/moduleutils.h"

#include <algorithm>
#include <cmath>
#include <deque>
#include <optional>
#include <unordered_map>

using namespace std::chrono_literals;

namespace
{

constexpr size_t kReportUpdates = 10;   // updates averaged in the log
constexpr size_t kSpeedUpdates  = 3;    // updates before a slower speed counts, as the client hears about it late
constexpr float  kMaxCredit     = 3.0f; // seconds of running
constexpr float  kSendInterval  = 0.4f; // seconds between a PS2 client's updates by its own clock. Lag makes it longer, never shorter
constexpr float  kMaxSendCredit = 3.0f; // seconds of updates that may arrive in one burst
constexpr auto   kMoveGrace     = 3s;   // after an event, a zone-in or a server-side move
constexpr auto   kWarnPause     = 8s;   // time to react to the warning

enum class Mode : uint8
{
    Off     = 0,
    LogOnly = 1,
    Warn    = 2,
    Kick    = 3,
};

struct Update
{
    float seconds{};
    float moved{};
    float speed{}; // what the server allowed at the time
};

struct State
{
    std::deque<Update>               updates{}; // newest last
    float                            credit{ kMaxCredit };
    float                            sendCredit{ kMaxSendCredit };
    uint32                           sinceReport{};
    std::optional<timer::time_point> lastUpdate{};
    timer::time_point                ignoreUntil{};
    timer::time_point                ignoreMovesUntil{}; // the update rate still counts
    bool                             warned{};           // until they log out

    // Start over once the pause ends. Never shortens a pause that is already running.
    void pause(const timer::time_point now, const timer::duration length)
    {
        updates.clear();
        credit      = kMaxCredit;
        sendCredit  = kMaxSendCredit;
        sinceReport = 0;
        lastUpdate.reset();
        ignoreUntil = std::max(ignoreUntil, now + length);
    }
};

// Yalms per second. The client moves Speed / 10, and twice that when mounted. GetSpeed() is what it was last sent.
// Never below base speed: a player who was just slowed keeps running until the client hears about it.
auto clientSpeed(const CCharEntity* PChar) -> float
{
    const float speed = PChar->GetSpeed() / 10.0f * (PChar->isMounted() ? 2.0f : 1.0f);
    return std::max({ speed, settings::get<float>("map.BASE_SPEED") / 10.0f, 1.0f });
}

struct Summary
{
    float speed{};       // yalms per second
    float rate{};        // updates per second
    float largestMove{}; // yalms
};

auto summarize(const std::deque<Update>& updates) -> Summary
{
    float seconds = 0.0f;
    float moved   = 0.0f;
    float largest = 0.0f;
    for (const auto& update : updates)
    {
        seconds += update.seconds;
        moved += update.moved;
        largest = std::max(largest, update.moved);
    }

    seconds = std::max(seconds, 0.001f);
    return { moved / seconds, static_cast<float>(updates.size()) / seconds, largest };
}

} // namespace

// Flags players who cover more ground per second of server time than their speed allows. PS2 clients are also flagged for
// sending updates faster than their send timer should, which shows a sped-up client even while the player stands still.
// Goes by server time, since a sped-up client's own clock runs fast too.
class SpeedCheck : public CPPModule
{
    std::unordered_map<uint32, State> states_;

    void OnInit() override
    {
    }

    void OnCharZoneIn(CCharEntity* PChar) override
    {
        auto& state = states_[PChar->id];
        if (!PChar->arrivedByZoning)
        {
            state = {}; // a new login starts clean
        }

        state.pause(timer::now(), kMoveGrace);
    }

    // A warning follows the player from zone to zone
    void OnCharZoneOut(CCharEntity* PChar) override
    {
        const auto it = states_.find(PChar->id);
        if (it != states_.end() && !it->second.warned)
        {
            states_.erase(it);
        }
    }

    // WPOS and WPOS2: the server is moving this player
    void OnPushPacket(CCharEntity* PChar, const std::unique_ptr<CBasicPacket>& packet) override
    {
        const auto type = packet->getType();
        if ((type == 0x05B || type == 0x065) && packet->ref<uint32>(0x10) == PChar->id)
        {
            states_[PChar->id].pause(timer::now(), kMoveGrace);
        }
    }

    // Runs before the packet is processed, so PChar->loc.p is still the previous position
    auto OnIncomingPacket(MapSession* PSession, CCharEntity* PChar, CBasicPacket& data) -> bool override
    {
        if (data.getType() != static_cast<uint16>(GP_CLI_COMMAND_POS::packetId))
        {
            return false;
        }

        const auto mode = static_cast<Mode>(settings::get<uint8>("map.SPEED_CHECK_MODE"));
        if (mode == Mode::Off)
        {
            return false;
        }

        const auto now   = timer::now();
        auto&      state = states_[PChar->id];

        if (PChar->m_GMlevel > 0 || PChar->isCharmed || PChar->pendingPositionUpdate)
        {
            state.pause(now, kMoveGrace);
            return false;
        }

        // An event may move the player, but it does not change how often the client sends
        if (PChar->isInEvent())
        {
            state.ignoreMovesUntil = now + kMoveGrace;
        }

        const auto* packet = data.as<GP_CLI_COMMAND_POS>();
        if (now < state.ignoreUntil || !std::isfinite(packet->x) || !std::isfinite(packet->y) || !std::isfinite(packet->z))
        {
            return false;
        }

        if (!state.lastUpdate)
        {
            state.lastUpdate = now;
            return false;
        }

        position_t newPos = PChar->loc.p;
        newPos.x          = packet->x;
        newPos.y          = packet->z; // Not a typo, see 0x015_pos.cpp
        newPos.z          = packet->y; // Not a typo.

        const float seconds = std::chrono::duration<float>(now - *state.lastUpdate).count();
        const float moved   = now < state.ignoreMovesUntil ? 0.0f : distance(PChar->loc.p, newPos, true);
        state.lastUpdate    = now;

        state.updates.push_back({ seconds, moved, clientSpeed(PChar) });
        if (state.updates.size() > kReportUpdates)
        {
            state.updates.pop_front();
        }

        // Highest of the last few, so Flee wearing off or a dismount is not held against them
        float      limit  = 0.0f;
        const auto recent = std::min(state.updates.size(), kSpeedUpdates);
        for (auto it = state.updates.end() - recent; it != state.updates.end(); ++it)
        {
            limit = std::max(limit, it->speed);
        }

        // Running at the limit costs a second of credit per second, and each second earns a little more than that back.
        // Standing still only refills it to the cap, so it cannot hide a speed-up later on.
        const float tolerance = settings::get<float>("map.SPEED_CHECK_TOLERANCE");
        state.credit          = std::min(state.credit + seconds * tolerance - moved / limit, kMaxCredit);

        if (state.credit < 0.0f)
        {
            return onTooFast(PChar, state, "moved too far", limit, mode, now);
        }

        // Each update uses up one send interval. The rate of today's PC client has not been measured, so it is left out.
        if (PSession->client.platform == compatibility::Platform::PS2)
        {
            state.sendCredit = std::min(state.sendCredit + seconds * tolerance - kSendInterval, kMaxSendCredit);
            if (state.sendCredit < 0.0f)
            {
                return onTooFast(PChar, state, "sent updates too often", limit, mode, now);
            }
        }

        // Shows what the server measures for everyone while the limits are being tuned
        if (mode == Mode::LogOnly && ++state.sinceReport >= kReportUpdates)
        {
            state.sinceReport  = 0;
            const auto average = summarize(state.updates);
            ShowDebugFmt("Speed check: {} ({}) averaged {:.1f} yalms/s, limit {:.1f}, {:.1f} updates/s, credit {:.1f}s, send credit {:.1f}s",
                         PChar->getName(),
                         PChar->id,
                         average.speed,
                         limit,
                         average.rate,
                         state.credit,
                         state.sendCredit);
        }

        return false;
    }

    // Returns true if the player was kicked, which also drops the packet
    auto onTooFast(CCharEntity* PChar, State& state, const std::string& reason, const float limit, const Mode mode, const timer::time_point now) -> bool
    {
        const bool enforced = mode != Mode::LogOnly;
        const bool kick     = mode == Mode::Kick || state.warned;

        writeLog(PChar, summarize(state.updates), reason, limit, kick, enforced);
        state.pause(now, kWarnPause);

        if (!kick)
        {
            state.warned = true;
            if (enforced)
            {
                PChar->pushPacket<GP_SERV_COMMAND_CHAT_STD>(PChar, MESSAGE_SYSTEM_3, settings::get<std::string>("map.SPEED_CHECK_WARN_MSG"));
            }

            return false;
        }

        // The session is over. In log only mode it goes on as if the player had logged back in.
        state.warned = false;
        if (!enforced)
        {
            return false;
        }

        // The zone tick logs them out, as for leaveGame(). ForceLogout() here would queue the 0x00B at once, and sending
        // it destroys PChar while the zone still points to it.
        PChar->status = xi::Status::Shutdown;
        return true;
    }

    static void writeLog(const CCharEntity* PChar, const Summary& summary, const std::string& reason, const float limit, const bool kick, const bool enforced)
    {
        const std::string action = kick ? "Kick" : "Warning";

        ShowWarningFmt("Speed check: {} ({}) in zone {} {}: {:.1f} yalms/s, limit {:.1f}, {:.1f} updates/s, largest move {:.1f}. {}{}",
                       PChar->getName(),
                       PChar->id,
                       PChar->getZone(),
                       reason,
                       summary.speed,
                       limit,
                       summary.rate,
                       summary.largestMove,
                       action,
                       enforced ? "" : " (log only)");

        db::preparedStmt("INSERT INTO audit_speed(charid, zoneid, action, enforced, speed, speed_limit, updates_per_sec, largest_move, pos_x, pos_y, pos_z, date) "
                         "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                         PChar->id,
                         PChar->getZone(),
                         action,
                         enforced,
                         summary.speed,
                         limit,
                         summary.rate,
                         summary.largestMove,
                         PChar->loc.p.x,
                         PChar->loc.p.y,
                         PChar->loc.p.z,
                         earth_time::timestamp());
    }
};

REGISTER_CPP_MODULE(SpeedCheck);
