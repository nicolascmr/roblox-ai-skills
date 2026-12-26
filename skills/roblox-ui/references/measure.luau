--!strict
-- Pass an explicit selection on the test client after layout settles.
-- Exports dimensions only, never text or player identifiers.
type Selection = { key: string, object: GuiObject, background: boolean?, extends: string? }
return function(selection: { Selection })
    local items = {}
    local containers: { [Instance]: number } = {}
    local nextId = 0
    local function containerId(node: Instance): number
        if not containers[node] then
            nextId += 1
            containers[node] = nextId
        end
        return containers[node]
    end
    for _, entry in ipairs(selection) do
        local obj = entry.object
        local pos, size = obj.AbsolutePosition, obj.AbsoluteSize
        local visible = obj:IsDescendantOf(game)
        local active = obj.Active and obj.Interactable
        local space: string? = nil
        local parent: Instance? = obj
        while parent do
            if parent:IsA("GuiObject") then
                visible = visible and parent.Visible
                active = active and parent.Interactable
            elseif parent:IsA("ScreenGui") or parent:IsA("BillboardGui") or parent:IsA("SurfaceGui") then
                space = space or parent.ClassName
                visible = visible and parent.Enabled
            end
            parent = parent.Parent
        end
        local row: { [string]: any } = {
            name = entry.key, rect = {pos.X, pos.Y, size.X, size.Y},
            visible = visible, active = active, background = entry.background == true,
            touch = obj:IsA("GuiButton"),
            space = space or "ScreenGui", extends = entry.extends,
        }
        -- Anonymous indices only. The checker verifies containment and ambiguity.
        if obj:IsA("GuiButton") then
            row.node = containerId(obj)
            if obj.Parent then row.parent = containerId(obj.Parent) end
            row.touchArea = obj.Name == "TouchArea"
        end
        if obj:IsA("TextLabel") or obj:IsA("TextButton") or obj:IsA("TextBox") then
            local bounds = obj.TextBounds
            row.TextBounds = {bounds.X, bounds.Y}
            row.TextFits = obj.TextFits
        end
        table.insert(items, row)
    end
    return items
end
