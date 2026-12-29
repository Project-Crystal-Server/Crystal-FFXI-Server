-----------------------------------
-- Festive Moogles (Port Bastok, Port San d'Oria, Windurst Walls): the gift menu, for clients up to 20100904_2.
-----------------------------------
-- The gift events (380, 773, 503) take the item ids to offer in p0-p7 and end with the chosen line's number. On
-- "Never mind", today's events end with option 0x40000000. The 2010 ones end with option 0, which the core script
-- takes for a gift: it looks up gift 0, gives nothing, then calls setCharVar with no name.
--
-- The 2010 client  tested against also has no data for two of the gifts, the Destrier Beret (11811) and the Chocobo Shirt (10293).
--
-- For those clients, only the gifts they have are offered, and any option that isn't one of the lines offered gives
-- nothing. A gift left out stays owed to the player. Later clients keep the core behavior.
-----------------------------------
require('modules/module_utils')
require('scripts/globals/festive_moogle')
require('scripts/globals/npc_util')
-----------------------------------
local m = Module:new('crystal_festive_moogle')
-----------------------------------

local legacyClient = '20100904_2'

local festiveEvents =
{
    [xi.zone.PORT_BASTOK   ] = { gifts = 380, nothing = 381 },
    [xi.zone.PORT_SAN_DORIA] = { gifts = 773, nothing = 774 },
    [xi.zone.WINDURST_WALLS] = { gifts = 503, nothing = 504 },
}

-- The core's gifts and the char var that is 1 while each is owed, minus the two the 2010 client lacks.
local legacyGifts =
{
    { itemId = xi.item.NOMAD_CAP,       varName = 'festiveMoogleNomadCap'       },
    { itemId = xi.item.MOOGLE_CAP,      varName = 'festiveMoogleMoogleCap'      },
    { itemId = xi.item.MOOGLE_ROD,      varName = 'festiveMoogleMoogleRod'      },
    { itemId = xi.item.HARPSICHORD,     varName = 'festiveMoogleHarpsichord'    },
    { itemId = xi.item.STUFFED_CHOCOBO, varName = 'festiveMooglestuffedChocobo' },
    { itemId = xi.item.TIDAL_TALISMAN,  varName = 'festiveMoogleTidalTalisman'  },
}

-- In a fixed order, so the line picked at the end is the one that was offered.
local function getOwedGifts(player)
    local owedGifts = {}

    for _, gift in ipairs(legacyGifts) do
        if player:getCharVar(gift.varName) == 1 then
            table.insert(owedGifts, gift)
        end
    end

    return owedGifts
end

m:addOverride('xi.festiveMoogle.onTrigger', function(player, npc)
    if player:isClientVersionAfter(legacyClient) then
        return super(player, npc)
    end

    local events  = festiveEvents[player:getZoneID()]
    local itemIds = {}

    for _, gift in ipairs(getOwedGifts(player)) do
        table.insert(itemIds, gift.itemId)
    end

    if #itemIds > 0 then
        player:startEvent(events.gifts, unpack(itemIds))
    else
        player:startEvent(events.nothing)
    end
end)

m:addOverride('xi.festiveMoogle.onEventFinish', function(player, csid, option, npc)
    if
        player:isClientVersionAfter(legacyClient) or
        csid ~= festiveEvents[player:getZoneID()].gifts
    then
        return super(player, csid, option, npc)
    end

    local gift = getOwedGifts(player)[option]

    if gift and npcUtil.giveItem(player, gift.itemId) then
        player:setCharVar(gift.varName, 0)
    end
end)

return m
