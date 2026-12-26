--!strict
-- Explicit disjoint roots from one observed scene, grouped by technical alias.
return function(selection: { [string]: { Instance } })
    local rows = {}
    local seen: { [Instance]: boolean } = {}
    for name, roots in pairs(selection) do
        assert(#roots > 0, "Empty family")
        local mesh, other, collidable = 0, 0, 0
        local function inspect(obj: Instance)
            if obj:IsA("BasePart") then
                assert(not seen[obj], "Repeated part")
                seen[obj] = true
                if obj:IsA("MeshPart") then mesh += 1 else other += 1 end
                if obj.CanCollide then collidable += 1 end
            end
        end
        for _, root in ipairs(roots) do
            local before = mesh + other
            inspect(root)
            for _, obj in ipairs(root:GetDescendants()) do inspect(obj) end
            assert(mesh + other > before, "No parts under root")
        end
        table.insert(rows, {name=name, instances=#roots, meshParts=mesh, otherParts=other, collidable=collidable})
    end
    return rows
end
