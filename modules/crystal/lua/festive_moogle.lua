-----------------------------------
-- Festive Moogles (Port Bastok, Port San d'Oria, Windurst Walls): the gift menu, for clients before 20140916_1.
-----------------------------------
-- The gift events (380, 773, 503) are first seen in 20070903_0. They take the item ids to offer in p0-p7 and end with
-- the chosen line's number. On "Never mind", they end with option 0x40000000 from 20140916_1 on. Up to 20120509_3 they
-- end with option 0, which the core script takes for a gift: it looks up gift 0, gives nothing, then calls setCharVar
-- with no name. The versions between those two weren't available to check.
--
-- Older clients also have no data for some of the gifts.
--
-- Clients before 20140916_1 are offered only the gifts they have, and any option that isn't one of the lines offered
-- gives nothing, whichever way "Never mind" ends. A gift left out stays owed to the player. Later clients keep the core
-- behavior.
-----------------------------------
require('modules/module_utils')
require('scripts/globals/festive_moogle')
require('scripts/globals/npc_util')
-----------------------------------
local m = Module:new('crystal_festive_moogle')
-----------------------------------

local splitMenuClient = '20140916_1'

local festiveEvents =
{
    [xi.zone.PORT_BASTOK   ] = { gifts = 380, nothing = 381 },
    [xi.zone.PORT_SAN_DORIA] = { gifts = 773, nothing = 774 },
    [xi.zone.WINDURST_WALLS] = { gifts = 503, nothing = 504 },
}

-- The core's gifts, the char var that is 1 while each is owed, and the first client version seen with the item.
-- The Chocobo Shirt is left out: it is first seen in 20140916_1.
local legacyGifts =
{
    { itemId = xi.item.NOMAD_CAP,       varName = 'festiveMoogleNomadCap',       firstClient = '20070903_0' },
    { itemId = xi.item.MOOGLE_CAP,      varName = 'festiveMoogleMoogleCap',      firstClient = '20070903_0' },
    { itemId = xi.item.MOOGLE_ROD,      varName = 'festiveMoogleMoogleRod',      firstClient = '20060303_0' },
    { itemId = xi.item.HARPSICHORD,     varName = 'festiveMoogleHarpsichord',    firstClient = '20080613_0' },
    { itemId = xi.item.STUFFED_CHOCOBO, varName = 'festiveMooglestuffedChocobo', firstClient = '20081203_3' },
    { itemId = xi.item.TIDAL_TALISMAN,  varName = 'festiveMoogleTidalTalisman',  firstClient = '20081203_3' },
    { itemId = xi.item.DESTRIER_BERET,  varName = 'festiveMoogleDestrierBeret',  firstClient = '20111021_1' },
}

-- In a fixed order, so the line picked at the end is the one that was offered.
local function getOwedGifts(player)
    local owedGifts = {}

    for _, gift in ipairs(legacyGifts) do
        if
            player:getCharVar(gift.varName) == 1 and
            player:isClientVersionAfter(gift.firstClient, true)
        then
            table.insert(owedGifts, gift)
        end
    end

    return owedGifts
end

m:addOverride('xi.festiveMoogle.onTrigger', function(player, npc)
    if player:isClientVersionAfter(splitMenuClient, true) then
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
        player:isClientVersionAfter(splitMenuClient, true) or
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
