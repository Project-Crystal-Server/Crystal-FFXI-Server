# crystal

Project Crystal's own module.

## Help desk

`cpp/help_desk.cpp` turns off in-game GM calls and points players at the Crystal FFXI Discord. It replaces
Phoenix's `phoenix/cpp/help_desk_redirect.cpp`, so `init.txt` lists the Phoenix C++ files one by one without that
file and adds `crystal/cpp`. A new file in `phoenix/cpp` has to be added to that list too.

## Legacy client events

`lua/cop_rites_of_life.lua`: Changes how The Rites of Life begins. The 2010 PS2 client always ends the CoP 
intro (Lower Delkfutt's Tower event 22) with option 0, which the core script reads as "skipped the rest" and never 
begins the mission. With the override, option 1 still plays the rest of the intro (events 36-39), and any other 
option begins the mission as event 39 does. This applies to every player: on today's client, skipping the intro 
begins the mission too.

`lua/shami_legacy_seals.lua`: Shami's seal trade (Port Jeuno event 321), for clients before `20110510_0`.
The 2010 event takes one seal type (0 Beastmen's, 1 Kindred's) and the new balance, so a legacy trade must
hold one of those two seals only. Crests and mixed trades are handed back.

`lua/zones/southern_san_doria/npcs/fame_check.lua` & `lua/zones/lower_jeuno/npcs/fame_check.lua`: Namonutice
(Southern San d'Oria event 31) and Mendi (Lower Jeuno event 82), for clients up to `20100904_2`. For some
reason these specific NPCs take the player's fame value directly and deduce the fame rank, with the levels
being hardcoded in the client. If the client is after this change then it falls back to the Phoenix default.
The thresholds changed in the February 18, 2014 version update ([wiki.ffo.jp](https://wiki.ffo.jp/html/2683.html)).

`lua/guild_master_revoke.lua`: What the nine crafting guild masters send for revoking craftsman status. The
legacy events play the revoke dialog whenever param 8 is not 0 and list every guild whose bit is set (bit 0 Carpenters'
... bit 7 Culinarians'). The core sends today's param 8, a mask of the crafts that can *not* be renounced, which is
never 0. So every guild member got the revoke dialog on every second talk, listing guilds they aren't a craftsman at.
With the override, a guild master sends the list only to a player at the `CRAFT_COMMON_CAP` rank in their guild and
at least one other, still on every second talk, because the revoke dialog ends the event. Confirming (option 999)
lowers each of those other crafts one rank and caps its skill at `CRAFT_COMMON_CAP`, with the legacy "has been
revoked" message (today's line id for each zone is in the override's table). At 600, the 75-era value, that is the
legacy rule: craftsman down to journeyman. This applies to every player: today's client reads these params differently,
so its renounce menu doesn't work with this override.

`lua/zones/meriphataud_mountains/npcs/the_holy_crest.lua`: The Holy Crest's Wyvern Egg trade at the Meriphataud
Mountains ??? (qm1), for clients up to `20100904_2`. Their ??? has no event 56, which the core plays before event 33
and advances the quest on, so the trade did nothing. The override goes straight to event 33 and advances the quest
when it ends. Examining the ??? gives "The air here is warmer than the surrounding area..." instead of "You find
nothing."

## Turning off what the 2010 PS2 client lacks

Turns off the NPCs, mobs and items the 2010 PS2 client (patch `20100904_2`) has no entry for, so a server
that serves it doesn't run content its players can't see.

It uses the same compat maps the map server uses to translate packets for that client,
`res/compatibility/20100904_2/entity_map.bin` and `items.bin`. Anything the translator would hide from a 2010
session is turned off here:

- NPCs (`data/zones/*/npcs.yaml`): `status: disappear` and `widescan: false`, the same as the core does for an
  NPC whose content is off. Scripts can still find them.
- Mobs (`data/zones/*/mobs.yaml`): the spawn loses its template, so it never spawns. The index stays reserved.
- Mob loot (same files): rolls, steal and despoil entries for missing items are dropped. In a `one_of`, a
  missing item becomes `nothing`, so the other items keep their rates.
- `sql/crystal_instance_entities.sql`: instance NPCs and mobs, which are still in SQL.
- `sql/crystal_items.sql`: synth recipes, fishing, gardening and the scripted drop lists. `item_basic` and
  the other item tables are left alone, so characters that already hold a missing item still load.

This turns the content off for every player on the server, PC clients included.

## Using it

Add `crystal` as the **last** line of `modules/init.txt`. Loot lists are replaced whole by a data patch, so
these files were built on top of the patches listed before them. Then run `dbtool` to apply the SQL and restart
`xi_map`.

## Regenerating

The files above are generated and say so in their first lines. Don't edit them by hand; rerun the generator
after changing the zone data, `init.txt` or the compat maps:

```
python tools/client_2010_module.py <server root>
```

It replaces only the files it generated, so anything else added to this module is kept. The generator lives in
the PS2 project (rubymatrix/ffxi-ps2-main).
