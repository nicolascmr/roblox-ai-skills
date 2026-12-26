// Fixed schema. Never pass arbitrary instance trees or timeline properties to the simulator.
(function(root) {
  "use strict";
  function need(ok, where) { if (!ok) throw Error(where); }
  function num(v,lo,hi) {need(Number.isFinite(v) && v>=lo && v<=hi,"nombre hors limites");return v;}
  function seq(s, color) {
    need(Array.isArray(s) && s.length>=2 && s.length<=20,"2–20 clés");
    let last=-1;
    const out=s.map(row=>{
      need(Array.isArray(row)&&row.length===2,"clé [t,valeur]");
      const [t,v]=row;
      need(num(t,0,1)>last,"ordre des clés"); last=t;
      if(color) need(typeof v==="string" && /^#[a-f0-9]{6}$/i.test(v),"couleur hex");
      else num(v,0,30);
      return [t,v];
    });
    need(out[0][0]===0 && last===1,"extrémités 0 et 1");
    return out;
  }
  function sample(s,t) {
    let i=1;
    while(i<s.length-1 && t>s[i][0])i++;
    const [u,a]=s[i-1],[v,b]=s[i], k=(t-u)/(v-u);
    if(typeof a==="number") return a+(b-a)*k;
    return "rgb("+[1,3,5].map(j=>{
      const c=parseInt(a.slice(j,j+2),16),d=parseInt(b.slice(j,j+2),16);
      return Math.round(c+(d-c)*k);
    }).join(",")+")";
  }
  function compile(d) {
    need(Array.isArray(d.emitters)&&d.emitters.length>0&&d.emitters.length<=16,"1–16 émetteurs");
    let duration=0,total=0;
    const emitters=d.emitters.map(e=>{
      need(Number.isInteger(e.count),"nombre entier");
      const at=Math.round(num(e.at,0,6)*60)/60, life=num(e.life,.05,6);
      total+=num(e.count,1,512);duration=Math.max(duration,at+life);
      return {at,life,count:e.count,spread:num(e.spread,0,180),speed:num(e.speed,0,500),
        gravity:num(e.gravity,-500,500),color:seq(e.color,true),size:seq(e.size,false)};
    });
    need(total<=2048,"2048 particules maximum");
    const peak=Math.max(...emitters.map(a=>emitters.reduce((n,e)=>n+(e.at<=a.at&&e.at+e.life>a.at?e.count:0),0)));
    const seed=num(d.seed??1,0,4294967295),budget=num(d.budget??2048,1,2048);
    return {duration,total,seed,budget,peak,emitters};
  }
  function player(recipe) {
    const world=new root.VFXSIM.World({seed:recipe.seed,instances:recipe.emitters.map((e,i)=>({
      class:"Attachment",name:"Origin"+i,children:[{class:"ParticleEmitter",name:"Burst",props:{
        Enabled:false, Rate:0,Speed:{NumberRange:[e.speed*.6,e.speed]},
        Lifetime:{NumberRange:[e.life*.7,e.life]},SpreadAngle:{Vector2:[e.spread,e.spread]},
        Acceleration:{Vector3:[0,-e.gravity,0]}}}]
    }))});
    let last=-1;
    return function(t) {
      const frame=Math.round(num(t,0,12)*60);
      if(frame<last){world.reset();last=-1;}
      while(last<frame) {
        last++;
        if(last>0) world.step();
        recipe.emitters.forEach((e,i)=>{
          if(Math.round(e.at*60)===last) world.emit(world.all[2*i+1],e.count);
        });
      }
      const points=[];
      recipe.emitters.forEach((e,i)=>{
        for(const q of world.all[2*i+1].parts){
          const k=q.age/q.life;
          points.push({p:q.pos,size:sample(e.size,k),color:sample(e.color,k),alpha:1-k});
        }
      });
      return points;
    };
  }
  root.Recipe={compile,player};
})(globalThis);
