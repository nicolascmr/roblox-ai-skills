// Orthographic contact sheet, no browser, HTTP, asset loads or Luau exporter.
"use strict";
const { World } = require("./sim.cjs");
const args = process.argv.slice(2).map(Number);
const [count, speed, life, spread, gravity] = args;
if (args.length !== 5 || !args.every(Number.isFinite) || !Number.isInteger(count) ||
    count < 1 || count > 512 || speed <= 0 || speed > 500 || life < .1 || life > 10 ||
    spread < 0 || spread > 180 || Math.abs(gravity) > 500)
  throw Error("count 1..512, speed (0..500], lifetime .1..10, spread 0..180, downward acceleration -500..500");
const world = new World({instances:[{class:"Attachment", name:"Origin",children:[
  {class:"ParticleEmitter",name:"Burst",props:{Enabled:false,Rate:0,
   Speed:{NumberRange:[speed*.6,speed]}, Lifetime:{NumberRange:[life*.7,life]},
   SpreadAngle:{Vector2:[spread,spread]}, Acceleration:{Vector3:[0,-gravity,0]}}}
]}]});
const emitter = world.all[1];
world.emit(emitter,count);
const scale = 86 / (speed*life + .5*Math.abs(gravity)*life**2);
const xml = ['<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="240" viewBox="0 0 1200 240">'];
for(let i=0;i<5;i++){
  world.seek(i*life/4);
  xml.push(`<g transform="translate(${i*240},0)"><rect width="239" height="240" fill="#121929"/><text x="12" y="24" fill="#bcbfda" font-family="monospace">${world.time.toFixed(2)} s · ${emitter.parts.length} alive</text>`);
  for(const p of emitter.parts){
    const [x,y]=p.pos;
    const k=1-p.age/p.life;
    xml.push(`<circle cx="${120+x*scale}" cy="${126-y*scale}" r="${1+3*k}" fill="#ffbc66" opacity="${k}"/>`);
  }
  xml.push("</g>");
}
console.log(xml.join("\n")+"</svg>");
