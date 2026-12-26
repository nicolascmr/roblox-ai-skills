--!strict
-- Keep one picker per role. No instance or service access.
return function(ids: {string}, rng: Random)
    local n = #ids
    assert(n > 0, "Empty bank")
    local previous = 0
    return function(): string
        if n == 1 then
            return ids[1]
        end
        local nextIndex = rng:NextInteger(1, if previous == 0 then n else n - 1)
        if previous ~= 0 and nextIndex >= previous then
            nextIndex += 1
        end
        previous = nextIndex
        return ids[nextIndex]
    end
end
