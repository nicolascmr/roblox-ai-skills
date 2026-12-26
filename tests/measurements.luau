--!strict
-- Offline doubles for the read-only collectors. No Roblox session required.
local measure = require("../skills/roblox-ui/references/measure")
local audio = require("../skills/roblox-sfx/references/measure")
local inventory = require("../skills/roblox-3d-model/references/inventory")

local function instance(kind: string, parent: any?): any
    local obj: any = {
        ClassName = kind, Parent = parent, Enabled = true,
        Active = true, Interactable = true, Visible = true,
        AbsolutePosition = { X = 10, Y = 20 }, AbsoluteSize = { X = 50, Y = 60 },
        IsDescendantOf = function() return true end,
        GetDescendants = function() return {} end,
    }
    function obj:IsA(class: string)
        return class == kind or (kind == "GuiButton" and class == "GuiObject")
            or (class == "BasePart" and (kind == "Part" or kind == "MeshPart"))
    end
    return obj
end

local hud = instance("ScreenGui")
local button = instance("GuiButton", hud)
local hit = instance("GuiButton", button)
hit.Name = "TouchArea"
local world = instance("BillboardGui", hud)
local prompt = instance("GuiButton", world)
world.Enabled = false
local rows = measure({
    { key = "a", object = button }, { key = "b", object = hit },
    { key = "c", object = prompt },
})
assert(rows[1].space == "ScreenGui" and rows[1].node == rows[2].parent)
assert(rows[2].touchArea and rows[2].node ~= rows[1].node)
assert(rows[3].space == "BillboardGui" and not rows[3].visible)

local sound, player = instance("Sound"), instance("AudioPlayer")
sound.SoundId, sound.IsLoaded, sound.TimeLength = "rbxassetid://101", true, 0.3
player.Asset, player.IsReady, player.TimeLength = "rbxassetid://102", false, 0
local bank = audio({ pickup = { sound, player } })
assert(bank.pickup[1].loaded and bank.pickup[1].id == "101")
assert(not bank.pickup[2].loaded and bank.pickup[2].id == "102")

local model, mesh, box = instance("Model"), instance("MeshPart"), instance("Part")
model.GetDescendants = function() return { mesh, box } end
box.CanCollide = true
local stats = inventory({ test = { model } })[1]
assert(stats.instances == 1 and stats.meshParts == 1 and stats.otherParts == 1 and stats.collidable == 1)
assert(not pcall(inventory, { test = { model, mesh } }))
print("Luau measurements OK")
