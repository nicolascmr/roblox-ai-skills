--!strict
-- A local stopwatch. No event handler or background task survives its caller.
type Phase = "play" | "wait" | "intervention"
type Split = { play: number, wait: number, intervention: number }

return function(steps: {string}, clock: (() -> number)?)
    assert(#steps > 0 and #steps <= 40, "Invalid steps")
    local known: {[string]: boolean} = {}
    for _, step in ipairs(steps) do
        assert(#step > 0 and not known[step], "Duplicate or empty step")
        known[step] = true
    end
    local now = clock or os.clock
    local start = now()
    local previous = start
    local phase: Phase = "play"
    local total: Split = {play=0, wait=0, intervention=0}
    local times: {number} = {}
    local splits: {Split} = {}
    local closed = false
    local function tickClock(): number
        assert(not closed, "Trial closed")
        local t = now()
        assert(t >= previous and t-start <= 86400, "Invalid clock")
        local dt = t-previous
        if phase == "play" then total.play += dt
        elseif phase == "wait" then total.wait += dt
        else total.intervention += dt end
        previous = t
        return t-start
    end
    local function setPhase(nextPhase: Phase)
        assert(not closed, "Trial closed")
        assert(nextPhase=="play" or nextPhase=="wait" or nextPhase=="intervention", "Bad phase")
        if #times == #steps then return end -- freeze at the last milestone
        tickClock()
        phase = nextPhase
    end
    local function mark(step: string)
        assert(step == steps[#times+1] and #times < #steps, "Unexpected step")
        table.insert(times,tickClock())
        table.insert(splits,table.clone(total))
    end
    -- Feed ordered observations from an existing test driver. Repeated polls
    -- are harmless. No signal connections, background work or simulated input.
    local function observe(step: string, nextPhase: Phase?): boolean
        assert(known[step] and not closed, "Unknown step or closed trial")
        if steps[#times+1] ~= step then return false end
        mark(step)
        if nextPhase then setPhase(nextPhase) end
        return true
    end
    local function finish(outcome: string, assisted: boolean)
        assert(not closed and type(assisted)=="boolean", "Invalid trial")
        assert(outcome=="completed" or outcome=="stopped" or outcome=="interrupted", "Bad outcome")
        assert((outcome=="completed") == (#times==#steps), "Completion mismatch")
        if outcome~="completed" then tickClock() end
        closed = true
        local trial: {[string]:any} = {outcome=outcome, assisted=assisted, seconds=times,
            timing={splits=splits, total=table.clone(total)}}
        return trial
    end
    return {setPhase=setPhase, mark=mark, observe=observe, finish=finish}
end
