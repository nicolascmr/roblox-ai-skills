"use strict";
const $=id=>document.getElementById(id);
const canvas=document.querySelector("canvas");
const ctx=canvas.getContext("2d");
const presets=[{
  "seed": 71, "budget": 160,
  "emitters": [
    {"at": 0, "count": 72, "speed": 28, "life": 0.9, "spread": 165, "gravity": 24, "size": [[0,0.07],[0.12,0.36],[1,0]], "color": [[0,"#fff9ce"],[0.4,"#ff9b48"],[1,"#e54832"]]},
    {"at": 0.11, "count": 26, "speed": 11, "life": 1.12, "spread": 125, "gravity": -4, "size": [[0,0.05],[0.4,0.65],[1,0.1]], "color": [[0,"#8efffd"],[1,"#3586e8"]]}
  ]
}];
for(const [speed,spread,gravity,life] of [[22,21,32,1.3],[40,160,50,.6]]){
  const copy=structuredClone(presets[0]);
  Object.assign(copy.emitters[0],{speed,spread,gravity,life});
  copy.emitters[1].at=.23;
  presets.push(copy);
}
let current,step,timer=0,origin=0;
function draw(){
  const time=Number($("frame").value)/60;
  const particles=step(time);
  const a=Number($("yaw").value)*Math.PI/180, b=Number($("tilt").value)*Math.PI/180;
  const k=Number($("zoom").value);
  function project([x,y,z]){
    const f=z*Math.cos(a)-x*Math.sin(a), d=y*Math.sin(b)+f*Math.cos(b);
    const scale=k*1000/Math.max(300,1000-d*k);
    return [560+(x*Math.cos(a)+z*Math.sin(a))*scale,420-(y*Math.cos(b)-f*Math.sin(b))*scale,scale];
  }
  ctx.clearRect(0,0,1120,760);
  ctx.strokeStyle="#26334b";ctx.beginPath();
  for(let i=-30;i<=30;i+=3)for(let axis=0;axis<2;axis++){
    const p=t=>project(axis?[i,0,t]:[t,0,i]).slice(0,2);
    ctx.moveTo(...p(-30));ctx.lineTo(...p(30));
  }
  ctx.stroke();ctx.globalCompositeOperation="lighter";
  for(const q of particles){
    const [x,y,s]=project(q.p);
    ctx.globalAlpha=q.alpha;ctx.fillStyle=q.color;
    ctx.beginPath();ctx.arc(x,y,s*q.size,0,2*Math.PI);ctx.fill();
  }
  ctx.globalAlpha=1;ctx.globalCompositeOperation="source-over";
  $("stats").textContent=particles.length+" actives · pic théorique "+current.peak+" / "+current.budget;
  $("time").textContent=time.toFixed(3)+" s";
}
function stop(){cancelAnimationFrame(timer);timer=0;$("play").textContent="Lecture";}
function animate(now){
  $("frame").value=Math.floor((now-origin)*.06)%(1+Number($("frame").max));
  draw();timer=requestAnimationFrame(animate);
}
function apply(){
  stop();
  try{
    const parsed=Recipe.compile(JSON.parse($("recipe").value));
    current=parsed;step=Recipe.player(current);
    $("frame").max=Math.ceil(current.duration*60);
    $("frame").value=Math.round(Number($("frame").max)*.29);
    $("status").textContent=current.peak>current.budget?"Budget dépassé":"Recette valide";
    draw();
  }catch(e){$("status").textContent="Recette refusée · "+e.message.slice(0,75);}
}
function preset(){
  $("recipe").value=JSON.stringify(presets[$("preset").selectedIndex],null,2);apply();
}
$("preset").onchange=preset;
$("apply").onclick=apply;
$("play").onclick=()=>{
  if(timer){stop();return;}
  origin=performance.now()-Number($("frame").value)*1000/60;
  $("play").textContent="Pause";timer=requestAnimationFrame(animate);
};
for(const id of ["yaw","tilt","zoom","frame"]) $(id).oninput=()=>{stop();draw();};
preset();
