--!strict
-- A caller supplies only the specific test sounds to inspect after loading.
return function(selection: { [string]: {Sound} })
    local roles = {}
    for role, sounds in pairs(selection) do
        local takes = {}
        for _, sound in ipairs(sounds) do
            local asset = string.match(sound.SoundId, "^rbxassetid://(%d+)$")
            assert(asset, "Expected a numeric asset identifier")
            table.insert(takes, {id = asset, loaded = sound.IsLoaded, seconds = sound.TimeLength})
        end
        roles[role] = takes
    end
    return roles
end
