--!strict
-- Compare selected roots only. Keep the second return locally between calls.
type Pose = {root: Instance, cf: CFrame}
type Snapshot = {[BasePart]: Pose}
type Options = {
    world: WorldRoot, camera: Camera, params: RaycastParams?,
    stateOf: (Instance) -> string,
    studs: number?, degrees: number?,
}
return function(selection: {[string]: {Instance}}, options: Options, previous: Snapshot?)
    local nextSample: Snapshot = {}
    local rows = {}
    local shift = options.studs or 0.001
    local angle = options.degrees or 0.1
    assert(shift >= 0 and angle >= 0 and angle <= 180, "Invalid thresholds")
    local rootsSeen, partsSeen, rays = 0, 0, 0
    for name, roots in pairs(selection) do
        assert(#rows < 500, "Split families")
        assert(#roots > 0, "Empty family")
        local mesh, other, collidable = 0, 0, 0
        local counts: {[string]: number} = {
            active=0, parked=0, unknown=0, projected=0, visibleEstimate=0,
            compared=0, moved=0, comparedParts=0, movedParts=0,
        }
        for _, root in ipairs(roots) do
            rootsSeen += 1
            assert(rootsSeen <= 2000, "Split roots")
            local state = options.stateOf(root)
            assert(state=="active" or state=="parked" or state=="unknown", "Invalid pool state")
            counts[state] += 1
            local moved, compared, projected, visible = false, false, false, false
            local before = partsSeen
            local function inspect(obj: Instance)
                if not obj:IsA("BasePart") then return end
                partsSeen += 1
                assert(partsSeen <= 50000 and not nextSample[obj], "Repeated part or oversized selection")
                if obj:IsA("MeshPart") then mesh += 1 else other += 1 end
                if obj.CanCollide then collidable += 1 end
                local cf = obj.CFrame
                nextSample[obj] = {root=root, cf=cf}
                local last = if previous then previous[obj] else nil
                if last and last.root == root then
                    compared = true
                    counts.comparedParts += 1
                    local delta = last.cf:ToObjectSpace(cf)
                    local _, radians = delta:ToAxisAngle()
                    if delta.Position.Magnitude > shift or math.deg(math.abs(radians)) > angle then
                        moved = true
                        counts.movedParts += 1
                    end
                end
                if visible or not obj:IsDescendantOf(options.world) or obj.Transparency >= 1 or obj.LocalTransparencyModifier >= 1 then return end
                local point, inFrame = options.camera:WorldToViewportPoint(obj.Position)
                if not inFrame or point.Z <= 0 then return end
                projected = true
                local origin = options.camera.CFrame.Position
                local line = obj.Position - origin
                rays += 1
                assert(rays <= 2048 and line.Magnitude <= 15000, "Split visibility probes or reduce range")
                local hit = options.world:Raycast(origin,line,options.params)
                if not hit or hit.Instance == obj then visible = true end
            end
            inspect(root)
            for _, obj in ipairs(root:GetDescendants()) do inspect(obj) end
            assert(partsSeen > before, "No parts under root")
            if compared then counts.compared += 1 end
            if moved then counts.moved += 1 end
            if projected then counts.projected += 1 end
            if visible then counts.visibleEstimate += 1 end
        end
        table.insert(rows, {name=name, instances=#roots, meshParts=mesh, otherParts=other,
            collidable=collidable, activity=counts})
    end
    return rows, nextSample
end
