-- Isolated doubles. verify.py appends reviewed collectors and tests to this chunk.
local Vector3 = {}
local mt = {}
function Vector3.new(x,y,z)
    return setmetatable({X=x,Y=y,Z=z,Magnitude=math.sqrt(x*x+y*y+z*z)},mt)
end
function mt.__add(a,b) return Vector3.new(a.X+b.X,a.Y+b.Y,a.Z+b.Z) end
function mt.__sub(a,b) return Vector3.new(a.X-b.X,a.Y-b.Y,a.Z-b.Z) end
local zero = Vector3.new(0,0,0)
local CFrame = {}
local cf = {}
function CFrame.new(pos,yaw)
    return setmetatable({Position=pos, yaw=yaw or 0},cf)
end
function CFrame.Angles(_,angle,_) return CFrame.new(zero,angle) end
function cf.__mul(a,b) return CFrame.new(a.Position,a.yaw+b.yaw) end
cf.__index = cf
function cf:VectorToWorldSpace(offset) return offset end
function cf:ToObjectSpace(b) return CFrame.new(b.Position-self.Position,b.yaw-self.yaw) end
function cf:ToAxisAngle() return zero,self.yaw end
local camera = {CFrame=CFrame.new(zero),ViewportSize={X=300,Y=200}}
function camera:WorldToViewportPoint(p)
    return p, p.X>0 and p.Y>0 and p.X<300 and p.Y<200 and p.Z>0
end
local world = {rays=0,casts=0}
function world:Raycast(origin,line,params)
    self.rays+=1
    assert(origin==zero and line.Magnitude>0)
    if self.blocker then return {Instance=self.blocker} end
    return nil
end
function world:Blockcast(frame,box,line,params)
    self.casts+=1
    assert(params=="test" and box.X==6 and box.Y==3 and box.Z==8)
    assert(frame.Position.Y==3 and frame.yaw==math.rad(90) and line.X==30)
    return {Distance=11}
end
local function part(x,y,z)
    local p=Vector3.new(x,y,z)
    return {Position=p,CFrame=CFrame.new(p),CanCollide=false,Transparency=0,LocalTransparencyModifier=0,
        IsA=function(_,kind) return kind=="BasePart" end,
        GetDescendants=function() return {} end,
        IsDescendantOf=function(_,w) return w==world end}
end
