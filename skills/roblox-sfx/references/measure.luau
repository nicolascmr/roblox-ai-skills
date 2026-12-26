--!strict
-- A caller supplies only the specific test sounds to inspect after loading.
return function(selection: { [string]: {Sound | AudioPlayer} })
    local roles = {}
    for role, sounds in pairs(selection) do
        local takes = {}
        for _, sound in ipairs(sounds) do
            local source = if sound:IsA("AudioPlayer") then sound.Asset else sound.SoundId
            local ready = if sound:IsA("AudioPlayer") then sound.IsReady else sound.IsLoaded
            local asset = string.match(source, "^rbxassetid://(%d+)$")
            assert(asset, "Expected a numeric asset identifier")
            table.insert(takes, {id = asset, loaded = ready, seconds = sound.TimeLength})
        end
        roles[role] = takes
    end
    return roles
end
