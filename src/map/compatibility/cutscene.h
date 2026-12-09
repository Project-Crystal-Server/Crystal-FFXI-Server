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

#pragma once

#include "common/cbasetypes.h"

#include <cstddef>

class CBasicPacket;
class CCharEntity;
struct MapSession;

// Cutscenes for older clients: the actors an event uses, sent ahead, and events the client's files lack.
//
// Before an event starts, an older client checks that every actor the event uses is loaded and requests a missing
// one (0x016), one at a time, retrying every few seconds. The 2010 PS2 sends nothing else while it waits, and the
// server only answers client datagrams, so a cutscene with 20 actors took over a minute to start. When the server
// starts an event that has a list in the profile's cutscene_map.bin (IdMaps::cutscene: actor indexes in the
// client's own numbering, from tools/compat/cutscene_map.py), it sends those actors right away: the same packet the
// request would have got. An event with no list works as before.
//
// A zone-in event works differently. The client drops NPC packets until it has set the zone up, then holds the
// event until it has received as many flagged NPCs (0x00E offset 0x1A bit 0) as the 0x00A's SendCount, or a
// ~10 s countdown ends; meanwhile it sends only one datagram, the one with its 0x00C. So the actors are worked out
// with the 0x00A (SendCount gets their number), sent just before that 0x00C is handled (ahead of everything it
// queues, so they fit in the one reply: 32 packets, 2,500 bytes), and flagged while the event runs. The player's
// own character and the actors of the zone's idle event (65534), which the client waits for next, go right after
// them, unflagged. What is worked out lives on the character (CCharEntity::cutscenePreload), so it goes with it at
// zone-out and logout.
namespace compatibility::cutscene
{

// Before a client packet from a translated client is dispatched: a 0x00C sends the pending zone-in actors.
void beforeDispatch(MapSession* PSession, CCharEntity* PChar, CBasicPacket& packet);

// After a client packet from a translated client was dispatched. queued is the size of PChar's packet list
// before it: the event packets queued since then get their actors (0x032-0x034) or have them worked out (0x00A).
void afterDispatch(MapSession* PSession, CCharEntity* PChar, size_t queued);

// The number of actors sent with the character's zone-in event (0: none), for the 0x00A's SendCount.
auto zoneInActorCount(const CCharEntity* PChar) -> uint16;

// Whether an NPC (today's index) is one of the character's zone-in actors, until that event ends (then the
// character's list is cleaned).
auto isZoneInActor(CCharEntity* PChar, uint16 actIndex) -> bool;

// For an event the older client's files lack (IdMaps::hasEvent): logs it as "legacy: <what> <event> in zone <zone>
// ..." and ends the server's side of the event without its finish handler, as if it never started. The legacy
// translators drop the event packet (s2c_1c.cpp) or the zone-in event from the 0x00A (s2c_00.cpp).
void skipMissingEvent(MapSession* PSession, const char* what, uint16 zone, uint16 event);

} // namespace compatibility::cutscene
