// kit.js : our own chibi block people, trees, islands, lantern. All drawn in code.
// Person looks: new Person(R,{girl:true,hair:'#222833',skin:'#d9935f',eyes:'#8a5a2a',top:'#1f8f8c',shirt:'#f4efe2',pants:'#2f4a7c',shoes:'#7a3f22',scarf:'#ff8a2b' or false,skirt:'#e8455f',gold:'#ffc93c'})
import {T,M,Vox,Boxes,Geo,rng,hash2,fbm,hex,clamp,lerp,ss} from './mc.js';
const O=(p,x=0,y=0,z=0)=>{const o=new T.Object3D();o.position.set(x,y,z);if(p)p.add(o);return o};
// ---- face: 44 x 34 pixels, anime eyes
export class Face{constructor(R,o){this.R=R;this.o=o;this.c=new OffscreenCanvas(44,34);this.x=this.c.getContext('2d');this.k='';this.t=null}
 set(e){const k=JSON.stringify(e);if(k===this.k)return;this.k=k;const x=this.x,o=this.o,p=(c,a,b,w=1,h=1)=>{x.fillStyle=c;x.fillRect(a,b,w,h)};p(o.skin,0,0,44,34);
  // soft shade
  p(o.skin2,0,30,44,4);p(o.skin2,0,0,44,3);const lk=Math.round((e.look||0)*2),ly=Math.round((e.up||0)*2),bl=e.blink||0;
  for(const s of[0,1]){const X=s?27:6;// eye 11 x 13
   if(bl>.75||e.happy){const y=18;for(let i=0;i<11;i++){const d=e.happy?Math.round(Math.pow((i-5)/5,2)*3):-Math.round(Math.pow((i-5)/5,2)*2);p(o.line,X+i,y+d,1,2)}if(o.girl){p(o.line,s?X+11:X-1,y+(e.happy?3:-2),1,2)}}
   else{const cut=Math.round(bl*8);p('#fffdf6',X+1,11+cut,9,12-cut);p('#d9d3dd',X+1,11+cut,9,2);const ix=X+2+lk;p(o.iris2,ix,11+cut+ly,7,11-cut);p(o.iris,ix,16+ly,7,6);p('#1a0f12',ix+2,13+cut+ly,3,Math.max(1,7-cut));p('#ffffff',ix+(1),12+cut+ly,2,3);p('#ffffff',ix+5,18+ly,1,2);if(e.glow){p('#ffd070',ix+4,13+ly,2,3)}
    p(o.line,X,9+cut,11,2);p(o.line,s?X+10:X,10+cut,1,4);if(o.girl){p(o.line,s?X+11:X-1,8+cut,1,2);p(o.line,s?X+12:X-2,7+cut,1,2)}p(o.skin,X,23,11,1);p('#a5674f',X+2,23,7,1)}
   for(let i=0;i<8;i++){const u=s?7-i:i;const y=e.mad?Math.round(2+u*.45):Math.round(4-Math.sin((u+.6)/8*Math.PI)*1.6+(e.sad?(7-u)*.25-.5:0));p(o.brow,X+1+i+(s?1:0),y,1,o.girl?1:2)}
   p(o.blush,s?35:3,24,6,2);p(o.blush,s?36:4,26,4,1)}
  p(o.skin3,21,22,2,1);
  const m=e.m||'smile';if(m==='smile'){p(o.lip,18,28,8,1);p(o.lip,17,27,1,1);p(o.lip,26,27,1,1)}else if(m==='big'){p(o.lip,16,26,12,1);p('#7a1f28',17,27,10,3);p('#fff',18,27,8,1);p('#e0656a',19,29,6,1)}else if(m==='o'){p(o.lip,20,26,4,5);p('#6a1b24',21,27,2,3)}else if(m==='flat'){p(o.lip,18,28,8,1)}else if(m==='grit'){p(o.lip,17,26,10,4);p('#fff',18,27,8,2);p('#c9b9b0',20,27,1,2);p('#c9b9b0',23,27,1,2)}
  if(o.girl){p('#d8152f',21,3,2,2)}
  this.t=this.R.tex(this.c,true,this.t)}}
const quad=(R,w,h)=>{const g=new Geo(8);[[-.5,-.5,0,1],[.5,-.5,1,1],[.5,.5,1,0],[-.5,.5,0,0]].forEach(([x,y,u,v])=>g.v(x*w,y*h,0,0,0,1,u,v,[1,1,1],M.FACE,1,0,.5,0));return g.done(R)};
const part=(R,par,x,y,z,nx,ny,nz,types,fn,s,off,pix=4)=>{const v=new Vox(nx,ny,nz,types);fn(v);const o=v.obj(R,{scale:s,at:off,pix});o.position.set(x,y,z);par.add(o);return o};
const rb=(v,x,y,z,w,h,d,k,r=2)=>{for(let j=0;j<h;j++)for(let q=0;q<d;q++)for(let i=0;i<w;i++){const a=Math.max(0,r-Math.min(i,w-1-i)),b=Math.max(0,r-Math.min(j,h-1-j)),c=Math.max(0,r-Math.min(q,d-1-q));if(a*a+b*b+c*c>r*r+.6)continue;v.set(x+i,y+j,z+q,typeof k==='function'?k(i,j,q):k)}};
const sh=(h,k)=>'#'+hex(h).map(v=>Math.round(clamp(v*k)*255).toString(16).padStart(2,'0')).join('');
export class Person{constructor(R,o){o=o===true?{girl:true}:o||{};const girl=!!o.girl,s=.05,S=s;this.girl=girl;const r=this.root=O(null);this.R=R;
  const C=girl?{skin:'#f2b48a',skin2:'#e39f77',skin3:'#d18862',line:'#2b1218',brow:'#3a1a1c',iris:'#a8602c',iris2:'#5a2a1a',lip:'#c2334a',blush:'#ef8a7c',girl:1}:{skin:'#d9935f',skin2:'#c88352',skin3:'#b06f43',line:'#22120f',brow:'#2e1710',iris:'#8a5a2a',iris2:'#4a2814',lip:'#94433a',blush:'#e07c5c'};
  if(o.skin){C.skin=o.skin;C.skin2=sh(o.skin,.93);C.skin3=sh(o.skin,.82)}if(o.eyes){C.iris=o.eyes;C.iris2=sh(o.eyes,.55)}if(o.brow||o.hair)C.brow=o.brow||sh(o.hair,.8);const gold=o.gold||'#ffc93c';
  const b=this.hips=O(r,0,girl?.62:.58,0),t=this.torso=O(b),n=this.neck=O(t,0,.60,0);n.scale.setScalar(.80);
  // head 24w 22h 22d
  const hair=o.hair||(girl?'#33191f':'#4a2413'),hair2=o.hair2||(o.hair?sh(o.hair,1.45):girl?'#532a31':'#6b3719');
  this.head=part(R,n,0,0,0,30,34,32,{s:{c:C.skin,v:.012},h:{c:hair,v:.10},h2:{c:hair2,v:.08},g:{c:'#ffc93c',v:.06,m:M.METAL},w:{c:'#fff6ea',v:.05},p:{c:'#ff7f9f',v:.07},gr:{c:'#3f8a3a',v:.1}},v=>{
   rb(v,3,2,5,24,21,21,'s',3);
   const H=(i,j,q)=>hash2(i>>1,q>>1,j>>2)>.72?'h2':'h';
   rb(v,2,12,3,26,14,24,(i,j,q)=>(q>=21&&j<4)?0:H(i,j,q),4);// cap
   for(let j=2;j<14;j++)for(let i=2;i<28;i++)for(let q=3;q<13;q++)if((i<3||i>26||q<5)&&hash2(i,q,1)*5+(girl?0:4)<j)v.set(i,j,q,H(i,j,q));
   for(let j=9;j<14;j++)for(const i of[2,27])for(let q=12;q<24;q++)if(j>=(q<18?9:(girl?9:11))+(hash2(i,q>>1,7)*2|0))v.set(i,j,q,H(i,j,q));
   if(!girl)for(const i of[2,27]){v.box(i,7,15,1,4,3,'s')}else for(const i of[2,27])for(let j=1;j<10;j++)v.box(i,j,20,1,1,3,H(i,j,20));
   v.box(4,4,25,22,17,7,0);// clear front of the face
   // fringe
   for(let i=3;i<27;i++){const u=i-3;let L=girl?Math.round(2+Math.abs(u-11.5)*.42):[5,6,7,6,4,3,4,6,7,8,7,5,4,3,4,5,6,5,4,3,3,4,5,6][u];for(let j=0;j<L;j++){v.set(i,21-j,26,H(i,j,3));v.set(i,21-j,25,H(i,j,4))}v.set(i,22,26,H(i,1,3));v.set(i,23,25,H(i,1,3))}
   if(!girl){for(const[a,c,d]of[[9,26,16],[14,27,14],[18,26,19],[6,25,12],[21,25,10],[12,26,22],[16,26,23]])rb(v,a,c-2,d-4,5,4,6,H,1)}
   else{for(let q=8;q<26;q++)v.set(14,25,q,'s'),v.set(15,25,q,'s');for(let j=0;j<3;j++)v.set(14,22-j,27,'g'),v.set(15,22-j,27,'g');v.set(14,19,27,'w');v.set(15,19,27,'w');// tikka
    for(const X of[2,27]){v.box(X,5,14,1,3,2,'g');v.box(X,2,13,1,3,4,'g');v.set(X,1,14,'w')}// jhumka
    // flowers behind the ear
    for(const[y,z,k]of[[18,8,'w'],[21,11,'p'],[15,6,'p'],[22,7,'w']]){for(const[a,c]of[[0,0],[1,0],[-1,0],[0,1],[0,-1]]){v.set(28,y+a,z+c,k);v.set(29,y+a,z+c,(a||c)?k:'g')}}}
   },S,[-15*S,-2*S,-15.5*S]);
  this.face=new Face(R,C);const fq=O(this.head,0,.455,10.62*S);fq.d={mesh:quad(R,22*S,17*S),pix:1};this.fq=fq;
  const top=o.top||(girl?'#e8455f':'#1f8f8c'),top2=o.shirt||(girl?gold:'#f4efe2'),sl=o.sleeve||top,sc=o.scarf===false?null:(o.scarf||'#ff8a2b'),sk=o.skirt||(girl?o.top||'#e8455f':'');
  this.body=part(R,t,0,0,0,18,14,12,{a:{c:top,v:.05,m:M.CLOTH},b:{c:top2,v:.05},g:{c:'#ffc93c',v:.05,m:M.METAL},s:{c:C.skin,v:.02},o:{c:sc||top,v:.07,m:M.CLOTH},o2:{c:sh(sc||top,.86),v:.07,m:M.CLOTH}},v=>{rb(v,2,0,2,14,13,8,'a',2);
   if(girl){v.box(3,0,9,12,1,1,'g');for(let i=0;i<12;i++)v.set(3+i,11-Math.round(Math.abs(i-5.5)*.3),10,'g');for(let i=0;i<5;i++)v.set(6+i+(i>2?1:0),9-(i==2?1:0),10,'b');v.box(2,0,2,14,2,8,'s')}
   else{v.box(8,1,9,2,11,2,'b');for(let j=2;j<12;j+=3)v.set(8,j,11,'g');rb(v,1,11,1,16,3,10,(i,j,q)=>hash2(i>>1,j,q>>1)>.6?'o2':'o',1);if(sc){v.box(11,5,10,3,7,2,'o');v.box(11,4,10,3,1,2,'o2')}}},S,[-9*S,0,-6*S]);
  const arm=(sd)=>{const a=O(t,sd*.40,.56,0);part(R,a,0,0,0,7,13,7,{a:{c:sl,v:.05,m:M.CLOTH},s:{c:C.skin,v:.02},g:{c:'#ffc93c',v:.05,m:M.METAL},w:{c:girl?'#ff5d7a':'#f4efe2',v:.04}},v=>{rb(v,1,0,1,5,13,5,(i,j)=>j<3?'s':(girl?(j<6?((j%2)?'g':'w'):(j<8?'s':'a')):(j===3?'w':'a')),1)},S,[-3.5*S,-12*S,-3.5*S]);a.hand=O(a,0,-.56,0);return a};
  this.aL=arm(1);this.aR=arm(-1);
  if(girl){this.skirt=part(R,b,0,0,0,30,14,30,{a:{c:sk,v:.06,m:M.CLOTH},b:{c:sh(sk,.84),v:.06,m:M.CLOTH},g:{c:'#ffc93c',v:.06},w:{c:'#fff1d6',v:.05}},v=>{for(let j=0;j<14;j++){const rr=5.5+(13-j)*.62;for(let z=0;z<30;z++)for(let x=0;x<30;x++){const dx=x-14.5,dz=z-14.5,d=Math.hypot(dx,dz*1.05),a=Math.atan2(dz,dx);const w=rr+Math.sin(a*12)*.5*(1-j/14);if(d<w&&d>w-2.6||(j===13&&d<w))v.set(x,j,z,j<1?'g':j===2?'g':(j===4&&Math.floor(a*6)%2===0)?'w':(j===13?'g':(Math.floor(a*12/Math.PI)&1?'a':'b')))}}},S,[-15*S,-12.4*S,-15*S]);
   this.lL=O(b,.12,0,0);this.lR=O(b,-.12,0,0);for(const l of[this.lL,this.lR])part(R,l,0,0,0,4,12,5,{s:{c:C.skin,v:.02},g:{c:'#ffc93c',v:.05}},v=>{v.box(0,0,0,4,12,4,'s');v.box(0,0,0,4,1,5,'g')},S,[-2*S,-12.4*S,-2*S]);
   // braid + dupatta chains
   this.br=[];let p=O(this.head,0,.25,-.62);for(let i=0;i<7;i++){const seg=O(p,0,i?-.15:0,0);const bx=new Boxes();const w=.17-(i*.008);bx.add(0,-.15,0,w,.155,w,i%2?hair:hair2,0,{edge:1});if(i%2)bx.add(0,-.05,0,w+.03,.03,w+.03,'#fff6ea');if(i===6)bx.add(0,-.22,0,.12,.10,.12,'#ffc93c',M.METAL);seg.add(bx.obj(R,{pix:20}));this.br.push(seg);p=seg}
   this.du=[];for(const sd of[1,-1]){let q=O(t,sd*.22,.58,-.24);const ch=[];for(let i=0;i<9;i++){const sg=O(q,0,0,i?-.16:0);const bx=new Boxes();bx.add(0,-.02,-.08,.26,.035,.165,i===8?gold:(i%3===2?'#ffe3a0':(o.scarf||'#ffb02e')),M.CLOTH);bx.add(.125,-.021,-.08,.03,.04,.165,sk);bx.add(-.125,-.021,-.08,.03,.04,.165,sk);sg.add(bx.obj(R,{pix:20}));ch.push(sg);q=sg}this.du.push(ch)}}
  else{this.lL=O(b,.15,.02,0);this.lR=O(b,-.15,.02,0);for(const l of[this.lL,this.lR])part(R,l,0,0,0,6,13,9,{a:{c:o.pants||'#2f4a7c',v:.07,m:M.CLOTH},s:{c:o.shoes||'#7a3f22',v:.05},w:{c:'#f4efe2',v:.03}},v=>{v.box(0,2,0,6,11,6,'a');v.box(0,1,0,6,2,8,'s');v.box(0,0,0,6,1,8,'w')},S,[-3*S,-12*S,-3*S])}
 // loose scarf end for the boy
  if(!girl&&sc){this.sc=[];let q=O(t,-.16,.6,-.26);for(let i=0;i<6;i++){const sg=O(q,0,0,i?-.14:0);const bx=new Boxes();bx.add(0,-.02,-.07,.16,.05,.145,i%2?sc:sh(sc,.86),M.CLOTH);sg.add(bx.obj(R,{pix:20}));this.sc.push(sg);q=sg}}}
 // k: {walk (phase), amp, aL:[x,z], aR:[x,z], yaw, pitch, tilt, lean, wind, bob, face}
 pose(t,k={}){const w=k.walk||0,a=k.amp||0,s=Math.sin(w);this.lL.rotation.x=s*a+(k.leg||0);this.lR.rotation.x=-s*a+(k.leg2==null?(k.leg||0):k.leg2);const bob=Math.abs(Math.cos(w))*a*.10+Math.sin(t*2.1+(this.girl?1:0))*.008;this.hips.position.y=(this.girl?.62:.58)+bob+(k.hip||0);
  this.aL.rotation.set(-s*a*.9+(k.aL?k.aL[0]:0),k.aL&&k.aL[2]||0,(k.aL?k.aL[1]:.12)+Math.sin(t*1.7)*.02);this.aR.rotation.set(s*a*.9+(k.aR?k.aR[0]:0),k.aR&&k.aR[2]||0,(k.aR?k.aR[1]:-.12)-Math.sin(t*1.7)*.02);
  this.torso.rotation.set(k.lean||0,(k.twist||0)+s*a*.12,0);this.neck.rotation.set((k.pitch||0)+Math.sin(t*1.9)*.015,(k.yaw||0),(k.tilt||0)+Math.sin(t*1.3)*.02);
  if(this.skirt){this.skirt.rotation.set((k.lean||0)*-.3+s*a*.05,0,Math.cos(w)*a*.05);const sc=1+a*.05*Math.abs(s);this.skirt.scale.set(sc,1,sc)}
  const W=k.wind==null?.35:k.wind;if(this.br)this.br.forEach((o,i)=>o.rotation.set(W*(i?.13:.35)+Math.sin(t*3-i*.7)*.05*(1+W),0,Math.sin(t*2.3-i*.6)*.05*(1+W)));
  if(this.du)this.du.forEach((c,j)=>c.forEach((o,i)=>{const dr=i===0?1.35*(1-clamp(W)):.0;o.rotation.set(-dr*1+Math.sin(t*6-i*.75+j)*(.10+.16*W)*(i?1:.4),(j?-1:1)*(i===0?.25:.02),0)}));
  if(this.sc)this.sc.forEach((o,i)=>{const dr=i===0?1.3*(1-clamp(W)):0;o.rotation.set(-dr+Math.sin(t*7-i*.8)*(.1+.2*W)*(i?1:.4),i===0?-.2:.03,0)});
  this.face.set(k.face||{});this.fq.d.tex=this.face.t}
}
export function lantern(R){const b=new Boxes(),g='#5b3a1c';b.add(0,0,0,.30,.05,.30,g,M.WOOD);b.add(0,.05,0,.20,.26,.20,'#ffc25a',M.LAMP,{uv:1});for(const x of[-1,1])for(const z of[-1,1])b.add(x*.13,.05,z*.13,.035,.27,.035,g);b.add(0,.32,0,.32,.05,.32,g,M.WOOD);b.add(0,.37,0,.18,.05,.18,g,M.WOOD);b.add(0,.42,0,.03,.10,.03,g);const o=b.obj(R,{pix:20});const h=O(null);h.add(o);o.position.y=-.52;h.lamp=o;return h}
export function tree(R,o={}){const s=o.s||.25,n=o.n||44,v=new Vox(n,Math.round(n*1.05),n,{w:{c:o.bark||'#5a3524',v:.16,m:M.WOOD},l:{c:o.c1||'#ff8fb3',v:.12,m:M.LEAF},l2:{c:o.c2||'#ffc2d4',v:.10,m:M.LEAF},l3:{c:o.c3||'#e85f8e',v:.12,m:M.LEAF}});const r=rng(o.seed||3),c=n/2;const br=(x,y,z,dx,dy,dz,L,w)=>{for(let i=0;i<L;i++){const q=Math.max(1,Math.round(w*(1-i/L*.5)));v.box(Math.round(x-q/2),Math.round(y),Math.round(z-q/2),q,1+(dy<.6?1:0),q,'w');x+=dx+(r()-.5)*.35;y+=dy;z+=dz+(r()-.5)*.35}return[x,y,z]};
 const bl=[];const tp=br(c,0,c,.05,1,.02,n*.42,n*.11);for(let i=0;i<6;i++){const a=i*1.05+r(),h=n*(.22+.2*r());const e=br(c,h,c,Math.cos(a)*.7,.62,Math.sin(a)*.7,n*.24,n*.06);bl.push([...e,n*(.15+.06*r())])}bl.push([...tp,n*.22]);for(let i=0;i<5;i++){const a=r()*6.28;bl.push([c+Math.cos(a)*n*.2,n*(.55+.2*r()),c+Math.sin(a)*n*.2,n*(.13+.06*r())])}
 for(let y=0;y<v.ny;y++)for(let z=0;z<n;z++)for(let x=0;x<n;x++)for(const[a,b,d,R0]of bl){const q=Math.hypot(x-a,(y-b)*1.35,z-d)+(hash2(x>>1,z>>1,y>>1)-.5)*4;if(q<R0&&!v.get(x,y,z)){if(hash2(x,z,y)>.12)v.set(x,y,z,y<b-R0*.25?'l3':(hash2(x>>1,y>>1,z>>1)>.62?'l2':'l'));break}}
 const ob=v.obj(R,{scale:s,at:[-n/2*s,0,-n/2*s],pix:6});return ob}
export function island(R,o){const s=.5,n=o.n||44,H=34,v=new Vox(n,H,n,{g:{top:o.g1||'#74b72e',side:'#6a8f2e',bot:'#7a4a28',v:.09,m:M.DIRT,mt:M.GRASS},g2:{top:o.g2||'#8cc83c',side:'#6a8f2e',bot:'#7a4a28',v:.09,m:M.DIRT,mt:M.GRASS},d:{c:'#8a5632',v:.14,m:M.DIRT},st:{c:'#8d8a94',v:.12,m:M.STONE},s2:{c:'#6f6c7c',v:.12,m:M.STONE},p:{c:'#d9b27c',v:.10,m:M.SAND},vi:{c:'#3f7f2e',v:.2,m:M.LEAF}});const c=n/2,r=rng(o.seed||1);const top=[];
 for(let z=0;z<n;z++)for(let x=0;x<n;x++){const dx=x-c+.5,dz=z-c+.5,a=Math.atan2(dz,dx),d=Math.hypot(dx,dz)/(c-2.5)+(fbm(Math.cos(a)*2+5,Math.sin(a)*2+5,o.seed)-.5)*.35;if(d>1)continue;const dep=Math.round((1-d*d)*22*(.7+.5*fbm(x*.18,z*.18,o.seed+2))+2);for(let k=0;k<dep;k++){const y=H-3-k;v.set(x,y,z,k===0?(fbm(x*.13,z*.13,4)>.52?'g2':'g'):k<3+hash2(x,z)*2?'d':(fbm(x*.3,(y+z)*.3,6)>.5?'st':'s2'))}if(o.path&&Math.abs(dz)<3&&(o.path>0?dx>-6:dx<6))v.set(x,H-3,z,'p');if(o.vines!==false&&d>.86&&hash2(x,z,9)>.80)for(let k=1;k<4+hash2(x,z,3)*9;k++){const y=H-3-k-1;if(!v.get(x,y,z)||d>.93)v.set(x+(dx>0?1:-1)*(Math.abs(dx)>Math.abs(dz)?1:0),y,z+(dz>0?1:-1)*(Math.abs(dz)>=Math.abs(dx)?1:0),'vi')}}
 const g=O(null);g.add(v.obj(R,{scale:s,at:[-n/2*s,-(H-2)*s,-n/2*s],pix:8}));
 // grass tufts and flowers
 const b=new Boxes();const F=o.flowers||['#ffffff','#ffd84a','#ff6f91','#b388ff'];for(let i=0;i<(o.nf||420);i++){const a=r()*6.28,q=Math.sqrt(r())*(n/2-5)*s,x=Math.cos(a)*q,z=Math.sin(a)*q;if(o.path&&Math.abs(z)<1.7&&x*o.path>-3)continue;const gx=v.get(Math.floor(x/s+n/2),H-3,Math.floor(z/s+n/2));if(!gx)continue;if(i%3){const h=.18+r()*.28;b.add(x,0,z,.07,h,.07,r()>.5?'#5fa32a':'#9ad644',0,{aoB:.6})}else{const h=.22+r()*.25,cc=F[(r()*F.length)|0];b.add(x,0,z,.05,h,.05,'#4f8f28');b.add(x,h,z,.19,.08,.07,cc);b.add(x,h,z,.07,.08,.19,cc);b.add(x,h+.02,z,.08,.09,.08,'#ffcf3a')}}
 g.add(b.obj(R,{pix:8}));return g}
export function house(R){const v=new Vox(26,30,24,{w:{c:'#fff0d2',v:.06,m:M.BRICK},w2:{c:'#c96f45',v:.1,m:M.BRICK},t:{c:'#7a4526',v:.12,m:M.WOOD},r:{c:'#d8503a',v:.12,m:M.ROOF},r2:{c:'#b93b30',v:.12,m:M.ROOF},l:{c:'#ffcf7a',l:13,m:M.LAMP,v:.04},d:{c:'#2f8f86',v:.08,m:M.WOOD},p:{c:'#ff7f9f',v:.1,m:M.LEAF},g:{c:'#4f9a35',v:.15,m:M.LEAF}});
 v.box(3,0,3,20,14,18,'w');v.box(3,0,3,20,3,18,'w2');for(const x of[3,12,22])for(const z of[3,20])v.box(x,0,z,1,14,1,'t');v.box(3,13,3,20,1,18,'t');
 // front is -x (looks to the bridge)
 v.box(3,0,10,1,9,4,'d');v.box(2,3,13,1,1,1,'l');for(const z of[5,15]){v.box(2,4,z-1,1,6,5,'t');v.box(2,5,z,1,4,3,'l');v.box(1,3,z-1,1,1,5,'t');for(let i=0;i<5;i++)v.set(1,4,z-1+i,i%2?'p':'g')}
 for(const x of[6,15]){for(const z of[2,21]){v.box(x-1,4,z,5,6,1,'t');v.box(x,5,z,3,4,1,'l')}}
 for(let i=0;i<12;i++){v.box(1,14+i,1+i,24,1,2,i%3?'r':'r2');v.box(1,14+i,21-i,24,1,2,i%3?'r':'r2');v.box(3,14+i,2+i,20,1,20-2*i,'w')}v.box(1,25,11,24,1,2,'t');v.box(2,17,11,1,3,2,'l');v.box(17,18,5,3,11,3,'w2');v.box(16,28,4,5,1,5,'t');
 return v.obj(R,{scale:.25,at:[-13*.25,0,-12*.25],pix:6})}
export function cloud(R,seed,w=22){const v=new Vox(w,7,Math.round(w*.55),{c:{c:'#ffffff',v:.02}});const r=rng(seed);const D=v.nz;for(let i=0;i<7;i++){const a=3+r()*(w-9)|0,b=2+r()*(D-6)|0,l=3+r()*6|0,q=2+r()*4|0;v.box(a,0,b,l,1+(r()*3|0),q,'c');v.box(a+1,1,b+1,l-1,2+(r()*3|0),Math.max(1,q-1),'c')}return v.obj(R,{scale:.8,at:[-w*.4,0,-D*.4],pix:1,d:{noShadow:true}})}
