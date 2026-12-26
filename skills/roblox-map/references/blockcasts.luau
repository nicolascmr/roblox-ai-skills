--!strict
-- Same center path and full dimensions as check.py. Supply the game's query filters.
return function(world: WorldRoot, spec: {[string]: any}, params: RaycastParams)
    local fleet = spec.vehicles or {{name="body", size=spec.size}}
    local path = spec.path
    assert(#fleet > 0 and #fleet <= 24 and #path >= 2 and #fleet*(#path-1) <= 500, "Split casts")
    local samples = {}
    for _, vehicle in ipairs(fleet) do
        local pad = vehicle.padding or spec.padding
        local size = vehicle.size
        local dims = {size[1]+2*pad, size[2], size[3]+2*pad}
        local box = Vector3.new(dims[1],dims[2],dims[3])
        local dy = vehicle.offsetY or 0
        assert(pad >= 0 and math.min(size[1],size[2],size[3]) > 0, "Invalid dimensions")
        for i = 1, #path-1 do
            local a, b = path[i], path[i+1]
            local start = Vector3.new(a[1],a[2]+dy,a[3])
            local direction = Vector3.new(b[1],b[2]+dy,b[3]) - start
            local row: {[string]: any} = {
                vehicle=vehicle.name, segment=i, size=dims,
                origin={a[1],a[2]+dy,a[3]}, finish={b[1],b[2]+dy,b[3]}, yaw=a[4],
            }
            if (b[4]-a[4]) % 360 ~= 0 then
                row.skip = "turn"
            elseif direction.Magnitude == 0 then
                row.skip = "stationary"
            elseif direction.Magnitude > 1024 or math.max(dims[1],dims[2],dims[3]) > 512 then
                row.skip = "limit"
            else
                local cf = CFrame.new(start) * CFrame.Angles(0,math.rad(a[4]),0)
                local hit = world:Blockcast(cf,box,direction,params)
                row.hit = hit ~= nil
                if hit then row.distance = hit.Distance end
            end
            table.insert(samples,row)
        end
    end
    return samples
end
