// people.js : our own block people, sculpted from fine cubes (40 to the metre): jointed arms and legs, drawn faces, hair in locks, cloth that swings.
import {T,M,Boxes,Geo,rng,hash2,clamp,lerp,ss} from './mc.js';
import {VX} from './voxel.js';
// ---- face: 44 x 34 pixels, one pixel = one cube of the head
class Face{constructor(R,o){this.R=R;this.o=o;this.c=new OffscreenCanvas(44,34);this.x=this.c.getContext('2d');this.k='';this.t=null}
 set(e){const k=JSON.stringify(e);if(k===this.k)return;this.k=k;const x=this.x,o=this.o,p=(c,a,b,w=1,h=1)=>{x.fillStyle=c;x.fillRect(a,b,w,h)};p(o.skin,0,0,44,34);p(o.skin2,0,31,44,3);const lk=Math.round((e.look||0)*2),ly=Math.round((e.up||0)*2),bl=e.blink||0;
  for(const s of[0,1]){const X=s?27:5,m=i=>s?11-i:i;// eye 12 wide, m(0) is the outer corner
   if(bl>.75||e.happy){for(let i=0;i<12;i++){const d=Math.round(Math.pow((i-5.5)/5.5,2)*(e.happy?4:-2));p(o.line,X+i,17+d,1,2)}if(o.girl)p(o.line,X+m(-1),e.happy?20:15,1,2)}
   else{const cut=Math.round(bl*9),T0=[3,1,0,0,0,0,0,0,0,0,1,2];for(let i=0;i<12;i++){const t=9+T0[i]+cut;p('#fffdf6',X+m(i),t,1,23-t-(i<1||i>10?2:i<2||i>9?1:0));p('#dcd6e2',X+m(i),t,1,2)}
    const ix=X+2+lk,iy=11+cut+ly;p(o.iris2,ix+1,iy,6,11-cut);p(o.iris2,ix,iy+2,8,Math.max(1,7-cut));p(o.iris,ix+1,iy+5,6,Math.max(1,5-cut));p('#1a0f12',ix+2,iy+2,4,Math.max(1,6-cut));p('#ffffff',ix+1,iy+1,3,3);p('#ffffff',ix+5,iy+7,2,2);if(e.glow)p('#ffd070',ix+5,iy+2,2,3);
    for(let i=0;i<12;i++)p(o.line,X+m(i),7+T0[i]+cut,1,2);p(o.line,X+m(0),10+cut,1,4);if(o.girl){p(o.line,X+m(-1),8+cut,1,2);p(o.line,X+m(-2),7+cut,1,2)}p(shade(o.skin,.72),X+3,23,6,1)}
   for(let i=0;i<9;i++){const y=e.mad?Math.round(1.5+i*.38):e.sad?Math.round(4-i*.35):Math.round(4-Math.sin((i+.6)/9*Math.PI)*2);p(o.brow,X+m(i+1),y,1,o.girl?1:2)}p(o.blush,X+(s?6:1),25,5,2);p(o.blush,X+(s?7:0),26,5,1)}
  p(o.skin3,21,22,2,1);const m=e.m||'smile';if(m==='smile'){p(o.lip,18,28,8,1);p(o.lip,17,27,1,1);p(o.lip,26,27,1,1)}else if(m==='big'){p(o.lip,16,25,12,1);p('#7a1f28',17,26,10,4);p('#fff',18,26,8,1);p('#e0656a',19,29,6,1);p('#7a1f28',18,30,8,1)}else if(m==='o'){p(o.lip,20,26,4,5);p('#6a1b24',21,27,2,3)}else if(m==='flat')p(o.lip,18,28,8,1);else if(m==='grit'){p(o.lip,17,26,10,4);p('#fff',18,27,8,2);p('#c9b9b0',20,27,1,2);p('#c9b9b0',23,27,1,2)}
  if(o.girl)p('#d8152f',21,3,2,2);this.t=this.R.tex(this.c,true,this.t)}}
const O=(p,x=0,y=0,z=0)=>{const o=new T.Object3D();o.position.set(x,y,z);if(p)p.add(o);return o};
const quad=(R,w,h)=>{const g=new Geo(8);[[-.5,-.5,0,1],[.5,-.5,1,1],[.5,.5,1,0],[-.5,.5,0,0]].forEach(([x,y,u,v])=>g.v(x*w,y*h,0,0,0,1,u,v,[1,1,1],M.FACE,1,0,.5,0));return g.done(R)};
const S=.025;
const part=(R,par,x,y,z,n,types,fn,off)=>{const v=new VX(...n,types);fn(v);const o=v.obj(R,{scale:S,at:off.map(q=>q*S)});o.position.set(x,y,z);par.add(o);return o};
const shade=(h,k)=>'#'+[1,3,5].map(i=>Math.round(clamp(parseInt(h.slice(i,i+2),16)*k,0,255)).toString(16).padStart(2,'0')).join('');
// o: {girl, skin, hair, top, top2, trim, bottom, turban, beard, mous, glasses, bun, flowers, stole, plain}
export class Person{constructor(R,girl,o={}){this.girl=girl;this.R=R;const r=this.root=O(null);
  const D=girl?{skin:'#f0b088',hair:'#2c161b',top:'#d92c4a',top2:'#ffc53a',trim:'#ffc53a',bottom:'#d92c4a',bottom2:'#b51d3c',veil:'#ffa62b',flowers:1,braid:1}:{skin:'#dc9862',hair:'#3f2013',top:'#17877f',top2:'#f6eedb',trim:'#ffc53a',bottom:'#2b3f70',stole:'#ff8427'};
  o=this.o=Object.assign(D,o);const sk=o.skin,C=Object.assign(girl?{line:'#2b1218',brow:'#3a1a1c',iris:'#a8602c',iris2:'#5a2a1a',lip:'#c2334a',blush:'#ef8a7c',girl:1}:{line:'#22120f',brow:'#2e1710',iris:'#8a5a2a',iris2:'#4a2814',lip:'#94433a',blush:'#e07c5c'},{skin:sk,skin2:shade(sk,.92),skin3:shade(sk,.80)},o.grey?{brow:'#d8d2ca'}:{});
  const b=this.hips=O(r,0,.62,0),t=this.torso=O(b),n=this.neck=O(t,0,.60,0);n.scale.setScalar(.80);
  const H1=o.hair,H2=shade(H1,1.45),H3=shade(H1,.72);const rr=rng(o.seed||(girl?5:9));
  const types={s:{c:sk,v:.02},s2:{c:shade(sk,.88),v:.02},h:{c:H1,v:.10},h2:{c:H2,v:.10},h3:{c:H3,v:.10},g:{c:'#ffc93c',v:.06,m:M.METAL},w:{c:'#fff6ea',v:.04},p:{c:'#ff6f98',v:.06},gr:{c:'#3f8a3a',v:.1},r:{c:'#e0203c',v:.04},k:{c:'#20161a',v:.03}};if(o.turban){types.t={c:o.turban,v:.05};types.t2={c:shade(o.turban,.80),v:.05};types.t3={c:shade(o.turban,1.18),v:.05}}if(o.beard){types.b={c:o.beard,v:.10};types.b2={c:shade(o.beard,1.25),v:.1}}if(o.veilCap)types.v={c:o.veilCap,v:.04},types.v2={c:shade(o.veilCap,.86),v:.04};
  const hk=(x,y,z)=>{const q=hash2(x>>1,z>>1,y>>3);return q>.72?'h2':q<.2?'h3':'h'};
  this.head=part(R,n,0,0,0,[68,76,72],types,v=>{const X=34,Z=36;
   v.rbox(12,4,15,44,42,42,(x,y)=>y<7?'s2':'s',6);v.rbox(27,0,28,14,6,14,'s2',2);// face block and neck
   for(const e of[9,56])v.rbox(e,19,38,3,10,7,'s',1);v.box(32,20,57,4,3,1,'s2');// ears, nose
   if(o.turban){// wrapped cloth: bands run across, knot at the side
    for(let y=36;y<68;y++)for(let z=8;z<66;z++)for(let x=6;x<62;x++){const q=(y-40)/26,ra=1-Math.max(0,q)*Math.max(0,q)*.62,d=Math.hypot((x+.5-X)/(27*Math.sqrt(ra)+1),(z-Z)/(27*Math.sqrt(ra)));const lift=(z>54&&y<43)?1:0;if(d>1||lift||(y<44&&d<.80&&y<41))continue;const band=Math.floor((y*1.0+(x-X)*(z>Z?.42:-.42)*Math.sign(x-X+.1)*Math.sign(x-X+.1)*(x<X?-1:1)*.9)/4.2);v.put(x,y,z,d>.90&&((y*1.0+(x<X?-1:1)*(x-X)*.38)%4.2+4.2)%4.2<.9?'t2':(band&1?'t':'t3'))}
    if(o.kalgi){v.rbox(31,48,62,6,8,3,'g',1);v.tube([34,54,63],[37,72,58],2.2,'w',1)}}
   else if(o.veilCap){v.paint((x,y,z)=>null);for(let y=6;y<56;y++)for(let z=6;z<60;z++)for(let x=7;x<61;x++){const d=Math.hypot((x+.5-X)/26,(z-34)/26,Math.max(0,y-30)/25);const open=z>52&&Math.abs(x+.5-X)<21-Math.max(0,y-34)*.45&&y<46;if(d<=1&&d>.86&&!open&&(z<56||y>30))v.put(x,y,z,(z>=54)?'g':(hash2(x>>1,y>>1,z>>1)>.93?'g':'v'))}for(let x=14;x<54;x++)for(let y=42;y<46;y++)v.put(x,y,57,hk(x,y,3))}
   else{// skull cap of hair, then locks
    for(let y=girl?8:16;y<62;y++)for(let z=8;z<60;z++)for(let x=7;x<61;x++){const rd=9+Math.max(0,y-42)*.55,ax=Math.max(0,Math.abs(x+.5-X)-(24.8-rd)),az=Math.max(0,Math.abs(z+.5-34)-(24.5-rd)),ay=Math.max(0,y-46)*rd/15.5;const d=Math.hypot(ax,az,ay)/rd;if(d>1)continue;if(z>=56&&y<(girl?43:45))continue;const back=girl?(y>34?56:44+(y-8)*.32):(y>36?54:y>24?34:22-(24-y)*1.2);if(z>back)continue;if(!v.get(x,y,z)||d>.8)v.put(x,y,z,hk(x,y,z))}
    if(girl){for(let z=20;z<60;z++)for(let y=48;y<64;y++)for(const x of[33,34])if(v.get(x,y,z)&&!v.get(x,y+1,z)&&y>50)v.put(x,y,z,'s');// parting
     for(const s of[-1,1])for(let i=0;i<9;i++){const k=i/8;v.tube([X+s*1.5,52-i*.3,55+(1-k)*1.5],[X+s*(12+k*11),lerp(47,30,k),56-k*8],2.4,(x,y,z)=>hash2(i,x>>2)>.6?'h2':'h',2)}
     for(const s of[-1,1])v.tube([X+s*23,34,46],[X+s*23.5,16,42],2.2,hk,1.4)}
    else{const L=[[-19,50,-22,34],[-13,53,-19,39],[-6,55,-13,38],[1,56,-5,40],[7,56,3,37],[12,55,11,41],[17,52,19,36],[20,49,23,33]];for(const[a,ya,c,yb]of L)v.tube([X+a*.75,ya+3,52],[X+c,yb,57.5],3.6,hk,1.8);for(let i=0;i<26;i++){const a=rr()*6.28,q=8+rr()*15,x=X+Math.cos(a)*q,z=33+Math.sin(a)*q*.95,y=58-q*q*.030;v.tube([X+Math.cos(a)*q*.4,59,33+Math.sin(a)*q*.4],[x+Math.cos(a)*5,y-2+rr()*4,z+Math.sin(a)*5],3.4,hk,1.6)}for(const s of[-1,1])v.box(s<0?11:55,22,40,2,16,7,hk)}
    if(o.bun){v.ell(X,46,6,11,10,8,hk);for(let i=0;i<14;i++){const a=i/14*6.28;v.ell(X+Math.cos(a)*11,46+Math.sin(a)*10,6,2.4,2.4,2.4,i%2?'w':'p')}}
    if(o.flowers)for(const[y,z,k]of[[44,22,'w'],[50,28,'p'],[37,18,'p'],[51,20,'w'],[43,31,'w'],[37,26,'w']]){for(let q=0;q<5;q++){const a=q*1.257;v.ell(60,y+Math.sin(a)*2.6,z+Math.cos(a)*2.6,1.6,1.6,1.6,k)}v.ell(61,y,z,1.4,1.3,1.3,'g')}}
   if(girl&&!o.plain){v.box(33,42,57,2,10,2,'g');v.ell(33.5,41,58.5,2.6,2.6,1.2,'g');v.box(33,40,59,2,2,1,'r');for(const x of[9,58]){v.ell(x,18,41,1.6,2,2,'g');v.cyl(x+.5,41.5,9,16,3.4,1.4,'g');for(const z of[38,41,44])v.box(x,7,z,1,2,1,'w')}}
   if(o.beard){for(let y=1;y<20;y++)for(let x=11;x<57;x++)for(let z=36;z<61;z++){const ax=Math.abs(x+.5-X),w=22.5-Math.max(0,9-y)*1.5;if(ax>w)continue;const fr=57+Math.min(3,(y<11?3:1.5));if(z>fr-Math.max(0,6-y)*.7)continue;if(z<55&&ax<21.5)continue;const top=ax>17?20:ax>9?14:8;if(y<top&&!(ax<6&&y>=6&&y<9))v.put(x,y,z,hash2(x>>1,y>>2,z)>.6?'b2':'b')}}
   if(o.mous)for(const s of[-1,1])v.tube([X+s*1,14.5,58.5],[X+s*10,15.5,57.5],2,'b' in types?'b':'h3',1),v.tube([X+s*10,15.5,57.5],[X+s*12.5,19,57],1,'b' in types?'b':'h3',.7);
   if(o.glasses){for(const s of[-1,1]){const cx=X+s*10.6;for(let y=16;y<32;y++)for(let x=-8;x<=8;x++)if(Math.abs(x)>6.5||y<18||y>29)v.put(cx+x,y,59,'k')}v.box(32,24,59,4,1,1,'k')}
  },[-34,-4,-36]);
  this.face=new Face(R,C);const fq=O(this.head,0,.455,21.6*S);fq.d={mesh:quad(R,44*S,34*S),pix:1};this.fq=fq;
  const A=o.top,B=o.top2,G=o.trim;const cloth={a:{c:A,v:.045},a2:{c:shade(A,.84),v:.045},b:{c:B,v:.04},g:{c:G,v:.05,m:M.METAL},s:{c:sk,v:.02},s2:{c:shade(sk,.88),v:.02},o:{c:o.stole||'#ff8427',v:.05},o2:{c:shade(o.stole||'#ff8427',.80),v:.05},w:{c:'#fff4dc',v:.04}};
  this.body=part(R,t,0,0,0,[38,30,26],cloth,v=>{v.rbox(4,0,5,30,27,16,'a',4);v.rbox(14,24,8,10,6,10,'s2',2);
   if(girl){v.paint((x,y,z)=>y<6?'s':(y<8?'g':null));v.paint((x,y,z)=>y>19&&z>15&&Math.hypot(x-18.5,(y-27)*1.3)<9?'s':null);for(let i=0;i<20;i++){const x=9+i,y=Math.round(20-Math.sqrt(Math.max(0,81-(x-18.5)**2))*.55);v.put(x,y,21,'g');if(i%3===1)v.put(x,y-1,21,'w')}for(let y=9;y<19;y+=4)for(let x=8;x<31;x+=5)v.put(x+(y%8?2:0),y,20,'g')}
   else{v.box(16,2,20,6,22,2,'b');for(let y=5;y<23;y+=4)v.box(18,y,22,2,2,1,'g');v.box(12,24,6,14,3,15,'b');for(const x of[13,24])for(let y=3;y<24;y++)v.put(x+(x>18?1:0),y,21,y%3?'a2':'g');v.box(25,12,20,6,1,1,'g');v.box(25,8,20,6,4,1,'a2');
    if(o.stole!==0&&!o.plain){for(let z=3;z<23;z++)for(let x=2;x<36;x++){const e=Math.abs(x-18.5);if(e>9&&e<16.5)v.put(x,27-(e>13?1:0),z,x%4?'o':'o2')}for(let y=4;y<27;y++)for(let x=27;x<34;x++)v.put(x,y,22,y<6?'o2':(x===27||x===33?'g':'o'));for(let y=10;y<27;y++)for(let x=4;x<11;x++)v.put(x,y,22,y<12?'o2':(x===4||x===10?'g':'o'))}}},[-19,-1,-13]);
  // arms with an elbow
  const arm=sd=>{const a=O(t,sd*.41,.55,0);part(R,a,0,0,0,[14,16,14],cloth,v=>{v.rbox(1,1,1,12,14,12,(x,y)=>girl?(y<6?'s':y<8?'g':'a'):'a',3)},[-7,-13,-7]);const e=O(a,0,-.27,0);
   part(R,e,0,0,0,[14,20,16],Object.assign({c1:{c:'#ff4f72',v:.04},c2:{c:'#2fae8a',v:.04}},cloth),v=>{v.rbox(2,6,2,10,13,10,(x,y)=>girl?(y<13?(y%2?(y%4===1?'c1':'g'):'c2'):'s'):(y<9?'g':'a'),2);v.rbox(3,0,3,8,8,9,'s',2);v.rbox(sd>0?1:10,2,7,3,5,3,'s',1);for(const z of[5,8])v.box(3,0,z,8,3,1,'s2')},[-7,-19,-7]);a.el=e;a.hand=O(e,0,-.36,.0);return a};
  this.aL=arm(1);this.aR=arm(-1);
  // legs with a knee
  const leg=(sd,skin)=>{const l=O(b,sd*.135,.02,0);part(R,l,0,0,0,[12,16,12],{a:{c:o.bottom,v:.05},a2:{c:shade(o.bottom,.85),v:.05}},v=>v.rbox(0,1,0,12,15,12,'a',2),[-6,-14,-6]);const e=O(l,0,-.29,0);part(R,e,0,0,0,[12,16,22],{a:{c:o.bottom,v:.05},a2:{c:shade(o.bottom,.82),v:.05},s:{c:sk,v:.02},j:{c:'#7c3d1f',v:.05},g:{c:'#ffc53a',v:.05,m:M.METAL},w:{c:'#f3e6cf',v:.03}},v=>{v.rbox(1,3,2,10,12,10,(x,y)=>y<5?(girl?'g':'a2'):(girl?'s':(y%4===1?'a2':'a')),2);v.rbox(0,1,1,12,4,17,'j',2);v.box(0,0,1,12,1,17,'w');v.box(4,3,17,4,3,3,'j');v.box(5,5,19,2,2,2,'g')},[-6,-14,-6]);l.kn=e;return l};
  this.lL=leg(1);this.lR=leg(-1);
  if(girl){const B2=o.bottom2||shade(o.bottom,.8);this.skirt=part(R,b,0,0,0,[76,30,76],{a:{c:o.bottom,v:.05},b:{c:B2,v:.05},g:{c:G,v:.06,m:M.METAL},w:{c:'#fff1d6',v:.05},v:{c:o.veil||G,v:.05}},v=>{for(let j=0;j<29;j++){const q=1-j/28,rad=11.5+Math.pow(q,.85)*21;for(let z=0;z<76;z++)for(let x=0;x<76;x++){const dx=x-37.5,dz=z-37.5,d=Math.hypot(dx,dz),a=Math.atan2(dz,dx),pl=Math.sin(a*18),W=rad+pl*1.5*q;if(!(d<W&&(d>W-3.2||j===28)))continue;const m=((a/6.2832*24)%1+1)%1;let k=pl>.1?'a':(pl<-.6?'b':'a');if(j<2)k='g';else if(j===3||j===9)k='g';else if(j<9)k=(Math.abs(m-.5)<.30-Math.abs(j-6)*.07)?'w':'b';else if(j===10||j>26)k=j>26?'g':k;else if(j%6===2&&Math.abs(((a/6.2832*18+(j%12===2?.5:0))%1+1)%1-.5)<.07)k='g';v.put(x,j,z,k)}}},[-38,-25.4,-38]);
   if(o.braid){this.br=[];let p=O(this.head,0,.30,-.62);for(let i=0;i<9;i++){const seg=O(p,0,i?-.115:0,0),w=Math.round(9-i*.45);const x=new VX(13,7,13,types);x.ell(6,3,6,w*.56,3.6,w*.52,(a,b2,c)=>((a+b2*1.3+(i%2)*3)%5<1.2)?'h3':((a-b2+20)%7<2?'h2':'h'));if(i%2===1)for(let q=0;q<7;q++){const a=q*.9;x.ell(6+Math.cos(a)*w*.52,2,6+Math.sin(a)*w*.52,1.2,1,1.2,q%2?'w':'p')}if(i===8){x.a.fill(0);x.cyl(6,6,2,6,2.2,3.6,'g');x.box(5,0,5,1,2,1,'w');x.box(7,0,7,1,2,1,'w')}const ob=x.obj(R,{scale:S,at:[-6.5*S,-5.5*S,-6.5*S]});seg.add(ob);this.br.push(seg);p=seg}}
   if(o.veil&&!o.plain){this.du=[];for(const sd of[1,-1]){let q=O(t,sd*.24,.60,-.27);const ch=[];for(let i=0;i<10;i++){const sg=O(q,0,0,i?-.145:0);const x=new VX(13,2,7,{v:{c:o.veil,v:.05},v2:{c:shade(o.veil,1.15),v:.05},g:{c:G,v:.05,m:M.METAL},e:{c:o.bottom,v:.05}});for(let z=0;z<7;z++)for(let a=0;a<13;a++)x.put(a,(a*3+i)%5===0?1:0,z,(a<2||a>10)?'e':(i===9&&z<4?'g':((a+z+i*3)%6===0&&a%3===0?'g':((i*6+z)%9<2?'v2':'v'))));sg.add(x.obj(R,{scale:S,at:[-6.5*S,-S,-6*S]}));ch.push(sg);q=sg}this.du.push(ch)}}}
  else if(o.stole!==0&&!o.plain){this.sc=[];let q=O(t,-.24,.64,-.27);for(let i=0;i<7;i++){const sg=O(q,0,0,i?-.13:0);const x=new VX(8,2,6,{o:{c:o.stole,v:.05},o2:{c:shade(o.stole,.8),v:.05},g:{c:'#ffc53a',v:.05,m:M.METAL}});for(let z=0;z<6;z++)for(let a=0;a<8;a++)x.put(a,(a+i)%4===0?1:0,z,a===0||a===7?'g':(i===6&&z<3?'o2':((i*6+z)%7<1?'o2':'o')));sg.add(x.obj(R,{scale:S,at:[-4*S,-S,-5*S]}));this.sc.push(sg);q=sg}}}
 // k: walk (phase) amp aL aR [x,z,y] eL eR (elbow) yaw pitch tilt lean twist wind hip leg leg2 knee face
 pose(t,k={}){const w=k.walk||0,a=k.amp||0,s=Math.sin(w),sd=this.girl?1:0;this.lL.rotation.x=-s*a*.95+(k.leg||0);this.lR.rotation.x=s*a*.95+(k.leg2==null?(k.leg||0):k.leg2);const kn=k.knee||0;this.lL.kn.rotation.x=kn+Math.max(0,Math.sin(w+2.2))*a*1.25;this.lR.kn.rotation.x=(k.knee2==null?kn:k.knee2)+Math.max(0,Math.sin(w+2.2+Math.PI))*a*1.25;
  const bob=Math.abs(Math.cos(w))*a*.09+Math.sin(t*2.1+sd+(this.o.seed||0))*.008;this.hips.position.y=.62+bob+(k.hip||0);const e0=k.eL==null?-.12-a*1.0:k.eL,e1=k.eR==null?-.12-a*1.0:k.eR;
  this.aL.rotation.set(s*a*.85+(k.aL?k.aL[0]:0),k.aL&&k.aL[2]||0,(k.aL?k.aL[1]:.12)+Math.sin(t*1.7)*.02);this.aR.rotation.set(-s*a*.85+(k.aR?k.aR[0]:0),k.aR&&k.aR[2]||0,(k.aR?k.aR[1]:-.12)-Math.sin(t*1.7)*.02);this.aL.el.rotation.x=e0;this.aR.el.rotation.x=e1;
  this.torso.rotation.set((k.lean||0)+Math.sin(t*2.1+sd)*.008,(k.twist||0)+s*a*.14,Math.cos(w)*a*.03);this.neck.rotation.set((k.pitch||0)+Math.sin(t*1.9+sd)*.018-(k.lean||0)*.5,(k.yaw||0)-s*a*.08,(k.tilt||0)+Math.sin(t*1.3+sd)*.025);
  if(this.skirt){this.skirt.rotation.set((k.lean||0)*-.3+s*a*.05,Math.sin(t*1.1)*.02,Math.cos(w)*a*.06);const sc=1+a*.05*Math.abs(s)+Math.sin(t*2.3)*.006;this.skirt.scale.set(sc,1,sc)}
  const W=k.wind==null?.35:k.wind;if(this.br)this.br.forEach((o,i)=>o.rotation.set(W*(i?.10:.32)+Math.sin(t*3-i*.6)*.045*(1+W),0,Math.sin(t*2.3-i*.5)*.045*(1+W)));
  if(this.du)this.du.forEach((c,j)=>c.forEach((o,i)=>{const dr=i===0?1.35*(1-clamp(W)):.0;o.rotation.set(-dr*1+Math.sin(t*6-i*.7+j)*(.09+.15*W)*(i?1:.4),(j?-1:1)*(i===0?.25:.02),0)}));
  if(this.sc)this.sc.forEach((o,i)=>{const dr=i===0?1.3*(1-clamp(W)):0;o.rotation.set(-dr+Math.sin(t*7-i*.75)*(.09+.18*W)*(i?1:.4),i===0?-.2:.03,0)});
  this.face.set(k.face||{});this.fq.d.tex=this.face.t}}
// guests: same maker, other clothes. kind 0..9
export const GUESTS=[
 {girl:0,turban:'#e8402f',mous:1,beard:'#2a1a14',top:'#fff1d8',top2:'#c8433c',bottom:'#fff1d8',stole:'#d7263d',kalgi:1},
 {girl:1,hair:'#d9d3cc',grey:1,bun:0,veilCap:'#f7e8c8',top:'#2f8f86',bottom:'#2f8f86',veil:'#f7e8c8',braid:0,flowers:0},
 {girl:0,turban:'#ffb02e',beard:'#efe9e0',mous:1,grey:1,glasses:1,top:'#7a4bb0',top2:'#ffe6b0',bottom:'#fff1d8',stole:'#fff1d8'},
 {girl:1,bun:1,top:'#7a3fc0',top2:'#ffd36a',bottom:'#8f4fd0',bottom2:'#6d35a8',veil:'#ff7fae',braid:0,flowers:0},
 {girl:0,hair:'#1f1512',top:'#ffb02e',top2:'#fff1d8',bottom:'#fff1d8',stole:'#17877f'},
 {girl:1,top:'#0f8f6a',bottom:'#13a57a',bottom2:'#0b7a59',veil:'#ffd23f',braid:1,flowers:1,skin:'#d99a6c'},
 {girl:0,turban:'#ff6fa3',beard:'#3a2218',mous:1,top:'#2456b8',top2:'#fff1d8',bottom:'#fff1d8',stole:'#ffb02e',skin:'#c98352'},
 {girl:1,hair:'#5a3322',bun:1,glasses:1,top:'#ff8427',bottom:'#ff9a3c',bottom2:'#dd6a14',veil:'#fff1d8',braid:0,flowers:0},
 {girl:0,hair:'#2a1712',top:'#d7263d',top2:'#ffe6b0',bottom:'#fff1d8',stole:0,plain:1,kid:1},
 {girl:1,hair:'#2a1712',top:'#ff7fae',bottom:'#ffa6c6',bottom2:'#ff7fae',veil:0,plain:1,braid:0,bun:0,flowers:1,kid:1}];
export function guest(R,i){const g=Object.assign({seed:20+i},GUESTS[i%GUESTS.length]);const p=new Person(R,!!g.girl,g);if(g.kid)p.root.scale.setScalar(.72);return p}
