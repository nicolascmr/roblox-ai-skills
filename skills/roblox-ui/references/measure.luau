--!strict
-- Pass an explicit selection on the test client after layout settles.
-- Exports dimensions only, never text or player identifiers.
type Selection = { key: string, object: GuiObject, background: boolean? }
return function(selection: { Selection })
    local items = {}
    for _, entry in ipairs(selection) do
        local obj = entry.object
        local pos, size = obj.AbsolutePosition, obj.AbsoluteSize
        local visible = obj:IsDescendantOf(game)
        local active = obj.Active and obj.Interactable
        local parent: Instance? = obj
        while parent do
            if parent:IsA("GuiObject") then
                visible = visible and parent.Visible
                active = active and parent.Interactable
            elseif parent:IsA("ScreenGui") then
                visible = visible and parent.Enabled
            end
            parent = parent.Parent
        end
        local row: { [string]: any } = {
            name = entry.key, rect = {pos.X, pos.Y, size.X, size.Y},
            visible = visible, active = active, background = entry.background == true,
            touch = obj:IsA("GuiButton"),
        }
        if obj:IsA("TextLabel") or obj:IsA("TextButton") or obj:IsA("TextBox") then
            local bounds = obj.TextBounds
            row.TextBounds = {bounds.X, bounds.Y}
            row.TextFits = obj.TextFits
        end
        table.insert(items, row)
    end
    return items
end
