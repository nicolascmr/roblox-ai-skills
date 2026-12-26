"use strict";
require("./sim.js");
require("./recipe.js");
const chunks=[];
let bytes=0;
process.stdin.on("data",chunk=>{
  bytes+=chunk.length;
  if(bytes>100000){console.error("100 kB max");process.exit(2);}
  chunks.push(chunk);
});
process.stdin.on("end",()=>{
  try{
    const recipe=Recipe.compile(JSON.parse(Buffer.concat(chunks).toString()));
    const step=Recipe.player(recipe);
    const counts=Array.from({length:Math.ceil(recipe.duration*60)+1},(_,i)=>step(i/60).length);
    const issues=recipe.peak>recipe.budget?["peak exceeds budget"]:[];
    if(process.argv[2]==="--luau"){
      if(issues.length)throw Error(issues[0]);
      // Only validated numbers, hex color strings and fixed field names enter Luau.
      const table=v=>Array.isArray(v)?"{"+v.map(table).join(",")+"}":
        typeof v==="object"?"{"+Object.entries(v).map(([k,x])=>k+" = "+table(x)).join(",")+"}":JSON.stringify(v);
      console.log("--!strict\nreturn "+table(recipe.emitters));
    }else console.log(JSON.stringify({duration:recipe.duration,total:recipe.total,bound:recipe.peak,simulated:Math.max(...counts),issues}));
    if(issues.length)process.exitCode=1;
  }catch(e){console.error("Invalid recipe:",e.message.slice(0,120));process.exitCode=2;}
});
