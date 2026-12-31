// stage.js : turns a short film description into a film. You write film.js, this file does the rest:
// shots, words that build from cubes on the sung second, scene changes, handle, sizes. See guide/ENGINE.md.
import {T,Renderer,M,Boxes,Geo,wordCubes,cubeWall,drift,clamp,lerp,ss,eIO,eO,eI,rng,hex} from './mc.js';
import {Changes,wordMask} from './trans.js';
import {Person} from './people.js';
export * from './mc.js';export {VX,loadVox,toVox,fromVox} from './voxel.js';export * from './people.js';export * from './models.js';export {lantern,house} from './kit.js';export {lights,fall,waterLamps,firework,bird} from './props.js';
const L=h=>hex(h).map(v=>Math.pow(v,2.2));
const KEYS=['skyT','skyM','skyH','sunC','ambT','ambB','lampC','glowC','discC'];
// a look = light and sky of a shot. colours as '#rrggbb'. look('dusk',{sunI:2}) = a ready one with changes
const RAW={
 day:{skyT:'#4f8fe0',skyM:'#a9d0f5',skyH:'#e8f0ff',sun:[-.42,.80,.38],sunC:'#fff0cc',sunI:2.9,ambT:'#b4ceff',ambB:'#a99a80',ambI:.62,lamp:.6,stars:0,glowI:.1,sunSize:0,fogA:.004,exp:.84,sat:1.26},
 morning:{skyT:'#3f86e6',skyM:'#8ec6f8',skyH:'#ffd2a0',sun:[-.35,.42,.72],sunC:'#ffd6a0',sunI:2.7,ambT:'#a4c4ff',ambB:'#c99a78',ambI:.72,lamp:.8,stars:0,glowI:.3,sunSize:0,fogA:.0055,exp:.92,sat:1.32},
 sunset:{skyT:'#2f4db0',skyM:'#d8708a',skyH:'#ffb45a',sun:[-.03,.085,-.95],sunC:'#ffc070',sunI:2.6,ambT:'#d8a0c8',ambB:'#d08a60',ambI:.78,lamp:1.5,stars:.15,glowI:.38,sunSize:.12,discC:'#ffb84a',discI:1.7,fogA:.008,exp:.86,sat:1.24},
 dusk:{skyT:'#22306e',skyM:'#8a5aa6',skyH:'#ff9c62',sun:[.82,.30,-.45],sunC:'#ffb070',sunI:2.5,ambT:'#a094e4',ambB:'#c47c62',ambI:.88,lamp:1.4,stars:.25,glowI:.55,sunSize:0,fogA:.010,exp:.92,sat:1.2},
 night:{skyT:'#0a1238',skyM:'#1f2f78',skyH:'#5a4f9c',sun:[.35,.62,.70],sunC:'#8fb0ff',sunI:.95,ambT:'#4a5fb8',ambB:'#2c2a55',ambI:.62,lamp:2.6,stars:1,glowI:.15,sunSize:0,fogA:.010,exp:1.06,sat:1.2},
 moon:{skyT:'#0b1446',skyM:'#24408f',skyH:'#7d6fc0',sun:[-.13,.25,-.96],sunC:'#9fbcff',sunI:1.5,ambT:'#5d74cc',ambB:'#4a4478',ambI:.72,lamp:2.6,stars:1.1,glowI:.30,sunSize:.165,moon:1,discC:'#fff6dc',discI:1.25,fogA:.007,exp:1.12,sat:1.22},
 storm:{skyT:'#070c22',skyM:'#142552',skyH:'#2f4a8c',sun:[.5,.6,.62],sunC:'#8aa4e0',sunI:1.0,ambT:'#4a5c92',ambB:'#23253f',ambI:.95,lamp:2.8,stars:0,glowI:.05,sunSize:0,fogA:.012,exp:1.05,sat:1.12},
 festival:{skyT:'#141a56',skyM:'#6a3f9c',skyH:'#ff8a5c',sun:[-.25,.42,.80],sunC:'#ffc48a',sunI:1.7,ambT:'#8d7fdc',ambB:'#c47a68',ambI:.72,lamp:1.3,stars:.9,glowI:.25,sunSize:0,fogA:.007,exp:.96,sat:1.28}};
export function look(name,more={}){const o=Object.assign({},RAW[name]||RAW.day,more),e=Object.assign({},o);for(const k of KEYS)e[k]=L(o[k]||({lampC:'#ffae55',glowC:o.sunC,discC:o.sunC})[k]);return e}
export function mixLook(a,b,k){const o={};for(const q in a){const x=a[q],y=b[q];o[q]=Array.isArray(x)?x.map((v,i)=>lerp(v,(y||x)[i],k)):typeof x==='number'?lerp(x,y==null?x:y,k):x}for(const q in b)if(o[q]==null)o[q]=b[q];return o}
export const mix3=(a,b,k)=>a.map((v,i)=>lerp(v,b[i],k));
// colours of a word: c1 top, c2 bottom, out = outline and depth
export const WORDS={gold:{c1:'#fff6da',c2:'#ffd06a',out:'#a3283e'},pink:{c1:'#ffe3ee',c2:'#ff7fae',out:'#8e1f4e'},wood:{c1:'#ffe2a6',c2:'#e89a3c',out:'#6a3416'},ice:{c1:'#ffffff',c2:'#a8d4ff',out:'#22346e'},fire:{c1:'#fff2b8',c2:'#ff9a2e',out:'#9c2414'},red:{c1:'#ff7d7a',c2:'#e02848',out:'#fff0dc'},leaf:{c1:'#f0ffc8',c2:'#8fd14a',out:'#1f5a2c'}};
// names of the scene changes -> number in trans.js, and how long each one takes
export const CHANGES={word:[1,.58],flip:[2,.48],columns:[3,.48],water:[4,.62],heart:[5,.50],block:[6,.54],pixels:[7,.44],gold:[8,.52]};
const COL={flip:[.86,.55,.27],columns:[.24,.42,.78],block:[.95,.55,.45],pixels:[1,.8,.5]};
// ---- ready scenery every film may use
export function sea(R,col='#1f8f9c'){const g=new Geo(4),s=420;[[-1,1],[1,1],[1,-1],[-1,-1]].forEach(([x,z])=>g.v(x*s,0,z*s,0,1,0,x*s,z*s,hex(col),M.WATER,1,0,0,0));const w=new T.Object3D();w.d={mesh:g.done(R),water:1,noShadow:true};return w}
export const petals=(R,cols=['#ff8fb8','#ffc2d4','#fff0f4','#ff6f9f'])=>drift(R,170,{box:[18,12,18],size:[.05,.14],v:[-1.1,-.55,.5],cols,sway:.5,seed:2});
export const fireflies=R=>drift(R,110,{box:[18,10,18],size:[.03,.07],v:[.2,.25,.1],cols:['#ffe08a','#ffc85a'],m:M.LAMP,sway:.6,seed:5,emis:1.6});
export const rain=R=>drift(R,1500,{box:[26,22,18],size:[.025,.045],v:[-3,-24,1],cols:['#a8c4f0','#d4e4ff'],sway:0,seed:6,m:M.LAMP,emis:.34});
export const snow=R=>drift(R,700,{box:[24,18,18],size:[.05,.11],v:[-.6,-1.5,.3],cols:['#ffffff','#e6f0ff'],sway:.7,seed:8});
/* film(cv,W,H,q,def). def:
 dur      seconds                         cuts    [0,2.4,...] start of each shot
 handle   '@you' or ''                    cover   second of the cover picture (optional)
 changes  [{into:1,kind:'heart',at:[.5,.45],word:0}]  how the film changes INTO shot 1; left out = hard cut
 words    [{t:1.2,s:'चलो',style:'gold',x:0,y:.4,d:14,w:.6,out:2.0,shot:0}]  x,y -1..1 on screen, d = distance from the lens, w = share of the width
 world(R,root,add) -> A                   build everything once. add(object,x,y,z,turn,scale)
 shots    [(u,t,A,h)=>({look,cam:{pos,at,fov,roll},lights})]   u = seconds since the cut. everything made with h.hide(...) is off until h.show(it) */
export async function film(cv,WW,HH,q,def){const R=new Renderer(cv,WW,HH,q&&q.get('opt')?JSON.parse(q.get('opt')):{}),CH=new Changes(R),root=new T.Object3D(),dur=def.dur,cuts=[...def.cuts,1e9];
 const add=(o,x=0,y=0,z=0,ry=0,s)=>{o.position.set(x,y,z);o.rotation.y=ry;if(s)o.scale.setScalar(s);root.add(o);return o};
 const shotAt=t=>{let i=0;while(i<def.cuts.length-1&&t>=cuts[i+1]-1e-6)i++;return i};const off=new Set();
 const h={hide:(...a)=>{a.flat().forEach(o=>off.add(o));return a[0]},show:(...a)=>a.flat().forEach(o=>{o.visible=true}),
  put:(p,x,z,ry=0,y=0)=>{const o=p.root||p;o.position.set(x,y,z);o.rotation.y=ry;o.visible=true},
  // something held in a hand hangs straight down: h.hold(boy.aL.hand, lantern) once per frame, after pose()
  hold:(hand,o)=>{if(o.parent!==hand)hand.add(o);o.visible=true;root.updateMatrixWorld(true);const w=new T.Quaternion();hand.getWorldQuaternion(w);const e=new T.Euler().setFromQuaternion(w,'YXZ');o.quaternion.copy(w.invert().multiply(new T.Quaternion().setFromEuler(new T.Euler(0,e.y,0))));o.updateMatrixWorld(true)},R,root,add};
 const A=await def.world(R,root,add,h)||{};
 const S={root,env:look('day'),cam:{},reflY:null,shotAt};const TR=(def.changes||[]).map(c=>{const[kind,len]=CHANGES[c.kind],cut=def.cuts[c.into],l=c.len||len;return{kind,name:c.kind,t0:cut-l*.55,t1:cut+l*.45,a:c.into-1,b:c.into,c:c.at,col:c.col||COL[c.kind],word:c.word}});
 const words=(def.words||[]).map(w=>{const o=wordCubes(R,w.s,Object.assign({height:1,rows:38,spread:5},WORDS[w.style||'gold'],w.more||{}));root.add(o);return Object.assign({x:0,y:.42,d:14,w:.6},w,{o,shot:w.shot==null?shotAt(w.t+.02):w.shot})});
 for(const tr of TR)if(tr.kind===1){if(tr.word==null)tr.word=words.map((w,i)=>w.shot===tr.a?i:-1).filter(i=>i>=0).pop();tr.mask=wordMask(R,words[tr.word].s,{rows:38})}
 const _c=new T.PerspectiveCamera();const aim=cam=>{_c.fov=cam.fov||50;_c.aspect=WW/HH;_c.position.set(...cam.pos);_c.up.set(0,1,0);_c.lookAt(...cam.at);if(cam.roll)_c.rotateZ(cam.roll);_c.updateProjectionMatrix();_c.updateMatrixWorld(true)};
 const place=(o,cam,w)=>{aim(cam);const hv=Math.tan(_c.fov*Math.PI/360)*w.d,hh=hv*WW/HH;o.position.set(w.x*hh,w.y*hv,-w.d).applyQuaternion(_c.quaternion).add(_c.position);o.quaternion.copy(_c.quaternion);o.scale.setScalar(w.w*2*hh/o.w)};
 if(def.handle){const o=new OffscreenCanvas(WW,HH),x=o.getContext('2d'),k=WW/1440;x.font=`800 ${36*k}px Baloo2`;x.textAlign='right';x.shadowColor='rgba(0,0,0,.55)';x.shadowBlur=8*k;x.fillStyle='rgba(255,255,255,.86)';x.fillText(def.handle,1256*k,318*k);R.over=R.tex(o,false)}
 const play=(s,t)=>{for(const o of off)(o.root||o).visible=false;S.reflY=null;S.shR=null;const u=t-def.cuts[s],r=def.shots[s](u,t,A,h);return r};
 let wall=null;if(def.wall){const n=new T.Object3D();root.add(n);S.camNode=n;wall=cubeWall(R,def.wall,{seed:9,fov:50,outD:.75});n.add(wall)}
 S.update=t=>{const s=S.shot,mine=words.filter(w=>w.shot===s);for(const w of words)w.o.visible=false;
  // a word stands still in its world, at the place where the camera of the shot sees it half a second after it is sung
  for(const w of mine)if(!w.follow&&!w.p){place(w.o,Object.assign({fov:50},play(s,w.t+.45).cam),w);w.p=w.o.position.clone();w.q=w.o.quaternion.clone();w.k=w.o.scale.x}
  const r=play(s,t),cam=Object.assign({fov:50},r.cam),E=r.look;S.reflY=r.mirror==null?null:r.mirror;
  if(wall){wall.visible=false;const k=Math.tan(cam.fov*Math.PI/360)/Math.tan(25*Math.PI/180);wall.scale.set(k,k,1);wall.d.flash=[.5,.46,.46];if(t<1.2)wall.at(t,-9,.10);else if(t>dur-1)wall.at(t,dur-.14,1e3)}
  for(const w of mine){const o=w.o;if(w.follow)place(o,cam,w);else{o.position.copy(w.p);o.quaternion.copy(w.q);o.scale.setScalar(w.k)}
   o.at(t,w.t-.10,w.out==null?null:w.out);const n=t-w.t-.08,k=clamp(n/.5);o.scale.multiplyScalar(1+.10*Math.sin(k*Math.PI)*(n>0?1:0));o.d.flash=[1,.93,.8].map(v=>v*((r.wordLight==null?.42:r.wordLight)+(n>0?2*Math.exp(-n*7):0)));o.d.noGrey=1;if(S.inTr===1&&s===S.trA&&S.trW===words.indexOf(w))o.visible=false}
  const f=r.flash||0;const e=Object.assign({},E,{fog:[E.fogA*.8,1.35,1,0],grey:r.grey||null,lights:r.lights||[],shR:r.shadow||16,shFar:170,shAt:(r.shadowAt||cam.at).slice(),post:{exp:E.exp,sat:E.sat,rays:E.glowI>.5?.5:0,bloom:.075,th:1.35,ao:.75,vig:.36,lift:[.012,.006,.02]}});
  if(f){e.ambI*=1+f*5;for(const[k,v]of[['skyM',.35],['skyH',.4],['skyT',.2]])e[k]=e[k].map(z=>z+f*v)}S.env=e;S.cam=cam};
 const render=t=>{const tr=TR.find(x=>t>=x.t0&&t<x.t1);S.inTr=tr?tr.kind:0;if(!tr)return R.render(S,t,{shot:shotAt(t)});S.trA=tr.a;S.trW=tr.word;
  if(tr.kind===1&&!tr.c){S.inTr=0;S.shot=tr.a;S.update(tr.t0);S.inTr=1;const w=words[tr.word];aim(S.cam);const p=w.o.position.clone().project(_c);tr.c=[p.x*.5+.5,p.y*.5+.5];tr.mw=w.w;tr.zoom=60}CH.draw(S,t,tr)};
 // share of the frame height each person takes (keep it between .10 and .35)
 const size=t=>{S.inTr=0;S.shot=shotAt(t);S.update(t);root.updateMatrixWorld(true);aim(S.cam);const o={};for(const n in A){const p=A[n];if(!(p instanceof Person)||!p.root.visible)continue;const a=new T.Vector3().setFromMatrixPosition(p.root.matrixWorld),b=a.clone();b.y+=2.25;a.project(_c);b.project(_c);if(Math.abs(a.x)<1.2&&a.z<1)o[n]=+((b.y-a.y)/2).toFixed(3)}return o};
 return{render,dur,size,cover:def.cover,cues:{dur,cuts:def.cuts,changes:TR.map(c=>({t:def.cuts[c.b],kind:c.name})),words:words.map(w=>({t:w.t,s:w.s,out:w.out==null?null:w.out})),hits:def.hits||[]}}}
