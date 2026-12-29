"""Hand-checked pairs for entity_map.bin that the alignment can't find, per client version.

entity_map.py aligns named NPCs on their name and unnamed ones on the events they carry. When an event was reworked
after the older client shipped, its unnamed actors can carry different events today and stay unmapped. The older
client still lists them as actors the event needs, waits for them, and the server can't answer (actIndexFromClient
finds no index): the same stall as the Home Point note in entity_map_suffix.py.

Each hint below was checked by hand and says why. A hint wins over the alignment: if today's index is mapped to
something else, or another index of today holds that older index, the hint replaces it and the build output says so.
MOVES lists the few pairs where the alignment picked the wrong one of today's same-named NPCs.

All indexes of today in this file are the server's. The PC client can be newer than the server's NPC ids: a zone that got
an entry more has every later NPC one index further. RENUMBERED takes those entries out again before the hints are applied,
so the map fits the server. EMPTY_ZONES adds the zones the older client has no NPC list for.

This file and entity_map.py together give the whole shipped map. build_maps.sh runs it last, after the suffix pass.

    python entity_map_hints.py <version> <entity_map.bin in> [<entity_map.bin out>]     (no out = preview only)
    python entity_map_hints.py --suggest <version> <entity_map.bin in>

--suggest lists unmapped older event actors whose neighbours map with the same offset onto a free index of today,
for review. It never applies them: the rule also finds wrong pairs, and a wrong pair shows today's NPC to the older
client. It reads both installs, so it needs XI_OLD (and XI_OLD_HIGH_SHIFT) as entity_map.py does.
"""

import sys

from ffxidat import *
from entity_map import ent_id, ents, event_id, events_by_index, names_by_index, rec_size
from entity_map_suffix import read_map, write_map

NONE = 0xFFFF
IDLE_EVENT = 0xFFFE  # carried by many actors, not a scripted event

# version -> [(zone, length of the PC client's NPC list, index, entries it has there that the server's ids lack)]
# A negative count means the server's ids have that many entries more. Applied only while the list has that length, so check
# these again when the PC client is updated, and drop a zone once the server's ids have caught up.
RENUMBERED = {
    "20100904_2": [
        (100, 768, 0x262, 1),
        (101, 673, 0x20c, 1),
        (102, 778, 0x232, 1),
        (103, 676, 0x22b, 1),
        (104, 749, 0x23f, 1),
        (105, 707, 0x1e7, 1),
        (106, 758, 0x24f, 1),
        (107, 750, 0x25c, 1),
        (108, 657, 0x200, 1),
        (109, 703, 0x248, 1),
        (110, 657, 0x215, 1),
        (111, 478, 0x120, 1),
        (112, 451, 0x112, 1),
        (114, 511, 0x1a6, 1),
        (115, 687, 0x1d6, 1),
        (116, 784, 0x259, 1),
        (117, 703, 0x223, 1),
        (118, 683, 0x22e, 1),
        (119, 684, 0x239, 1),
        (120, 577, 0x1bb, 1),
        (121, 607, 0x1e3, 1),
        (123, 663, 0x20b, 1),
        (124, 595, 0x1e5, 1),
        (125, 605, 0x1ef, 1),
        (126, 534, 0x15f, 1),
        (183, 136, 0x071, -5),
        (243, 335, 0x14d, 2),
    ],
}


# version -> {zone: entries}. Nothing in them is mapped; the record only tells the server that the zone is known.
EMPTY_ZONES = {
    "20100904_2": {
        0: 0,
        49: 0,
        133: 17,
        189: 17,
        199: 0,
        214: 0,
        218: 647,
        219: 0,
        222: 125,
        229: 41,
        253: 684,
        254: 685,
        255: 42,
    },
}


# version -> [(zone, today's index, older index, why)]
HINTS = {
    "20100904_2": [
        # Lower Delkfutt's Tower, CoP: The Rites of Life intro: the cast sits 23 (0x17) NPC list entries later today,
        # and these two unnamed actors pair on their events, which changed when event 22 was split into 22 and 36-39.
        (184, 0x12F, 0x118, "CoP: The Rites of Life intro actor; event 22 in 2010, events 36/38/39 today"),
        (184, 0x136, 0x11F, "CoP: The Rites of Life intro actor; event 22 in 2010, event 39 today"),
        # South Gustaberg: the 2010 "???" carries the idle event, so the 2010 client waits for it before every event in
        # the zone. Today it moved to the end of the list with events 0, 1 and 906; both carry the same work table.
        (107, 0x2EB, 0x262, "??? that every 2010 event waits for; idle event in 2010, events 0/1/906 today"),
        (32, 0x098, 0x03A, "Sealions Den cutscene actor, Zilartian"),
        (32, 0x099, 0x03B, "Sealions Den cutscene actor, Zilartian"),
        (32, 0x09A, 0x03C, "Sealions Den cutscene actor, Zilartian"),
        (32, 0x09D, 0x03F, "Sealions Den cutscene actor, Zilartian"),
        (32, 0x09E, 0x040, "Sealions Den cutscene actor, Zilartian"),
        (36, 0x074, 0x043, "unnamed actor; events 1/32001 in 2010, 1/7 today"),
        # Empyreal Paradox: Altana and "???" carry the idle event, so without them the client waits before every event in
        # the zone. All of their work values are in today's blocks. 20110427_0 split event 32001 into 32001, 6 and 7.
        (36, 0x07A, 0x01F, "Altana; idle event before and after the split"),
        (36, 0x07B, 0x020, "???; idle event before and after the split"),
        (36, 0x07C, 0x021, "unnamed actor; events 1/2/3/4/32001 before the split, 1/2/3/4/6/7 after"),
        (36, 0x078, 0x02E, "unnamed actor; events 2/3/4/5 before the split, 2/3/6 here and 4/5/7 on 0x079 after"),
        (36, 0x079, 0x02F, "unnamed actor; events none in 2010, 4/5/7 today"),
        (36, 0x051, 0x030, "Moogle"),
        (36, 0x052, 0x031, "Moogle"),
        (36, 0x053, 0x032, "Moogle"),
        (36, 0x054, 0x033, "Moogle"),
        (51, 0x29C, 0x278, "unnamed actor; events 22 in 2010, 22 today"),
        (51, 0x2A1, 0x27D, "unnamed actor; events 21 in 2010, 21 today"),
        (51, 0x2A3, 0x27F, "unnamed actor; events 21 in 2010, 21 today"),
        (51, 0x2C0, 0x29C, "unnamed actor; events 16/17/18/19 in 2010, 16/17/18/19 today"),
        (51, 0x2C1, 0x29D, "unnamed actor; events 16/17/18/19 in 2010, 16/17/18/19 today"),
        (51, 0x2C2, 0x29E, "Ratihb; events 16/17/18/19 in 2010, 16/17/18/19 today"),
        (51, 0x2C3, 0x29F, "Najelith; events 18 in 2010, 18 today"),
        (51, 0x2C4, 0x2A0, "Gadalar; events 16 in 2010, 16 today"),
        (51, 0x2C5, 0x2A1, "Wajran; events 16/17 in 2010, 16/17 today"),
        (51, 0x2C6, 0x2A2, "PAKU02; events 16/17 in 2010, 16/17 today"),
        (51, 0x2C7, 0x2A3, "PAKU03; events 16/17 in 2010, 16/17 today"),
        (51, 0x2C8, 0x2A4, "FAN3; events 16/17 in 2010, 16/17 today"),
        (51, 0x2C9, 0x2A5, "FAN4; events 16/17 in 2010, 16/17 today"),
        (51, 0x2CA, 0x2A6, "FAN7; events 16/17 in 2010, 16/17 today"),
        (51, 0x2CB, 0x2A7, "FAN8; events 16/17 in 2010, 16/17 today"),
        (51, 0x2CC, 0x2A8, "unnamed actor; events 16/17/18 in 2010, 16/17/18 today"),
        (51, 0x2CD, 0x2A9, "Shayadar; events 16/17/18/19 in 2010, 16/17/18/19 today"),
        (51, 0x2CE, 0x2AA, "Habadahl; events 18 in 2010, 18 today"),
        (51, 0x2CF, 0x2AB, "Malzaab; events 18 in 2010, 18 today"),
        (51, 0x2D0, 0x2AC, "HEI1; events 18 in 2010, 18 today"),
        (51, 0x2D1, 0x2AD, "HEI3; events 18 in 2010, 18 today"),
        (51, 0x2D2, 0x2AE, "HEI5; events 18 in 2010, 18 today"),
        (51, 0x2D3, 0x2AF, "HEI7; events 18 in 2010, 18 today"),
        (51, 0x2D4, 0x2B0, "Wajran"),
        (65, 0x23C, 0x224, "unnamed actor; events 227 in 2010, 227 today"),
        (65, 0x244, 0x22C, "unnamed actor; events 223/227 in 2010, 223/227 today"),
        (80, 0x2C8, 0x2B9, "unnamed actor; events 71/73 in 2010, 177/179/181 today"),
        (80, 0x2C9, 0x2BA, "unnamed actor; events 71/73 in 2010, 177/179/181 today"),
        (80, 0x2CA, 0x2BB, "unnamed actor; events 71/73 in 2010, 177/179/181 today"),
        (80, 0x2CB, 0x2BC, "unnamed actor; events 73 in 2010, 181 today"),
        (85, 0x2F7, 0x2EF, "unnamed actor; events 1/2/32000/32001 in 2010, 1/2/5/6/32000 today"),
        (85, 0x329, 0x321, "unnamed actor; events 32001 in 2010, 6 today"),
        (85, 0x32A, 0x322, "unnamed actor; events 32001 in 2010, 6 today"),
        (85, 0x32B, 0x323, "unnamed actor; events 32001 in 2010, 6 today"),
        (85, 0x32C, 0x324, "unnamed actor; events 32001 in 2010, 6 today"),
        (85, 0x32D, 0x325, "unnamed actor; events 32001 in 2010, 6 today"),
        (85, 0x32E, 0x326, "unnamed actor; events 32001 in 2010, 6 today"),
        (85, 0x32F, 0x327, "unnamed actor; events 32001 in 2010, 6 today"),
        (85, 0x330, 0x328, "unnamed actor; events 32001 in 2010, 6 today"),
        (87, 0x261, 0x254, "unnamed actor; events 60/62/78/347 in 2010, 60/62/347 today"),
        (87, 0x262, 0x255, "unnamed actor; events 60/62/78/347 in 2010, 60/62/347 today"),
        (87, 0x26E, 0x261, "unnamed actor; events 60/62/63/77/78/347 in 2010, 60/62/63/77/347 today"),
        (89, 0x361, 0x34B, "unnamed actor; events 30/31/32/33 in 2010, 26/27/30/31/32/33/39/46 today"),
        (105, 0x215, 0x1E1, "unnamed actor; events 504/505/506/507/508 in 2010, 3/20/21/504/505/506/507/508 today"),
        (169, 0x04C, 0x071, "Magic Sludge, The Root of the Problem's NM; the mob list was reordered later"),
        (204, 0x024, 0x049, "Altedour I Tavnazia, the Pieuje's Decision NM; moved to the front of the mob list later"),
        (235, 0x15E, 0x104, "Bongo"),
        (235, 0x15F, 0x100, "Fandango"),
        (241, 0x0F3, 0x0E5, "Same NPC, renamed later"),
        (244, 0x09B, 0x091, "unnamed actor; events 10062 in 2010, 10206 today"),
        (244, 0x0C4, 0x0BA, "unnamed actor; events 10136/10151 in 2010, 10136/10208 today"),
        (244, 0x0C7, 0x0BD, "unnamed actor; events 10139 in 2010, 10214 today"),
        (244, 0x0C8, 0x0BE, "unnamed actor; events 10139 in 2010, 10214 today"),
        (244, 0x0C9, 0x0BF, "unnamed actor; events 10139 in 2010, 10214 today"),
        (244, 0x0CA, 0x0C0, "unnamed actor; events 10139 in 2010, 10214 today"),
        # The rest of that run of unnamed actors. Some gained or lost an event, so the alignment pairs it one off.
        (244, 0x09C, 0x092, "unnamed actor; events 10061/10062 in 2010, 10061/10206 today"),
        (244, 0x09D, 0x093, "unnamed actor; events 10061/10062 in 2010, 10061/10062 today"),
        (244, 0x09E, 0x094, "unnamed actor; events 10061/10062 in 2010, 10061/10062 today"),
        (244, 0x0CB, 0x0C1, "unnamed actor; events 10139/10151 in 2010, 10151/10209/10210/10211/10214 today"),
        (244, 0x0D5, 0x0CB, "unnamed actor; events 10139/10151 in 2010, 10139/10151/10209/10211/10215 today"),
        (70, 0x000, 0x000, "no actor; the server drops packets that carry index 0 without it"),
        (239, 0x0A7, 0x09D, "Festive Moogle; the one events 503/504 use, not its older duplicate"),
        # Jeuno's Mog House moogles come after four unplaced ones in the older client and after eight today, so the
        # alignment pairs the older one with today's fifth.
        (244, 0x077, 0x06E, "Mog House Moogle; events 30000/30001/30002/... on both"),
        (245, 0x0A6, 0x09E, "Mog House Moogle; events 30000/30001/30002/... on both"),
        (246, 0x072, 0x06A, "Mog House Moogle; events 30000/30001/30002/... on both"),
        # Unnamed actors that mostly carry an event more today, so the alignment leaves them out.
        (2, 0x14C, 0x146, "unnamed actor; events 4500/4501/4502/... in 2010, 4500/4501/4502/... today"),
        (4, 0x177, 0x10A, "unnamed actor; events 4500/4501/4502/... in 2010, 4500/4501/4502/... today"),
        (5, 0x199, 0x187, "unnamed actor; events 4500/4501/4502/... in 2010, 4500/4501/4502/... today"),
        (7, 0x19D, 0x173, "unnamed actor; events 4500/4501/4502/... in 2010, 4500/4501/4502/... today"),
        (24, 0x13E, 0x111, "unnamed actor; events 4500/4501/4502/... in 2010, 4500/4501/4502/... today"),
        (25, 0x139, 0x127, "unnamed actor; events 4500/4501/4502/... in 2010, 4500/4501/4502/... today"),
        (26, 0x0A2, 0x099, "unnamed actor; events 587/588 in 2010, 587/588/624 today"),
        (53, 0x062, 0x058, "unnamed actor; events 318/319/320/... in 2010, 318/319/320/... today"),
        (67, 0x0D1, 0x044, "unnamed actor; events 2/4 in 2010, 2/4/6 today"),
        (67, 0x0D6, 0x049, "unnamed actor; events 32000 in 2010, 7/32000 today"),
        (67, 0x0D7, 0x04A, "unnamed actor; events 32000/32001 in 2010, 7/32000/32001 today"),
        (67, 0x0E2, 0x055, "unnamed actor; events 3/32000 in 2010, 3/7/32000 today"),
        (67, 0x0E3, 0x056, "unnamed actor; events 3/32000 in 2010, 3/7/32000 today"),
        (67, 0x0FA, 0x06D, "unnamed actor; events 4/32000 in 2010, 4/7/32000 today"),
        (67, 0x121, 0x05E, "unnamed actor; events 32001 in 2010, 32001 today"),
        (72, 0x0D2, 0x065, "unnamed actor; events 9/10 in 2010, 9/10/124/125 today"),
        (80, 0x208, 0x200, "unnamed actor; events 55/56/59/60 in 2010, 55/56/59/60/675 today"),
        (80, 0x247, 0x23F, "unnamed actor; events 65/70/145/... in 2010, 65/70/145/... today"),
        (80, 0x28D, 0x27F, "unnamed actor; events 68/70/166 in 2010, 68/70/166/175 today"),
        (80, 0x29C, 0x28E, "unnamed actor; events 70/152/153 in 2010, 70/152/153/176 today"),
        (80, 0x2AC, 0x29E, "unnamed actor; events 85/86/87/... in 2010, 85/86/87/... today"),
        (80, 0x2C5, 0x2B6, "unnamed actor; events 71/73/78 in 2010, 71/73/78/... today"),
        (80, 0x2C6, 0x2B7, "unnamed actor; events 71/73/78 in 2010, 71/73/78/... today"),
        (80, 0x2F2, 0x2E3, "unnamed actor; events 115/116/117/... in 2010, 115/116/117/... today"),
        (81, 0x340, 0x335, "unnamed actor; events 7 in 2010, 7/16/17 today"),
        (81, 0x341, 0x336, "unnamed actor; events 7/12/13/14/15 in 2010, 7/12/13/14/15/17 today"),
        (81, 0x34B, 0x340, "unnamed actor; events 7 in 2010, 7/16/17 today"),
        (81, 0x34C, 0x341, "unnamed actor; events 7 in 2010, 7/16/17 today"),
        (81, 0x357, 0x34C, "unnamed actor; events 8 in 2010, 8/16 today"),
        (82, 0x3A3, 0x37F, "unnamed actor; events 2 in 2010, 2/7 today"),
        (82, 0x3AF, 0x38B, "unnamed actor; events 2/3/212 in 2010, 2/3/7/212 today"),
        (82, 0x3B5, 0x391, "unnamed actor; events 216 in 2010, 7/216 today"),
        (84, 0x35F, 0x34F, "unnamed actor; events 700/701 in 2010, 38/39/700/701 today"),
        (85, 0x331, 0x329, "unnamed actor; events 3 in 2010, 3/5 today"),
        (89, 0x325, 0x317, "unnamed actor; events 12/19/21/26/27/28 in 2010, 12/19/21/... today"),
        (89, 0x326, 0x315, "unnamed actor; events 12/19/21/26/27/28 in 2010, 12/19/21/... today"),
        (89, 0x327, 0x316, "unnamed actor; events 12/19/21/26/27/28 in 2010, 12/19/21/... today"),
        (89, 0x365, 0x34F, "unnamed actor; events 26/28 in 2010, 26/28/34/35 today"),
        (89, 0x36A, 0x353, "unnamed actor; events 28 in 2010, 28/34/35/... today"),
        (90, 0x2FF, 0x2F2, "unnamed actor; events 2/5 in 2010, 2/5/7/... today"),
        (91, 0x31F, 0x30A, "unnamed actor; events 700/701 in 2010, 19/20/700/701 today"),
        (94, 0x202, 0x1FA, "unnamed actor; events 103/105/106/... in 2010, 103/105/106/... today"),
        (94, 0x286, 0x279, "unnamed actor; events 165/168/182/... in 2010, 165/168/182/... today"),
        (98, 0x2D5, 0x2B1, "unnamed actor; events 3/4/109/113/700/701 in 2010, 3/4/31/... today"),
        (98, 0x339, 0x311, "unnamed actor; events 5/6/7/... in 2010, 5/6/7/... today"),
        (98, 0x341, 0x319, "unnamed actor; events 5/9 in 2010, 5/9/116 today"),
        (98, 0x361, 0x339, "unnamed actor; events 9/10 in 2010, 9/10/21 today"),
        (100, 0x29F, 0x257, "unnamed actor; events 4500/4501/4502/... in 2010, 4500/4501/4502/... today"),
        (101, 0x24E, 0x223, "unnamed actor; events 4500/4501/4502/... in 2010, 4500/4501/4502/... today"),
        (102, 0x254, 0x226, "unnamed actor; events 4500/4501/4502/... in 2010, 4500/4501/4502/... today"),
        (102, 0x2C9, 0x28B, "unnamed actor; events 9/10 in 2010, 9/10/19 today"),
        (103, 0x24C, 0x243, "unnamed actor; events 4500/4501/4502/... in 2010, 4500/4501/4502/... today"),
        (103, 0x285, 0x277, "unnamed actor; events 15/16 in 2010, 15/16/58 today"),
        (104, 0x25E, 0x231, "unnamed actor; events 4500/4501/4502/... in 2010, 4500/4501/4502/... today"),
        (105, 0x20C, 0x1D9, "unnamed actor; events 4500/4501/4502/... in 2010, 4500/4501/4502/... today"),
        (105, 0x236, 0x1FE, "unnamed actor; events 500/501 in 2010, 20/21/500/501 today"),
        (106, 0x28B, 0x268, "unnamed actor; events 4500/4501/4502/... in 2010, 4500/4501/4502/... today"),
        (107, 0x2A0, 0x250, "unnamed actor; events 4500/4501/4502/... in 2010, 4500/4501/4502/... today"),
        (108, 0x223, 0x1F5, "unnamed actor; events 4500/4501/4502/... in 2010, 4500/4501/4502/... today"),
        (109, 0x267, 0x23A, "unnamed actor; events 4500/4501/4502/... in 2010, 4500/4501/4502/... today"),
        (110, 0x236, 0x206, "unnamed actor; events 4500/4501/4502/... in 2010, 4500/4501/4502/... today"),
        (110, 0x24F, 0x21A, "unnamed actor; events 500/501 in 2010, 18/19/500/501 today"),
        (111, 0x14B, 0x13A, "unnamed actor; events 4500/4501/4502/... in 2010, 4500/4501/4502/... today"),
        (111, 0x178, 0x162, "unnamed actor; events 118/119/120/... in 2010, 118/119/120/... today"),
        (112, 0x137, 0x12D, "unnamed actor; events 4500/4501/4502/... in 2010, 4500/4501/4502/... today"),
        (112, 0x173, 0x161, "unnamed actor; events 15/16/17/... in 2010, 15/16/17/... today"),
        (112, 0x17D, 0x16A, "unnamed actor; events 44 in 2010, 44/58/59 today"),
        (113, 0x192, 0x189, "unnamed actor; events 4500/4501/4502/... in 2010, 4500/4501/4502/... today"),
        (114, 0x1C8, 0x1C2, "unnamed actor; events 4500/4501/4502/... in 2010, 4500/4501/4502/... today"),
        (115, 0x216, 0x1EE, "unnamed actor; events 4500/4501/4502/... in 2010, 4500/4501/4502/... today"),
        (116, 0x2A2, 0x24C, "unnamed actor; events 4500/4501/4502/... in 2010, 4500/4501/4502/... today"),
        (117, 0x244, 0x216, "unnamed actor; events 4500/4501/4502/... in 2010, 4500/4501/4502/... today"),
        (118, 0x24D, 0x244, "unnamed actor; events 4500/4501/4502/... in 2010, 4500/4501/4502/... today"),
        (118, 0x28D, 0x27E, "unnamed actor; events 21/22 in 2010, 21/22/64 today"),
        (119, 0x257, 0x22A, "unnamed actor; events 4500/4501/4502/... in 2010, 4500/4501/4502/... today"),
        (120, 0x1DD, 0x1AD, "unnamed actor; events 4500/4501/4502/... in 2010, 4500/4501/4502/... today"),
        (120, 0x206, 0x1CA, "unnamed actor; events 500/501 in 2010, 19/20/500/501 today"),
        (121, 0x20E, 0x1FF, "unnamed actor; events 4500/4501/4502/... in 2010, 4500/4501/4502/... today"),
        (122, 0x108, 0x0E7, "unnamed actor; events 4500/4501/4502/... in 2010, 4500/4501/4502/... today"),
        (123, 0x22B, 0x215, "unnamed actor; events 4500/4501/4502/... in 2010, 4500/4501/4502/... today"),
        (124, 0x207, 0x201, "unnamed actor; events 4500/4501/4502/... in 2010, 4500/4501/4502/... today"),
        (125, 0x20F, 0x1F5, "unnamed actor; events 4500/4501/4502/... in 2010, 4500/4501/4502/... today"),
        (126, 0x189, 0x178, "unnamed actor; events 4500/4501/4502/... in 2010, 4500/4501/4502/... today"),
        (126, 0x1C9, 0x1B3, "unnamed actor; events 2/3 in 2010, 2/3/48 today"),
        (127, 0x049, 0x03F, "unnamed actor; events 4500/4501/4502/... in 2010, 4500/4501/4502/... today"),
        (136, 0x2CD, 0x2C5, "unnamed actor; events 13/14/16/... in 2010, 13/14/16/... today"),
        (136, 0x2CE, 0x2C6, "unnamed actor; events 16/19/25/26 in 2010, 16/19/25/26/30 today"),
        (136, 0x321, 0x319, "unnamed actor; events 13 in 2010, 13/29 today"),
        (136, 0x333, 0x31C, "unnamed actor; events 1/2/3/... in 2010, 1/2/3/... today"),
        (136, 0x356, 0x33F, "unnamed actor; events 8/11/12/... in 2010, 8/11/12/... today"),
        (137, 0x2E0, 0x2D7, "unnamed actor; events 1/2/7/31/34/40 in 2010, 1/2/7/... today"),
        (137, 0x37A, 0x371, "unnamed actor; events 36/37/38 in 2010, 36/37/38/43/44 today"),
        (156, 0x078, 0x052, "unnamed actor; events 10 in 2010, 10/15 today"),
        (156, 0x07B, 0x054, "unnamed actor; events 8/9/10 in 2010, 8/9/10/15 today"),
        (163, 0x117, 0x041, "unnamed actor; events 0/32001 in 2010, 0/7/8/9/32001 today"),
        (165, 0x116, 0x06C, "unnamed actor; events 3/32000/32001 in 2010, 3/7/32000/32001 today"),
        (165, 0x117, 0x06D, "unnamed actor; events 3 in 2010, 3/6/7 today"),
        (165, 0x119, 0x06F, "unnamed actor; events 0/3/32000/32001 in 2010, 0/3/8/32000/32001 today"),
        (165, 0x11A, 0x070, "unnamed actor; events 0/32001 in 2010, 0/8/32001 today"),
        (165, 0x11B, 0x071, "unnamed actor; events 0/32001 in 2010, 0/8/32001 today"),
        (182, 0x26E, 0x138, "unnamed actor; events 1/2 in 2010, 1/2/7/8/9/32004 today"),
        (230, 0x0F6, 0x0EB, "unnamed actor; events 184/685/686/... in 2010, 184/685/686/... today"),
        (232, 0x06E, 0x069, "unnamed actor; events 700/764 in 2010, 700/764/832 today"),
        (233, 0x040, 0x03C, "unnamed actor; events 21/61/87/100/509/537 in 2010, 21/61/87/... today"),
        (233, 0x041, 0x03D, "unnamed actor; events 21/61/87/100/509/537 in 2010, 21/61/87/... today"),
        (233, 0x056, 0x052, "unnamed actor; events 563/564 in 2010, 563/564/573/574 today"),
        (234, 0x07C, 0x073, "unnamed actor; events 200/201/202/... in 2010, 200/201/202/... today"),
        (235, 0x001, 0x001, "unnamed actor; events 0/7 in 2010, 0/7/22 today"),
        (236, 0x063, 0x05F, "unnamed actor; events 71/73/232/... in 2010, 71/73/232/... today"),
        (239, 0x064, 0x063, "unnamed actor; events 11/443 in 2010, 11/443/529 today"),
        (239, 0x098, 0x08D, "unnamed actor; events 451/452/453/... in 2010, 451/452/453/... today"),
        (239, 0x0AC, 0x0A2, "unnamed actor; events 510/511 in 2010, 510/511/514 today"),
        (241, 0x0B7, 0x0B3, "unnamed actor; events 11/367 in 2010, 11/367/839 today"),
        (242, 0x00A, 0x00A, "unnamed actor; events 6/42/107/... in 2010, 6/42/107/... today"),
        (243, 0x05B, 0x05B, "unnamed actor; events 10011/10012/10013/... in 2010, 10011/10012/10013/... today"),
        (243, 0x0EB, 0x0E0, "unnamed actor; events 10121/10122/10123/... in 2010, 10121/10122/10123/... today"),
        (244, 0x039, 0x039, "unnamed actor; events 2/10 in 2010, 2/10/207 today"),
        (244, 0x08F, 0x085, "unnamed actor; events 10036/10038/10040/... in 2010, 10036/10038/10040/... today"),
        (244, 0x09F, 0x095, "unnamed actor; events 10060/10061/10062 in 2010, 10060/10061/10062/10205 today"),
        (244, 0x0A1, 0x097, "unnamed actor; events 10065/10066/10139/... in 2010, 10065/10066/10139/... today"),
        (244, 0x0B7, 0x0AD, "unnamed actor; events 10102/10139/10151 in 2010, 10102/10139/10151/... today"),
        (244, 0x0D4, 0x0CA, "unnamed actor; events 10151 in 2010, 10151/10209/10211 today"),
        (246, 0x08F, 0x086, "unnamed actor; events 324/325/327/331/332/338 in 2010, 324/325/327/... today"),
    ],
    # The same Mog House moogles as above. Checked on the PS2 clients from before and after these two versions
    # (20090403_3 and 20100617_B): the moogle has the same index in both.
    "30090710_2": [
        (244, 0x077, 0x06E, "Mog House Moogle"),
        (245, 0x0A6, 0x09E, "Mog House Moogle"),
        (246, 0x072, 0x06A, "Mog House Moogle"),
    ],
    "30100317_3": [
        (244, 0x077, 0x06E, "Mog House Moogle"),
        (245, 0x0A6, 0x09E, "Mog House Moogle"),
        (246, 0x072, 0x06A, "Mog House Moogle"),
    ],
}


# version -> [(zone, today's index the alignment picked, today's right index, older index, why)]
MOVES = {
    "20100904_2": [
        # Today Harmodios is two NPCs: the shopkeeper (events 430, 491) and a copy shown only in cutscenes (event 490).
        # The older client's one NPC carries all three events and is the shopkeeper.
        (235, 0x021, 0x020, 0x01F, "Harmodios; the shopkeeper, not his cutscene copy"),
    ],
}


def apply_renumbered(zones, shifts, empty):
    """Bring the map to the server's numbering and add the empty zones. Returns the zones, sorted."""
    by_zone = dict(zones)
    done = 0
    for zone, length, index, extra in shifts:
        m = by_zone.get(zone)
        if m is None or len(m) == length - extra:
            continue  # already in the server's numbering
        if len(m) != length:
            print("zone %3d: renumbering skipped, the list has %d entries, not %d: check it again" % (zone, len(m), length))
            continue
        if extra > 0:
            del m[index : index + extra]
        else:
            m[index:index] = [NONE] * -extra
        done += 1
    for zone, entries in empty.items():
        by_zone.setdefault(zone, [NONE] * entries)
    print("%d zone(s) renumbered to the server's ids" % done)
    return sorted(by_zone.items())


def apply_moves(zones, moves):
    """Give the right index of today the older index that the alignment gave its twin. Returns the pairs moved."""
    by_zone = dict(zones)
    moved = 0
    for zone, wrong, right, old, why in moves:
        m = by_zone.get(zone)
        if m is None or max(wrong, right) >= len(m) or m[wrong] != old or m[right] != NONE:
            print(
                "zone %3d: move %#05x -> %#05x skipped, already moved or the map changed"
                % (zone, wrong, right)
            )
            continue
        m[wrong], m[right] = NONE, old
        moved += 1
        print("zone %3d: older %#05x moved from today %#05x to %#05x (%s)" % (zone, old, wrong, right, why))
    return moved


def apply_hints(zones, hints):
    """Set the hinted pairs, replacing what the alignment picked. Returns the number of pairs changed."""
    by_zone = dict(zones)
    added = 0
    for zone, today, old, why in hints:
        m = by_zone.get(zone)
        if m is None:
            print(
                "zone %3d: hint %#05x -> %#05x skipped, the map has no such zone"
                % (zone, today, old)
            )
            continue
        if today >= len(m):
            print(
                "zone %3d: hint %#05x -> %#05x skipped, today's list has %#05x entries"
                % (zone, today, old, len(m))
            )
            continue
        holders = [i for i, j in enumerate(m) if j == old and i != today]
        if m[today] == old and not holders:
            continue
        if m[today] not in (NONE, old):
            print("zone %3d: today %#05x was mapped to older %#05x, replaced" % (zone, today, m[today]))
        for i in holders:
            m[i] = NONE
            print("zone %3d: older %#05x was mapped from today %#05x, freed" % (zone, old, i))
        m[today] = old
        added += 1
        print("zone %3d: today %#05x -> older %#05x (%s)" % (zone, today, old, why))
    return added


def label(names, index):
    name = names[index] if index < len(names) else b""
    return name.decode("latin1") or "(no name)"


def suggest(zones, hints):
    """Print positional candidates for unmapped older event actors."""
    pc, older = Install(PC), Install(PS2)
    hinted = {(z, o) for z, _, o, _ in hints}
    found = 0
    for zone, m in zones:
        rb = pc.read(ent_id(zone))
        ra = older.read(old_id(ent_id(zone), zone))
        if not rb or not ra:
            continue
        today_names = names_by_index(ents(rb, 32, 28))
        old_names = names_by_index(ents(ra, *rec_size(ra)))
        today_events = events_by_index(pc.read(event_id(zone)))
        old_events = events_by_index(older.read(old_id(event_id(zone), zone)))
        reverse = {}
        for i, j in enumerate(m):
            if j != NONE:
                reverse.setdefault(j, i)
        for j, evs in sorted(old_events.items()):
            evs = tuple(e for e in evs if e != IDLE_EVENT)
            if not evs or j >= 0x400 or j in reverse:
                continue
            before, after = reverse.get(j - 1), reverse.get(j + 1)
            if before is None or after is None or after - before != 2:
                continue
            i = before + 1
            if i >= len(m) or m[i] != NONE:
                continue
            found += 1
            print(
                "zone %3d: older %#05x %-24s events %-24s -> today %#05x %-24s events %s%s"
                % (
                    zone,
                    j,
                    label(old_names, j),
                    evs,
                    i,
                    label(today_names, i),
                    today_events.get(i, ()),
                    "  [hinted]" if (zone, j) in hinted else "",
                )
            )
    print("%d candidate(s); check each by hand before adding it to HINTS" % found)


def main():
    args = sys.argv[1:]
    if args and args[0] == "--suggest":
        if len(args) != 3:
            raise SystemExit(__doc__)
        version, src = args[1], args[2]
        suggest(read_map(src), HINTS.get(version, []))
        return

    if len(args) not in (2, 3):
        raise SystemExit(__doc__)
    version, src = args[0], args[1]
    dst = args[2] if len(args) == 3 else None

    zones = read_map(src)
    zones = apply_renumbered(zones, RENUMBERED.get(version, []), EMPTY_ZONES.get(version, {}))
    hints = HINTS.get(version)
    if hints is None:
        print("no hints for version %s; map unchanged" % version)
    else:
        print("%d hint(s) applied" % apply_hints(zones, hints))
    print("%d pair(s) moved" % apply_moves(zones, MOVES.get(version, [])))
    if dst:
        write_map(dst, zones)
        print("wrote", dst)


if __name__ == "__main__":
    main()
