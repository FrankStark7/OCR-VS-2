local addonName = ...

local PREFIX = "|cff4ade80AuraSpellTest|r"

local function Print(message)
    DEFAULT_CHAT_FRAME:AddMessage(string.format("%s: %s", PREFIX, message))
end

local function Trim(message)
    if not message then
        return ""
    end
    return message:match("^%s*(.-)%s*$")
end

local function GetAuraData(unit, index, filter)
    if C_UnitAuras and C_UnitAuras.GetAuraDataByIndex then
        return C_UnitAuras.GetAuraDataByIndex(unit, index, filter)
    end

    local name, icon, count, debuffType, duration, expirationTime, source, isStealable,
        nameplateShowPersonal, spellId = UnitAura(unit, index, filter)
    if not name then
        return nil
    end

    return {
        name = name,
        icon = icon,
        applications = count,
        debuffType = debuffType,
        duration = duration,
        expirationTime = expirationTime,
        sourceUnit = source,
        isStealable = isStealable,
        nameplateShowPersonal = nameplateShowPersonal,
        spellId = spellId,
    }
end

local function FormatRemaining(expirationTime)
    if not expirationTime or expirationTime == 0 then
        return "n/a"
    end
    local remaining = expirationTime - GetTime()
    if remaining < 0 then
        remaining = 0
    end
    return string.format("%.1fs", remaining)
end

local function ReportAuras(unit, label, filter)
    local index = 1
    local count = 0
    while true do
        local aura = GetAuraData(unit, index, filter)
        if not aura then
            break
        end
        local stacks = aura.applications or 0
        local stackText = stacks > 1 and (" x" .. stacks) or ""
        Print(string.format(
            "%s %d: %s (spellId %s%s, remaining %s)",
            label,
            index,
            aura.name or "Unknown",
            aura.spellId or "?",
            stackText,
            FormatRemaining(aura.expirationTime)
        ))
        index = index + 1
        count = count + 1
    end

    if count == 0 then
        Print(string.format("No %s auras found.", label:lower()))
    end
end

local function ReportTargetAuras()
    if not UnitExists("target") then
        Print("No target selected.")
        return
    end

    Print("Scanning target auras...")
    ReportAuras("target", "Helpful", "HELPFUL")
    ReportAuras("target", "Harmful", "HARMFUL")
end

local function GetCastingInfo(unit)
    local name, text, texture, startTimeMS, endTimeMS, isTradeSkill, castID, notInterruptible, spellId =
        UnitCastingInfo(unit)
    local isChannel = false
    if not name then
        name, text, texture, startTimeMS, endTimeMS, isTradeSkill, notInterruptible, spellId = UnitChannelInfo(unit)
        if name then
            isChannel = true
        end
    end

    return name, spellId, startTimeMS, endTimeMS, notInterruptible, isChannel
end

local function ReportTargetCasting()
    if not UnitExists("target") then
        Print("No target selected.")
        return
    end

    local name, spellId, startTimeMS, endTimeMS, notInterruptible, isChannel = GetCastingInfo("target")
    if not name then
        Print("Target is not casting.")
        return
    end

    local duration = 0
    if startTimeMS and endTimeMS then
        duration = math.max(0, (endTimeMS - startTimeMS) / 1000)
    end

    local mode = isChannel and "channeling" or "casting"
    local interruptible = notInterruptible and "not interruptible" or "interruptible"
    Print(string.format(
        "Target %s %s (spellId %s, %.1fs, %s).",
        mode,
        name,
        spellId or "?",
        duration,
        interruptible
    ))
end

local function ReportTargetSummary()
    if not UnitExists("target") then
        Print("No target selected.")
        return
    end

    local name = UnitName("target") or "Unknown"
    local level = UnitLevel("target")
    local guid = UnitGUID("target") or "unknown"
    Print(string.format("Target: %s (level %s, guid %s)", name, level or "?", guid))
    ReportTargetCasting()
    ReportTargetAuras()
end

local function InitDB()
    if not AuraSpellTestDB then
        AuraSpellTestDB = {}
    end
    if AuraSpellTestDB.auto == nil then
        AuraSpellTestDB.auto = true
    end
end

SLASH_AURASPELLTEST1 = "/astest"
SlashCmdList.AURASPELLTEST = function(message)
    local command = Trim(message):lower()
    if command == "" or command == "all" then
        ReportTargetSummary()
    elseif command == "auras" then
        ReportTargetAuras()
    elseif command == "cast" then
        ReportTargetCasting()
    elseif command == "auto" then
        AuraSpellTestDB.auto = not AuraSpellTestDB.auto
        Print(string.format("Auto reporting %s.", AuraSpellTestDB.auto and "enabled" or "disabled"))
    else
        Print("Usage: /astest [all|auras|cast|auto]")
    end
end

local frame = CreateFrame("Frame")
frame:RegisterEvent("PLAYER_LOGIN")
frame:RegisterEvent("PLAYER_TARGET_CHANGED")
frame:RegisterEvent("UNIT_SPELLCAST_START")
frame:RegisterEvent("UNIT_SPELLCAST_CHANNEL_START")

frame:SetScript("OnEvent", function(_, event, unit)
    if event == "PLAYER_LOGIN" then
        InitDB()
        Print("Loaded. Use /astest for target info; /astest auto toggles auto reporting.")
        return
    end

    if event == "PLAYER_TARGET_CHANGED" then
        if AuraSpellTestDB and AuraSpellTestDB.auto then
            ReportTargetSummary()
        end
        return
    end

    if (event == "UNIT_SPELLCAST_START" or event == "UNIT_SPELLCAST_CHANNEL_START") and unit == "target" then
        if AuraSpellTestDB and AuraSpellTestDB.auto then
            ReportTargetCasting()
        end
    end
end)
