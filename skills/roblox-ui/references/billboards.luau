--!strict
-- Read only. Explicit client selection, camera and optional ray filters.
type Entry = {key: string, gui: BillboardGui, center: Vector3?, params: RaycastParams?, content: GuiObject?}

local function probe(world: WorldRoot, camera: Camera, entry: Entry, viewer: Player?)
    local gui = entry.gui
    local target = gui.Adornee or gui.Parent
    if not gui.Enabled or not gui:IsDescendantOf(game) then return "disabled" end
    local content = entry.content
    if content then
        assert(content:IsDescendantOf(gui), "Content outside selection")
        local ancestor: Instance? = content
        while ancestor and ancestor ~= gui do
            if ancestor:IsA("GuiObject") and not ancestor.Visible then return "hidden" end
            if ancestor:IsA("CanvasGroup") and ancestor.GroupTransparency >= 1 then return "hidden" end
            ancestor = ancestor.Parent
        end
        if content.AbsoluteSize.X <= 0 or content.AbsoluteSize.Y <= 0 then return "noLayout" end
        if content:IsA("TextLabel") or content:IsA("TextButton") then
            if content.TextTransparency >= 1 and content.TextStrokeTransparency >= 1 then return "hidden" end
        end
    end
    if gui.PlayerToHideFrom then
        if viewer == nil then return "unknownViewer" end
        if gui.PlayerToHideFrom == viewer then return "hidden" end
    end
    if not target or not target:IsDescendantOf(world) then return "noTarget" end
    local point = entry.center
    if not point then
        if gui.ExtentsOffset.Magnitude > 0 or gui.ExtentsOffsetWorldSpace.Magnitude > 0 then
            return "needsCenter"
        end
        local anchor: Vector3
        if target:IsA("Attachment") then
            anchor = target.WorldPosition
        elseif target:IsA("BasePart") then
            anchor = target.Position
        else
            return "needsCenter"
        end
        point = anchor + gui.StudsOffsetWorldSpace + camera.CFrame:VectorToWorldSpace(gui.StudsOffset)
    end
    local delta = point - camera.CFrame.Position
    local distance = delta.Magnitude
    if gui.MaxDistance > 0 and distance > gui.MaxDistance then return "tooFar" end
    local pixel = camera:WorldToViewportPoint(point)
    if pixel.Z <= 0 then return "behind" end
    local size, offset, viewport = gui.AbsoluteSize, gui.SizeOffset, camera.ViewportSize
    if size.X <= 0 or size.Y <= 0 or viewport.X <= 0 or viewport.Y <= 0 then return "noLayout" end
    local x = pixel.X + (offset.X - 0.5) * size.X
    local y = pixel.Y - (offset.Y + 0.5) * size.Y
    local rect = {x, y, size.X, size.Y}
    if x >= viewport.X or y >= viewport.Y or x + size.X <= 0 or y + size.Y <= 0 then
        return "outside", rect, distance
    end
    if not gui.AlwaysOnTop then
        if distance > 15000 then return "rayLimit", rect, distance end
        local hit = world:Raycast(camera.CFrame.Position, delta, entry.params)
        if hit then
            local host = if target:IsA("Attachment") then target.Parent else target
            if hit.Instance == host then return "hostHit", rect, distance end
            return "rayHit", rect, distance
        end
    end
    if x < 0 or y < 0 or x + size.X > viewport.X or y + size.Y > viewport.Y then
        return "partial", rect, distance
    end
    return "candidate", rect, distance
end

return function(world: WorldRoot, camera: Camera, selection: {Entry}, viewer: Player?)
    assert(#selection > 0 and #selection <= 128, "Split selection")
    local rows = {}
    for _, entry in ipairs(selection) do
        local status, rect, distance = probe(world, camera, entry, viewer)
        table.insert(rows, {name=entry.key, status=status, rect=rect, distance=distance,
            alwaysOnTop=entry.gui.AlwaysOnTop})
    end
    return rows
end
