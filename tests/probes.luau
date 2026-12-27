-- This file runs after engine.luau and the four local collector functions.
local clock=0
local function makeWatch() return timer({"one","two"},function() return clock end) end
local watch=makeWatch()
assert(not pcall(watch.mark,"two"))
clock=2
watch.mark("one")
clock=5
watch.setPhase("wait")
clock=7
watch.setPhase("intervention")
clock=8
watch.setPhase("play")
clock=11
watch.mark("two")
clock=23
watch.setPhase("intervention")
local trial=watch.finish("completed",false)
assert(trial.seconds[2]==11 and trial.timing.splits[1].play==2)
assert(trial.timing.total.play==8 and trial.timing.total.wait==2 and trial.timing.total.intervention==1)
assert(not pcall(watch.finish,"completed",false))
local early=makeWatch()
clock=25
assert(early.finish("stopped",false).timing.total.play==2)

local board={Enabled=true,AlwaysOnTop=false,Adornee=part(100,50,5),MaxDistance=0,
    SizeOffset={X=0,Y=0},AbsoluteSize={X=80,Y=40},ExtentsOffset=zero,ExtentsOffsetWorldSpace=zero,
    StudsOffset=zero,StudsOffsetWorldSpace=zero,IsDescendantOf=function() return true end}
local function probe()
    return billboards(world,camera,{{key="sign",gui=board}})[1]
end
assert(probe().status=="candidate")
world.blocker=part(50,20,1)
assert(probe().status=="rayHit")
world.blocker=board.Adornee
assert(probe().status=="hostHit")
board.AlwaysOnTop=true
local rays=world.rays
assert(probe().status=="candidate" and world.rays==rays)
board.MaxDistance=10
assert(probe().status=="tooFar")
board.MaxDistance=math.huge
board.SizeOffset={X=0.5,Y=0.5}
local rect=probe().rect
assert(rect[1]==100 and rect[2]==10)
board.Adornee=part(280,60,8)
assert(probe().status=="partial")
board.Adornee=part(400,60,8)
assert(probe().status=="outside")
board.Adornee=part(110,40,-2)
assert(probe().status=="behind")
board.ExtentsOffset=Vector3.new(1,0,0)
assert(probe().status=="needsCenter")
board.Enabled=false
assert(probe().status=="disabled")

local path={{0,2,0,90},{30,2,0,90},{30,2,0,80},{30,2,0,80},{1200,2,0,80}}
local casts=blockcasts(world,{path=path,padding=1,vehicles={{name="van",size={4,3,6},offsetY=1}}},"test")
assert(world.casts==1 and casts[1].hit and casts[1].distance==11 and casts[1].size[3]==8)
assert(casts[2].skip=="turn" and casts[3].skip=="stationary" and casts[4].skip=="limit")

local a,b,c=part(10,20,3),part(30,40,5),part(60,70,6)
local options={world=world,camera=camera,stateOf=function(p) return if p==b then "parked" else "active" end}
b.Transparency=1
local first,old=pool({group={a,b}},options)
assert(first[1].activity.visibleEstimate==0 and first[1].activity.projected==1)
world.blocker=nil
a.CFrame=CFrame.new(a.Position,math.rad(5))
b.CFrame=CFrame.new(Vector3.new(31,40,5))
local result=pool({group={a,b,c}},options,old)
local r=result[1].activity
assert(r.moved==2 and r.compared==2 and r.movedParts==2 and r.comparedParts==2)
assert(r.active==2 and r.parked==1 and r.visibleEstimate==2)
assert(not pcall(pool,{g={a,a}},options))
local many={}
for i=1,501 do many[tostring(i)]={part(-1,-1,1)} end
assert(not pcall(pool,many,options))
local busy, pauses = {}, 0
for i=1,70 do busy[i]=part(30,40,5) end
options.raysPerBatch=32
options.yieldBatch=function() pauses+=1 end
b.Transparency=0
table.insert(busy,b)
local sampled,_,meta=pool({group=busy},options)
assert(pauses==2 and meta.batches==3 and meta.rays==70)
assert(sampled[1].activity.parked==1 and sampled[1].activity.projected==70)
local observer=makeWatch()
assert(not observer.observe("two"))
clock+=1
assert(observer.observe("one","wait") and not observer.observe("one"))
clock+=3
assert(observer.observe("two") and observer.finish("completed",false).timing.total.wait==3)
print("V2.2 collectors OK")
