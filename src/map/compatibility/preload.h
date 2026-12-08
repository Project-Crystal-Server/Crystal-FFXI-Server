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

class CCharEntity;
struct MapSession;

// Cutscene actors sent ahead for older clients.
//
// Before an event starts, an older client checks that every actor the event uses is loaded and requests a missing
// one (0x016), one at a time, retrying every few seconds. The 2010 PS2 sends nothing else while it waits, and the
// server only answers client datagrams, so a cutscene with 20 actors took over a minute to start. When the server
// starts an event that has a list in xi.compat.eventActors[<profile>][zone][event] (actor indexes in the client's
// own numbering; modules/crystal/lua/legacy_event_actors.lua, from tools/compat/event_actors.py), it sends those
// actors right away: the same packet the request would have got. An event with no list works as before.
//
// On zone-in, the client also holds the event until it has received as many flagged NPCs (0x00E offset 0x1A
// bit 0) as the 0x00A's SendCount, or a ~10 s countdown ends. The actors sent with a zone-in event are flagged
// and counted, so the hold ends as soon as they arrive.
namespace compatibility::preload
{

// After a client packet from a translated client was dispatched. queued is the size of PChar's packet list
// before it: the event packets queued since then (0x00A zone-in, 0x032-0x034) get their actors.
void afterDispatch(MapSession* PSession, CCharEntity* PChar, size_t queued);

// The number of actors sent with the character's zone-in event (0: none), for the 0x00A's SendCount.
auto zoneInActorCount(const CCharEntity* PChar) -> uint16;

// Whether an NPC (today's index) was sent with the character's zone-in event, while that event runs.
auto isZoneInActor(const CCharEntity* PChar, uint16 actIndex) -> bool;

} // namespace compatibility::preload
