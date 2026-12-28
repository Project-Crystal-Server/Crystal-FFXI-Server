-----------------------------------
-- Area: Northern San d'Oria
--  NPC: Shomo Pochachilo
-- !pos 28.369 -0.199 30.061 231
-----------------------------------
---@type TNpcEntity
local entity = {}

entity.onTrigger = function(player, npc)
    -- TODO: Verify this, and move to quest script
    -- She comments on the rod being given back to Ailbeche, which happens after Father and Son is
    -- completed and is only recorded by this title.
    if player:hasTitle(xi.title.FAMILY_COUNSELOR) then
        player:startEvent(696)
    else
        player:startEvent(675)
    end
end

return entity
