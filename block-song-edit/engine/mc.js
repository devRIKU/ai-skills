// mc.js : small WebGL2 renderer for block song edits. Everything is a function of time: update(t) poses the scene,
// the renderer poses it twice (t - 1/60 and t) and gets exact per-pixel movement for real motion blur.
import * as T from './three.module.min.js';
export {T};
const TAU=Math.PI*2;
export const clamp=(x,a=0,b=1)=>Math.min(b,Math.max(a,x)),lerp=(a,b,k)=>a+(b-a)*k,ss=(a,b,x)=>{x=clamp((x-a)/(b-a));return x*x*(3-2*x)};
export const eIO=x=>{x=clamp(x);return x<.5?4*x*x*x:1-Math.pow(-2*x+2,3)/2},eO=x=>1-Math.pow(1-clamp(x),3),eI=x=>Math.pow(clamp(x),3),
 back=x=>{x=clamp(x);const c=1.70158;return 1+(c+1)*Math.pow(x-1,3)+c*Math.pow(x-1,2)};
export function rng(s){let a=s>>>0;return()=>{a=a+0x6D2B79F5|0;let t=Math.imul(a^a>>>15,1|a);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296}}
export const hex=h=>{const c=parseInt(h.slice(1),16);return[(c>>16)/255,((c>>8)&255)/255,(c&255)/255]};
const lin=c=>c.map(v=>Math.pow(v,2.2));
export const hash2=(x,y,s=0)=>{let h=Math.sin(x*127.1+y*311.7+s*74.7)*43758.5453;return h-Math.floor(h)};
export function noise(x,y,s=0){const i=Math.floor(x),j=Math.floor(y),f=x-i,g=y-j,u=f*f*(3-2*f),v=g*g*(3-2*g);return lerp(lerp(hash2(i,j,s),hash2(i+1,j,s),u),lerp(hash2(i,j+1,s),hash2(i+1,j+1,s),u),v)}
export const fbm=(x,y,s=0)=>noise(x,y,s)*.55+noise(x*2.1,y*2.1,s+3)*.28+noise(x*4.3,y*4.3,s+7)*.17;
// ---------- materials
export const M={PLAIN:0,WOOD:1,GRASS:2,STONE:3,LEAF:4,CLOTH:5,LAMP:6,WATER:7,FACE:8,SAND:10,ROOF:11,BRICK:12,METAL:13,DIRT:14,VOXEL:15};
// ---------- shaders
const COMMON=`#version 300 es
precision highp float;precision highp int;precision highp sampler2DShadow;
`;
const SKY=`
uniform vec3 uSkyT,uSkyM,uSkyH,uSun,uSunC,uSunGlow;uniform vec4 uSkyP; // skyP: stars, sun size, moon?, horizon power
uniform float uTime;
float h21(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
vec3 skyBase(vec3 d){float y=max(d.y,0.);vec3 c=mix(uSkyH,uSkyM,smoothstep(0.,.28*uSkyP.w,y));c=mix(c,uSkyT,smoothstep(.12*uSkyP.w,.8,y));
 float s=max(dot(d,uSun),0.);c+=uSunGlow*(pow(s,6.)*.35+pow(s,40.)*.6);return c;}
`;
const VS=(inst)=>COMMON+`
layout(location=0) in vec3 aPos;layout(location=1) in vec3 aNrm;layout(location=2) in vec2 aUv;layout(location=3) in vec4 aCol;layout(location=4) in vec4 aAux;
${inst?`layout(location=5) in vec4 iA;layout(location=6) in vec4 iB;layout(location=7) in vec4 iC;layout(location=8) in vec4 iR;`:''}
uniform mat4 uVP,uVPp,uM,uMp,uShM;uniform vec4 uP,uPp,uS,uBox;
out vec3 vW,vN;out vec2 vUv;out vec4 vC;out vec4 vX;out vec4 vA,vB;flat out float vMat;
mat3 rot(vec3 a,float g){a=normalize(a);float c=cos(g),s=sin(g),o=1.-c;return mat3(o*a.x*a.x+c,o*a.x*a.y+a.z*s,o*a.z*a.x-a.y*s,o*a.x*a.y-a.z*s,o*a.y*a.y+c,o*a.y*a.z+a.x*s,o*a.z*a.x+a.y*s,o*a.y*a.z-a.x*s,o*a.z*a.z+c);}
${inst?`
vec3 inst(vec3 p,vec4 P,out mat3 R){
 vec3 ax=iR.xyz-.5+vec3(.01,.02,.03);
 if(P.w>1.5){ // drifting particles in a box
  vec3 q=iA.xyz+iB.xyz*P.z+vec3(sin(P.z*1.3+iR.x*40.),0.,cos(P.z*1.1+iR.y*40.))*iB.w;
  q=mod(q+uBox.xyz*.5,uBox.xyz)-uBox.xyz*.5;R=rot(ax,P.z*(1.+iR.z*3.)+iR.x*6.);
  vec3 e=abs(q)/(uBox.xyz*.5);float k=1.-smoothstep(.8,1.,max(e.x,max(e.y,e.z)));
  return q+R*(p*iA.w*k*P.x);}
 float s=clamp((P.x/uS.x-iR.w*.6)/.4,0.,1.);if(P.x<=0.)s=0.;float k=pow(1.-s,3.);
 float o=clamp((P.y/uS.y-iR.w*.45)/.55,0.,1.);if(P.y<=0.)o=0.;float oo=1.-(1.-o)*(1.-o);
 vec3 c=iA.xyz+iB.xyz*k+(iB.xyz*.25+(iR.xyz-.5)*uS.z)*oo+vec3(0.,-uS.w*o*o,0.);
 float z=iA.w*smoothstep(0.,.2,s)*(1.-o*o);
 R=rot(ax,k*(3.+iR.x*6.)+oo*(2.+iR.y*7.));if(k+oo<.0001)R=mat3(1.);
 return c+R*(p*z);}
`:''}
void main(){
 vec3 p=aPos,q=aPos,n=aNrm;
 ${inst?`mat3 R,R2;p=inst(aPos,uP,R);q=inst(aPos,uPp,R2);n=R*aNrm;vC=iC;vMat=iC.w*255.;vX=vec4(aAux.x,0.,iR.x,0.);`:`vC=aCol;vMat=aCol.w*255.;vX=aAux;`}
 vec4 w=uM*vec4(p,1.);vW=w.xyz;vN=mat3(uM)*n;vUv=aUv;
 #ifdef SHADOW
 gl_Position=uShM*w;
 #else
 gl_Position=uVP*w;vA=gl_Position;vB=uVPp*(uMp*vec4(q,1.));
 #endif
}`;
const FS=COMMON+SKY+`
in vec3 vW,vN;in vec2 vUv;in vec4 vC;in vec4 vX;in vec4 vA,vB;flat in float vMat;
layout(location=0) out vec4 oC;layout(location=1) out vec4 oV;
uniform vec3 uCam,uAmbT,uAmbB,uLampC,uTint;uniform vec4 uFog;uniform mat4 uShM;uniform sampler2DShadow uSh;uniform sampler2D uTex,uRefl;uniform vec4 uPL[6];uniform vec3 uPC[6];uniform int uNL;
uniform float uLampK,uPix,uClipY,uEmis,uAlpha,uShK,uWarmN;uniform vec2 uRes;uniform vec3 uFlash;uniform vec4 uGrey;uniform float uGloss;
float ign(vec2 p){return fract(52.9829189*fract(dot(p,vec2(.06711056,.00583715))));}
float shadow(vec3 w,vec3 n){vec4 s=uShM*vec4(w+n*.045,1.);vec3 c=s.xyz*.5+.5;if(c.x<0.||c.y<0.||c.x>1.||c.y>1.||c.z>1.)return 1.;
 float a=ign(gl_FragCoord.xy)*6.283,cs=cos(a),sn=sin(a),r=0.;mat2 m=mat2(cs,sn,-sn,cs);float k=uShK;c.z-=.0009;
 r+=texture(uSh,vec3(c.xy+m*vec2(-.33,-.62)*k,c.z));r+=texture(uSh,vec3(c.xy+m*vec2(.71,-.22)*k,c.z));r+=texture(uSh,vec3(c.xy+m*vec2(.24,.77)*k,c.z));r+=texture(uSh,vec3(c.xy+m*vec2(-.85,.31)*k,c.z));r+=texture(uSh,vec3(c.xy+m*vec2(.02,.06)*k,c.z));r+=texture(uSh,vec3(c.xy+m*vec2(.55,.45)*k,c.z));
 return r/6.;}
vec3 paint(float m,vec3 c,vec2 uv,float rnd){
 float P=uPix;vec2 q=floor(uv*P),b=floor(uv+.0001),f=fract(uv);float fw=max(fwidth(uv.x),fwidth(uv.y))*P;float k=clamp(1.6-fw,0.,1.);
 float n=h21(q+rnd*37.+m*11.),n2=h21(floor(q/2.)+rnd*17.+5.),bl=h21(b+m*3.1);
 float v=1.;
 if(m<.5)v=1.+(n-.5)*.05*k+(bl-.5)*.05;
 else if(m<1.5){float r=floor(uv.y*4.);float g=h21(vec2(floor(q.x/5.),q.y));v=1.+(g-.5)*.22*k+(h21(vec2(r,b.x))-.5)*.16;v*=1.-.28*k*step(fract(uv.y*4.),.26);}
 else if(m<2.5){v=1.+(n-.5)*.26*k+(n2-.5)*.18*k+(bl-.5)*.13;c=mix(c,c*vec3(1.25,1.1,.6),step(.93,n)*k);}
 else if(m<3.5){v=1.+(n2-.5)*.20*k+(n-.5)*.08*k+(bl-.5)*.12;}
 else if(m<4.5){v=.82+n*.36*k+.18*(1.-k)+(n2-.5)*.25*k+(bl-.5)*.2;}
 else if(m<5.5){float w=mod(q.x+q.y,2.);v=1.+(w-.5)*.05*k+(n-.5)*.07*k+(n2-.5)*.05*k;}
 else if(m<6.5){float d=max(abs(f.x-.5),abs(f.y-.5));v=1.12-.35*smoothstep(.25,.5,d)+(n-.5)*.10*k;}
 else if(m>9.5&&m<10.5){v=1.+(n-.5)*.10*k+(n2-.5)*.07*k+(bl-.5)*.06;}
 else if(m>10.5&&m<11.5){float r=fract(uv.y*2.+step(.5,fract(uv.x*1.))*.0);v=.80+.36*r+(h21(vec2(floor(uv.x*3.),floor(uv.y*2.)))-.5)*.22+(n-.5)*.08*k;}
 else if(m>11.5&&m<12.5){vec2 g=vec2(uv.x*2.+.5*mod(floor(uv.y*4.),2.),uv.y*4.);vec2 gf=fract(g);float l=step(gf.y,.16)+step(gf.x,.08);v=1.+(h21(floor(g))-.5)*.26+(n-.5)*.08*k;v*=1.-.30*min(l,1.)*k;}
 else if(m>12.5&&m<13.5){v=1.+(n2-.5)*.10*k;}
 else if(m>13.5){v=1.+(n-.5)*.25*k+(n2-.5)*.22*k;}
 return c*v;}
void main(){
 if(vW.y<uClipY)discard;
 vec3 n=normalize(vN),V=uCam-vW;float dist=length(V);V/=dist;
 vec3 c=pow(vC.rgb,vec3(2.2));float m=vMat;float emis=0.;
 if(m>7.5&&m<8.5){vec4 tx=texture(uTex,vUv);c=pow(tx.rgb,vec3(2.2));}
 else if(m>14.5){vec2 b=floor(vUv+.0002),ff=fract(vUv+.0002);float fw=max(fwidth(vUv.x),fwidth(vUv.y)),k=clamp(1.5-fw*1.1,0.,1.),k2=clamp(1.4-fw*.35,0.,1.);float r1=h21(b+vX.z*61.+m),r2=h21(floor(b/4.)+vX.z*23.),v=vX.w;c*=1.+(r1-.5)*2.*v*k+(r2-.5)*.9*v*k2;c=mix(c,c*vec3(1.10,1.02,.88),step(.80,r1)*v*3.*k);
   float e=max(abs(ff.x-.5),abs(ff.y-.5)),g=clamp(1.-fw*3.2,0.,1.);c*=1.-.30*smoothstep(.5-.05-fw,.5-fw*.25,e)*g;float up=1.-ff.y;c*=1.+.16*smoothstep(.24,.10,up)*step(.045,up)*g;}
 else c=paint(m,c,vUv,vX.z);
 c*=uTint;
 float ao=vX.x,glow=vX.y;
 if(m<7.5||m>8.5&&m<14.5){vec2 f=abs(fract(vUv+.0001)-.5);float fw=max(fwidth(vUv.x),fwidth(vUv.y));float e=smoothstep(.5-.045-fw,.5-fw*.2,max(f.x,f.y))*clamp(1.-fw*5.,0.,1.)*vX.w;c*=1.-.24*e;}
 vec3 L=uSun;float nl=dot(n,L);float sh=nl>0.?shadow(vW,n):0.;
 if(m>3.5&&m<4.5)nl=nl*.6+.4;
 vec3 col=c*(uSunC*max(nl,0.)*sh);
 float hemi=n.y*.5+.5;vec3 amb=mix(uAmbB,uAmbT,hemi)*(.84+.16*abs(n.x));
 col+=c*amb*ao*ao;
 col+=c*uLampC*uLampK*glow*glow*(.35+.65*ao);
 for(int i=0;i<uNL;i++){vec3 d=uPL[i].xyz-vW;float r=length(d);d/=r;float a=max(0.,1.-r/uPL[i].w);col+=c*uPC[i]*a*a/(1.+r*r*.25)*(max(dot(n,d),0.)*.8+.2);}
 float rim=pow(1.-max(dot(n,V),0.),3.);col+=c*uSunGlow*rim*max(dot(-V,L),0.)*1.3*ao;
 if(m>5.5&&m<6.5)col=c*(1.2+uLampK*3.2)*uEmis;
 if(m>12.5&&m<13.5){vec3 hh=normalize(L+V);col+=uSunC*pow(max(dot(n,hh),0.),40.)*sh*.9+c*skyBase(reflect(-V,n))*.7;}
 if(m>6.5&&m<7.5){vec2 wq=floor(vW.xz*3.)/3.;float a=sin(wq.x*1.7+uTime*1.6+sin(wq.y*.9+uTime))+sin(wq.y*2.3-uTime*1.3+wq.x*.6);
  vec3 wn=normalize(vec3(a*.030,1.,cos(wq.y*1.9+uTime*1.5+wq.x)*.030));vec3 r=reflect(-V,wn);r.y=abs(r.y);
  vec2 suv=gl_FragCoord.xy/uRes;vec4 rf=texture(uRefl,vec2(suv.x,1.-suv.y)+vec2(wn.x,wn.z)*.35);vec3 rc=rf.a>.5?rf.rgb:skyBase(r);
  float F=.10+.90*pow(1.-max(dot(n,V),0.),3.);col=mix(c*(uAmbT*.8+uSunC*.35*sh+uLampC*uLampK*glow*glow),rc,F);col+=uSunC*pow(max(dot(r,L),0.),180.)*4.*sh;}
 {vec3 hh=normalize(L+V);col+=uSunC*(pow(max(dot(n,hh),0.),18.)*uGloss*sh)*(c*.6+.12);}
 float fg=1.-exp(-pow(dist*uFog.x,uFog.y));vec3 fd=-V;fd.y=max(fd.y,.0);vec3 fc=skyBase(normalize(fd));fg=clamp(fg*uFog.z,0.,1.);if(m>5.5&&m<6.5)fg*=.45;
 col=mix(col,fc,fg);col+=c*uFlash;
 if(uGrey.z>0.){float gk=uGrey.z*smoothstep(-uGrey.y,uGrey.y,vW.x-uGrey.x+(h21(floor(vW.xz*2.))-.5)*uGrey.y*1.6);float l=dot(col,vec3(.3,.55,.15));col=mix(col,vec3(l)*vec3(.92,.86,.80)*.62,gk);}
 oC=vec4(col,dist);vec2 v=(vA.xy/vA.w-vB.xy/max(vB.w,.01))*.5;oV=vec4(v,0.,1.);
}`;
const SKYFS=COMMON+SKY+`
in vec2 vP;layout(location=0) out vec4 oC;layout(location=1) out vec4 oV;uniform mat4 uIVP,uVPp;uniform vec3 uCam,uSunDisc;
void main(){vec4 a=uIVP*vec4(vP,1.,1.);vec3 d=normalize(a.xyz/a.w-uCam);vec3 c=skyBase(d);
 vec3 up=vec3(0.,1.,0.),r=normalize(cross(up,uSun)),u=cross(uSun,r);float f=dot(d,uSun);vec2 s=vec2(dot(d,r),dot(d,u))/max(f,.001);float z=uSkyP.y;
 if(f>0.&&z>0.){vec2 g=floor(s/z*8.+.5)/8.;vec2 q=abs(s)/z;float in1=uSkyP.z>.5?step(length(floor(s/z*9.)+.5)/9.,1.):step(max(q.x,q.y),1.);
  vec3 sc=uSunDisc;if(uSkyP.z>.5){float cr=h21(floor(s/z*9.)+3.);sc*=1.-.22*step(.72,cr)-.05*cr;}c=mix(c,sc,in1);}
 if(uSkyP.x>0.&&d.y>0.){vec2 sp=d.xz/(d.y+.35)*46.;vec2 id=floor(sp),fr=abs(fract(sp)-.5);float h=h21(id);float st=step(.972,h)*step(max(fr.x,fr.y),.10+.13*h21(id+7.));c+=vec3(1.,.96,.88)*st*uSkyP.x*(.55+.45*sin(uTime*2.+h*90.))*smoothstep(.02,.3,d.y);}
 oC=vec4(c,900.);vec4 b=uVPp*vec4(uCam+d*900.,1.);oV=vec4((vP-b.xy/b.w)*.5,0.,1.);}`;
const QVS=COMMON+`out vec2 vP;void main(){vec2 p=vec2((gl_VertexID<<1)&2,gl_VertexID&2);vP=p*2.-1.;gl_Position=vec4(vP,0.,1.);}`;
const P=(b,o='vec4')=>COMMON+`in vec2 vP;out ${o} o;uniform sampler2D A,B,C,D;uniform vec4 u,w,x,y;\n`+b;
const TILE=P(`void main(){ivec2 p=ivec2(gl_FragCoord.xy);ivec2 st=ivec2(w.xy);int n=int(w.z);vec2 b=vec2(0);float bm=0.;for(int i=0;i<n;i++){ivec2 q=(st.x>0?ivec2(p.x*n+i,p.y):ivec2(p.x,p.y*n+i));vec2 v=texelFetch(A,min(q,ivec2(u.xy)-1),0).xy;float m=dot(v*u.zw,v*u.zw);if(m>bm){bm=m;b=v;}}o=vec4(b,0,1);}`);
const NEI=P(`void main(){ivec2 p=ivec2(gl_FragCoord.xy);ivec2 s=textureSize(A,0)-1;vec2 b=vec2(0);float bm=-1.;for(int j=-1;j<=1;j++)for(int i=-1;i<=1;i++){vec2 v=texelFetch(A,clamp(p+ivec2(i,j),ivec2(0),s),0).xy;float m=dot(v*u.xy,v*u.xy);if(m>bm){bm=m;b=v;}}o=vec4(b,0,1);}`);
const MB=P(`float ign(vec2 p){return fract(52.9829189*fract(dot(p,vec2(.06711056,.00583715))));}
void main(){vec2 uv=vP*.5+.5;vec4 c=texture(A,uv);float j=ign(gl_FragCoord.xy);vec2 v=texture(C,uv+(vec2(ign(gl_FragCoord.yx+7.),j)-.5)*.5/vec2(textureSize(C,0))).xy*w.x;float L=length(v*u.xy);if(L<1.){o=c;return;}
 float mx=w.y;if(L>mx){v*=mx/L;L=mx;}vec2 vc=texture(B,uv).xy*w.x;float lc=max(length(vc*u.xy),.5);float W=1./lc;vec3 s=c.rgb*W;int N=int(w.z);
 for(int i=0;i<N;i++){float t=mix(-.5,.5,(float(i)+j)/float(N));vec2 q=uv+v*t;vec4 cs=texture(A,q);float ls=max(length(texture(B,q).xy*w.x*u.xy),.5);float D=abs(t)*L;
  float f=clamp(1.-(cs.a-c.a)/max(.15*min(cs.a,c.a),.05),0.,1.),b=clamp(1.-(c.a-cs.a)/max(.15*min(cs.a,c.a),.05),0.,1.);
  float a=f*clamp(1.-D/ls,0.,1.)+b*clamp(1.-D/lc,0.,1.)+(1.-smoothstep(.95*ls,1.05*ls,D))*(1.-smoothstep(.95*lc,1.05*lc,D))*2.;W+=a;s+=cs.rgb*a;}
 o=vec4(s/W,c.a);}`);
const AOF=P(`float ign(vec2 p){return fract(52.9829189*fract(dot(p,vec2(.06711056,.00583715))));}
void main(){vec2 uv=vP*.5+.5;float d=texture(A,uv).a;if(d>120.){o=vec4(1);return;}
 float r=ign(gl_FragCoord.xy)*6.283,s=0.;float R=w.x/d;
 for(int i=0;i<10;i++){float k=(float(i)+.5)/10.;float a=r+float(i)*2.4;vec2 q=vec2(cos(a),sin(a))*sqrt(k)*R*vec2(u.y/u.x,1.);float e=texture(A,uv+q).a,e2=texture(A,uv-q).a;float dd=d-e,d2=d-e2;float pl=(dd+d2)*.5;s+=smoothstep(.02,.22,pl)*(1.-smoothstep(.5,1.4,max(dd,d2)));}
 o=vec4(1.-s/10.*w.y);}`);
const DN=P(`void main(){vec2 uv=vP*.5+.5,t=1./vec2(textureSize(A,0));vec3 c=texture(A,uv).rgb*4.;c+=texture(A,uv+t*vec2(1,1)).rgb+texture(A,uv+t*vec2(-1,1)).rgb+texture(A,uv+t*vec2(1,-1)).rgb+texture(A,uv-t).rgb;c/=8.;if(w.x>0.){float l=max(c.r,max(c.g,c.b));c=min(c,vec3(14.));c*=smoothstep(w.x,w.x*2.2,l);}o=vec4(c,1);}`);
const UP=P(`void main(){vec2 uv=vP*.5+.5,t=1./vec2(textureSize(A,0));vec3 c=vec3(0);for(int j=-1;j<=1;j++)for(int i=-1;i<=1;i++)c+=texture(A,uv+t*vec2(i,j)).rgb*float((2-abs(i))*(2-abs(j)));o=vec4(c/16.+texture(B,uv).rgb*w.x,1);}`);
const DOF=P(`float coc(float d){return clamp(abs(d-w.x)/d*w.y-w.z,0.,1.);}
void main(){vec2 uv=vP*.5+.5;vec4 c0=texture(A,uv);float k0=coc(c0.a);float r=fract(52.98*fract(dot(gl_FragCoord.xy,vec2(.0671,.00584))))*6.283;vec4 s=vec4(min(c0.rgb,vec3(9.)),k0);float W=1.;float R=w.w;
 for(int i=0;i<26;i++){float q=sqrt((float(i)+.5)/26.);float a=r+float(i)*2.39996;vec2 o2=vec2(cos(a),sin(a))*q*R;vec4 c=texture(A,uv+o2/u.xy);float k=coc(c.a);float rad=q;float w1=smoothstep(rad-.15,rad+.05,(c.a>c0.a+.3)?min(k,max(k0,.0)):k);s+=vec4(min(c.rgb,vec3(9.)),k)*w1;W+=w1;}
 o=s/W;}`);
const RAY=P(`void main(){vec2 uv=vP*.5+.5;vec2 d=(w.xy-uv);float j=fract(52.98*fract(dot(gl_FragCoord.xy,vec2(.0671,.00584))));vec3 s=vec3(0);for(int i=0;i<28;i++){float k=(float(i)+j)/28.;vec2 q=uv+d*k*.9;vec4 c=texture(A,q);s+=min(c.rgb,vec3(3.))*step(500.,c.a)*(1.-k*.7)*step(0.,q.x)*step(q.x,1.)*step(0.,q.y)*step(q.y,1.);}o=vec4(s/28.,1);}`);
const FIN=P(`uniform sampler2D E,F;uniform vec3 uLift,uGain;uniform vec4 uDof;float h(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
vec3 aces(vec3 v){v=mat3(.59719,.076,.0284,.35458,.90834,.13383,.04823,.01566,.83777)*v;vec3 a=v*(v+.0245786)-.000090537,b=v*(.983729*v+.4329510)+.238081;v=a/b;return clamp(mat3(1.60475,-.10208,-.00327,-.53108,1.10813,-.07276,-.07367,-.00605,1.07602)*v,0.,1.);}
void main(){vec2 uv=vP*.5+.5;vec2 cc=uv-.5;vec3 c;vec2 ab=cc*dot(cc,cc)*w.w;c.r=texture(A,uv+ab).r;c.g=texture(A,uv).g;c.b=texture(A,uv-ab).b;if(uDof.w>0.){float dd=texture(A,uv).a;float k=clamp(abs(dd-uDof.x)/dd*uDof.y-uDof.z,0.,1.);vec4 bl=texture(F,uv);c=mix(c,bl.rgb,clamp(max(smoothstep(0.,.22,k),smoothstep(.25,.7,bl.a)),0.,1.));}
 c*=mix(1.,texture(D,uv).r,x.w);c+=texture(B,uv).rgb*w.x;c+=texture(C,uv).rgb*x.rgb;
 c*=w.y;c*=uGain;c=mix(c,y.rgb*4.,y.a);c=aces(c);c=pow(c,vec3(1./2.2));c=c+uLift*(1.-c);
 float l=dot(c,vec3(.299,.587,.114));c=mix(vec3(l),c,w.z);c=mix(c,c*c*(3.-2.*c),.22);
 c*=1.-u.z*smoothstep(.35,.95,length(cc*vec2(.85,1.)*1.25));c+=(h(gl_FragCoord.xy+u.w)-.5)*.022;
 vec4 o2=texture(E,vec2(uv.x,1.-uv.y));c=mix(c,o2.rgb/max(o2.a,.001),o2.a);
 o=vec4(c,1);}`);
// edge smoothing after the grade: cheaper than 4 samples a pixel, fine at 2K
const AA=P(`float L(vec3 c){return dot(c,vec3(.299,.587,.114));}
void main(){vec2 t=1./u.xy,uv=vP*.5+.5;vec3 m=texture(A,uv).rgb;float lm=L(m),n=L(texture(A,uv+vec2(0,t.y)).rgb),s=L(texture(A,uv-vec2(0,t.y)).rgb),e=L(texture(A,uv+vec2(t.x,0)).rgb),w0=L(texture(A,uv-vec2(t.x,0)).rgb);float hi=max(lm,max(max(n,s),max(e,w0))),lo=min(lm,min(min(n,s),min(e,w0))),r=hi-lo;if(r<max(.035,hi*.09)){o=vec4(m,1);return;}
 float nw=L(texture(A,uv+vec2(-t.x,t.y)).rgb),ne=L(texture(A,uv+t).rgb),sw=L(texture(A,uv-t).rgb),se=L(texture(A,uv+vec2(t.x,-t.y)).rgb);float eh=abs(nw+sw-2.*w0)+2.*abs(n+s-2.*lm)+abs(ne+se-2.*e),ev=abs(nw+ne-2.*n)+2.*abs(w0+e-2.*lm)+abs(sw+se-2.*s);bool H=eh>=ev;float a=H?s:w0,b=H?n:e;float ga=abs(a-lm),gb=abs(b-lm);vec2 st=H?vec2(0,t.y):vec2(t.x,0);float la;if(ga>=gb){st=-st;la=.5*(a+lm);}else la=.5*(b+lm);float g=max(ga,gb)*.25;vec2 d=H?vec2(t.x,0):vec2(0,t.y),q=uv+st*.5,p1=q-d,p2=q+d;float e1=L(texture(A,p1).rgb)-la,e2=L(texture(A,p2).rgb)-la;bool k1=abs(e1)>=g,k2=abs(e2)>=g;for(int i=0;i<9;i++){float z=i<3?1.:i<6?2.:4.;if(!k1){p1-=d*z;e1=L(texture(A,p1).rgb)-la;k1=abs(e1)>=g;}if(!k2){p2+=d*z;e2=L(texture(A,p2).rgb)-la;k2=abs(e2)>=g;}if(k1&&k2)break;}
 float d1=H?uv.x-p1.x:uv.y-p1.y,d2=H?p2.x-uv.x:p2.y-uv.y;float ed=d1<d2?e1:e2;float off=((lm-la)<0.)!=(ed<0.)?.5-min(d1,d2)/(d1+d2):0.;float av=(2.*(n+s+e+w0)+nw+ne+sw+se)/12.;float sb=clamp(abs(av-lm)/r,0.,1.);sb=sb*sb*(3.-2.*sb);off=max(off,sb*sb*.6);o=vec4(texture(A,uv+st*off).rgb,1);}`);
// ---------- renderer
export class Renderer{
 constructor(canvas,W,H,opt={}){this.W=W;this.H=H;this.opt=Object.assign({msaa:0,fxaa:1,shadow:3072,mbN:14},opt);canvas.width=W;canvas.height=H;
  const gl=this.gl=canvas.getContext('webgl2',{antialias:false,alpha:false,preserveDrawingBuffer:true,powerPreference:'high-performance'});
  gl.getExtension('EXT_color_buffer_float');gl.getExtension('OES_texture_float_linear');gl.getExtension('EXT_color_buffer_half_float');
  this.p={};const d=(n,v,f)=>this.p[n]=this.prog(v,f,n);
  d('m',VS(0),FS);d('i',VS(1),FS);const sfs=COMMON+'void main(){}';this.p.sm=this.prog(VS(0).replace('precision highp float','#define SHADOW\nprecision highp float'),sfs,'sm');this.p.si=this.prog(VS(1).replace('precision highp float','#define SHADOW\nprecision highp float'),sfs,'si');
  d('sky',QVS,SKYFS);d('tile',QVS,TILE);d('nei',QVS,NEI);d('mb',QVS,MB);d('dn',QVS,DN);d('up',QVS,UP);d('ray',QVS,RAY);d('fin',QVS,FIN);d('ao',QVS,AOF);d('dof',QVS,DOF);d('aa',QVS,AA);if(this.opt.fxaa)this.ldr=this.rt(W,H);
  const S=this.opt.shadow;this.shT=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,this.shT);gl.texStorage2D(gl.TEXTURE_2D,1,gl.DEPTH_COMPONENT24,S,S);
  for(const[k,v]of[[gl.TEXTURE_MIN_FILTER,gl.LINEAR],[gl.TEXTURE_MAG_FILTER,gl.LINEAR],[gl.TEXTURE_COMPARE_MODE,gl.COMPARE_REF_TO_TEXTURE],[gl.TEXTURE_COMPARE_FUNC,gl.LEQUAL],[gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE],[gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE]])gl.texParameteri(gl.TEXTURE_2D,k,v);
  this.shF=gl.createFramebuffer();gl.bindFramebuffer(gl.FRAMEBUFFER,this.shF);gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.DEPTH_ATTACHMENT,gl.TEXTURE_2D,this.shT,0);gl.drawBuffers([gl.NONE]);
  this.main=this.msrt(W,H,this.opt.msaa);this.rW=W>>1;this.rH=H>>1;this.refl=this.msrt(this.rW,this.rH,this.opt.msaa?2:0);
  const TS=this.TS=Math.round(H/64);this.tA=this.rt(Math.ceil(W/TS),H);this.tB=this.rt(Math.ceil(W/TS),Math.ceil(H/TS));this.tC=this.rt(Math.ceil(W/TS),Math.ceil(H/TS));
  this.mbT=this.rt(W,H);this.bl=[];this.bu=[];let w=W,h=H;for(let i=0;i<7;i++){w=Math.max(2,w>>1);h=Math.max(2,h>>1);this.bl.push(this.rt(w,h));this.bu.push(this.rt(w,h));}
  this.rayT=this.rt(W>>2,H>>2);this.aoT=this.rt(W>>1,H>>1);this.dofT=this.rt(W>>1,H>>1);this.black=this.solid([0,0,0,0]);this.over=this.black;this.vaoQ=gl.createVertexArray();this.cube=boxGeo(this,1);}
 solid(c){const gl=this.gl,t=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,t);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,1,1,0,gl.RGBA,gl.UNSIGNED_BYTE,new Uint8Array(c));gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.NEAREST);return t}
 tex(cv,near=true,t=null){const gl=this.gl;t=t||gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,t);gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL,!near);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,cv);gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL,false);const f=near?gl.NEAREST:gl.LINEAR;gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,f);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,f);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);return t}
 prog(v,f,n){const gl=this.gl,p=gl.createProgram();for(const[t,s]of[[gl.VERTEX_SHADER,v],[gl.FRAGMENT_SHADER,f]]){const o=gl.createShader(t);gl.shaderSource(o,s);gl.compileShader(o);if(!gl.getShaderParameter(o,gl.COMPILE_STATUS))throw new Error(n+': '+gl.getShaderInfoLog(o));gl.attachShader(p,o)}gl.linkProgram(p);if(!gl.getProgramParameter(p,gl.LINK_STATUS))throw new Error(n+' link '+gl.getProgramInfoLog(p));
  const u={},k=gl.getProgramParameter(p,gl.ACTIVE_UNIFORMS);for(let i=0;i<k;i++){const a=gl.getActiveUniform(p,i);u[a.name.replace('[0]','')]=gl.getUniformLocation(p,a.name)}return{p,u}}
 rt(w,h){const gl=this.gl,t=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,t);gl.texStorage2D(gl.TEXTURE_2D,1,gl.RGBA16F,w,h);for(const k of[gl.TEXTURE_MIN_FILTER,gl.TEXTURE_MAG_FILTER])gl.texParameteri(gl.TEXTURE_2D,k,gl.LINEAR);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);const f=gl.createFramebuffer();gl.bindFramebuffer(gl.FRAMEBUFFER,f);gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,gl.TEXTURE_2D,t,0);return{t,f,w,h}}
 msrt(w,h,s){const gl=this.gl;const c=this.rt(w,h),v=this.rt(w,h);const f=gl.createFramebuffer();gl.bindFramebuffer(gl.FRAMEBUFFER,f);const rb=(fmt,at)=>{const r=gl.createRenderbuffer();gl.bindRenderbuffer(gl.RENDERBUFFER,r);if(s)gl.renderbufferStorageMultisample(gl.RENDERBUFFER,s,fmt,w,h);else gl.renderbufferStorage(gl.RENDERBUFFER,fmt,w,h);gl.framebufferRenderbuffer(gl.FRAMEBUFFER,at,gl.RENDERBUFFER,r)};
  rb(gl.RGBA16F,gl.COLOR_ATTACHMENT0);rb(gl.RGBA16F,gl.COLOR_ATTACHMENT1);rb(gl.DEPTH_COMPONENT24,gl.DEPTH_ATTACHMENT);gl.drawBuffers([gl.COLOR_ATTACHMENT0,gl.COLOR_ATTACHMENT1]);if(gl.checkFramebufferStatus(gl.FRAMEBUFFER)!==gl.FRAMEBUFFER_COMPLETE)throw new Error('fbo');return{f,c,v,w,h}}
 resolve(r){const gl=this.gl;for(const[i,t]of[[0,r.c],[1,r.v]]){gl.bindFramebuffer(gl.READ_FRAMEBUFFER,r.f);gl.readBuffer(gl.COLOR_ATTACHMENT0+i);gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER,t.f);gl.blitFramebuffer(0,0,r.w,r.h,0,0,r.w,r.h,gl.COLOR_BUFFER_BIT,gl.NEAREST)}}
 mesh(v,n){const gl=this.gl,vao=gl.createVertexArray();gl.bindVertexArray(vao);const b=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,b);gl.bufferData(gl.ARRAY_BUFFER,v.buf,gl.STATIC_DRAW);attr(gl);
  const ib=gl.createBuffer(),q=n/4,ix=new Uint32Array(q*6);for(let i=0;i<q;i++)ix.set([i*4,i*4+1,i*4+2,i*4,i*4+2,i*4+3],i*6);gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,ib);gl.bufferData(gl.ELEMENT_ARRAY_BUFFER,ix,gl.STATIC_DRAW);gl.bindVertexArray(null);return{vao,n:q*6,b,ib}}
 instances(list){const gl=this.gl,g=this.cube;const N=list.length,A=new Float32Array(N*16);list.forEach((o,i)=>A.set([...o.a,...o.b,...o.c,(o.m||0)/255,...o.r],i*16));const vao=gl.createVertexArray();gl.bindVertexArray(vao);gl.bindBuffer(gl.ARRAY_BUFFER,g.b);attr(gl);gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,g.ib);const b=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,b);gl.bufferData(gl.ARRAY_BUFFER,A,gl.STATIC_DRAW);for(let k=0;k<4;k++){gl.enableVertexAttribArray(5+k);gl.vertexAttribPointer(5+k,4,gl.FLOAT,false,64,k*16);gl.vertexAttribDivisor(5+k,1)}gl.bindVertexArray(null);return{vao,n:g.n,inst:N}}
 q(name,dst,tex,un={}){const gl=this.gl,p=this.p[name];gl.bindFramebuffer(gl.FRAMEBUFFER,dst?dst.f:null);gl.viewport(0,0,dst?dst.w:this.W,dst?dst.h:this.H);gl.useProgram(p.p);let i=0;for(const k in tex){gl.activeTexture(gl.TEXTURE0+i);gl.bindTexture(gl.TEXTURE_2D,tex[k]);gl.uniform1i(p.u[k],i++)}for(const k in un){const v=un[k];if(v.length===4)gl.uniform4fv(p.u[k],v);else gl.uniform3fv(p.u[k],v)}gl.bindVertexArray(this.vaoQ);gl.disable(gl.DEPTH_TEST);gl.disable(gl.CULL_FACE);gl.drawArrays(gl.TRIANGLES,0,3)}
 collect(S){const L=[];S.root.updateMatrixWorld(true);S.root.traverseVisible(o=>{if(o.d)L.push(o)});return L}
 pose(S,t){S.update(t);const c=S.cam;const cam=this._cam||(this._cam=new T.PerspectiveCamera());cam.fov=c.fov;cam.aspect=this.W/this.H;cam.near=c.near||.05;cam.far=950;cam.position.set(...c.pos);cam.up.set(0,1,0);cam.lookAt(...c.at);if(c.roll)cam.rotateZ(c.roll);cam.updateProjectionMatrix();cam.updateMatrixWorld(true);
  if(S.camNode){S.camNode.position.copy(cam.position);S.camNode.quaternion.copy(cam.quaternion)}
  const L=this.collect(S);const vp=new T.Matrix4().multiplyMatrices(cam.projectionMatrix,cam.matrixWorldInverse);return{L,vp,pos:cam.position.clone(),ivp:vp.clone().invert(),cam}}
 render(S,t,o={}){const gl=this.gl,dt=(S.shutter||1)/60;if(o.shot!=null)S.shot=o.shot;else if(S.shotAt)S.shot=S.shotAt(t);const A=this.pose(S,t-dt);const pm=new Map();for(const x of A.L)pm.set(x,{m:x.matrixWorld.clone(),P:x.d.P?x.d.P.slice():null});const B=this.pose(S,t);const E=S.env;const sun=new T.Vector3(...E.sun).normalize();
  // shadow
  const R=E.shR||24,f=E.shAt||S.cam.at,sc=new T.OrthographicCamera(-R,R,R,-R,1,E.shFar||160);sc.position.set(f[0]+sun.x*80,f[1]+sun.y*80,f[2]+sun.z*80);sc.up.set(0,1,.001);sc.lookAt(f[0],f[1],f[2]);sc.updateMatrixWorld();const tex=2*R/this.opt.shadow;{const v=new T.Vector3(0,0,0).applyMatrix4(sc.matrixWorldInverse);sc.position.add(new T.Vector3((v.x-Math.round(v.x/tex)*tex),(v.y-Math.round(v.y/tex)*tex),0).applyQuaternion(sc.quaternion));sc.updateMatrixWorld()}
  const shm=new T.Matrix4().multiplyMatrices(sc.projectionMatrix,sc.matrixWorldInverse);
  gl.bindFramebuffer(gl.FRAMEBUFFER,this.shF);gl.viewport(0,0,this.opt.shadow,this.opt.shadow);gl.enable(gl.DEPTH_TEST);gl.depthMask(true);gl.clear(gl.DEPTH_BUFFER_BIT);gl.enable(gl.CULL_FACE);gl.cullFace(gl.BACK);gl.enable(gl.POLYGON_OFFSET_FILL);gl.polygonOffset(1.5,2);
  const seen=(x,fr)=>{const m=x.d.mesh;if(!m.c||m.r>150)return true;return fr.intersectsSphere(new T.Sphere(m.c.clone(),m.r).applyMatrix4(x.matrixWorld))};this.seen=seen;const shf=new T.Frustum().setFromProjectionMatrix(shm);
  for(const x of B.L){if(x.d.noShadow||!seen(x,shf))continue;const p=x.d.mesh.inst?this.p.si:this.p.sm;gl.useProgram(p.p);gl.uniformMatrix4fv(p.u.uShM,false,shm.elements);gl.uniformMatrix4fv(p.u.uM,false,x.matrixWorld.elements);if(x.d.mesh.inst){gl.uniform4fv(p.u.uP,x.d.P);gl.uniform4fv(p.u.uS,x.d.S||[1,1,1,1]);gl.uniform4fv(p.u.uBox,x.d.box||[1,1,1,1])}this.draw(x.d.mesh,x.d.mesh.rg&&sun.clone().transformDirection(x.matrixWorld.clone().invert()),1)}
  gl.disable(gl.POLYGON_OFFSET_FILL);
  if(S.reflY!=null&&!o.noRefl){const m=new T.Matrix4().makeScale(1,-1,1).setPosition(0,2*S.reflY,0);const b2={L:B.L.filter(x=>!x.d.water),vp:B.vp.clone().multiply(m),pos:B.pos.clone().applyMatrix4(m),mir:m};b2.ivp=null;this.scene(S,b2,b2,pm,shm,this.refl,t,sun,S.reflY+.02,true);this.resolve(this.refl)}
  this.scene(S,B,A,pm,shm,this.main,t,sun,-1e4,false);this.resolve(this.main);
  // post
  const W=this.W,H=this.H,ex=E.post||{};let src=this.main.c;const TS=this.TS,px=[W,H,W,H];
  if(ex.mb!==0){this.q('tile',this.tA,{A:this.main.v.t},{u:px,w:[1,0,TS,0]});this.q('tile',this.tB,{A:this.tA.t},{u:[this.tA.w,H,W,H],w:[0,1,TS,0]});this.q('nei',this.tC,{A:this.tB.t},{u:px});this.q('mb',this.mbT,{A:src.t,B:this.main.v.t,C:this.tC.t},{u:px,w:[ex.mb||1,TS*2.6,this.opt.mbN,0]});src=this.mbT}
  const df=S.cam.dof;if(df)this.q('dof',this.dofT,{A:src.t},{u:px,w:[df[0],df[1],df[2]||.04,W*(df[3]||.016)]});
  let s=src;for(let i=0;i<7;i++){this.q('dn',this.bl[i],{A:s.t},{w:[i===0?(ex.th||1.1):0,0,0,0]});s=this.bl[i]}
  let up=this.bl[6];for(let i=5;i>=0;i--){this.q('up',this.bu[i],{A:up.t,B:this.bl[i].t},{w:[i<2?.55:.8,0,0,0]});up=this.bu[i]}
  let rk=[0,0,0,1];const sp=sun.clone().multiplyScalar(500).add(B.pos).applyMatrix4(B.vp);S.lastVP=B.vp;const front=new T.Vector3(0,0,-1).applyQuaternion(B.cam.quaternion).dot(sun);
  if(ex.rays&&front>.05){const k=ex.rays*ss(.05,.5,front);this.q('ray',this.rayT,{A:src.t},{w:[sp.x*.5+.5,sp.y*.5+.5,0,0]});rk=[k,k*.9,k*.75,1]}
  const ao=ex.ao==null?.75:ex.ao;if(ao)this.q('ao',this.aoT,{A:this.main.c.t},{u:px,w:[ex.aoR||.32,1.15,0,0]});
  const fl=S.fade||[0,0,0,0];this.q('fin',o.to||this.ldr||null,{A:src.t,B:up.t,C:rk[0]?this.rayT.t:this.black,D:ao?this.aoT.t:this.black,E:o.to?this.black:this.over,F:df?this.dofT.t:this.black},{uDof:df?[df[0],df[1],df[2]||.04,1]:[0,0,0,0],u:[W,H,ex.vig==null?.42:ex.vig,(t*60%97)],w:[ex.bloom==null?.09:ex.bloom,ex.exp||1,ex.sat||1.12,ex.ca==null?.012:ex.ca],x:[rk[0],rk[1],rk[2],ao?ao:0],y:fl,uLift:ex.lift||[0,0,0],uGain:ex.gain||[1,1,1]});
  if(this.ldr&&!o.to)this.q('aa',null,{A:this.ldr.t},{u:px});
 }
 draw(m,e,dir){const gl=this.gl;gl.bindVertexArray(m.vao);if(m.rg&&e){// only the sides that look at the eye (or the sun)
  let a=-1,c=0;const go=()=>{if(c)gl.drawElements(gl.TRIANGLES,c,gl.UNSIGNED_INT,a*4)};for(const r of m.rg){const v=(r.ax===0?e.x:r.ax===1?e.y:e.z)*r.sg,on=dir?v>0:v>r.e-1e-4;if(on){if(c&&a+c===r.a)c+=r.c;else{go();a=r.a;c=r.c}}}go()}
  else if(m.inst)gl.drawElementsInstanced(gl.TRIANGLES,m.n,gl.UNSIGNED_INT,0,m.inst);else gl.drawElements(gl.TRIANGLES,m.n,gl.UNSIGNED_INT,0)}
 scene(S,B,A,pm,shm,dst,t,sun,clip,mir){const gl=this.gl,E=S.env;gl.bindFramebuffer(gl.FRAMEBUFFER,dst.f);gl.viewport(0,0,dst.w,dst.h);gl.clearBufferfv(gl.COLOR,0,[0,0,0,0]);gl.clearBufferfv(gl.COLOR,1,[0,0,0,1]);gl.depthMask(true);gl.clearBufferfv(gl.DEPTH,0,[1]);
  const lc=x=>typeof x==='string'?lin(hex(x)):x;const com=p=>{const u=p.u;gl.uniform3fv(u.uSkyT,lc(E.skyT));gl.uniform3fv(u.uSkyM,lc(E.skyM));gl.uniform3fv(u.uSkyH,lc(E.skyH));gl.uniform3fv(u.uSun,sun.toArray());gl.uniform3fv(u.uSunC,lc(E.sunC).map(v=>v*(E.sunI==null?3:E.sunI)));gl.uniform3fv(u.uSunGlow,lc(E.glowC||E.sunC).map(v=>v*(E.glowI||0)));gl.uniform4fv(u.uSkyP,[E.stars||0,E.sunSize||0,E.moon?1:0,E.horP||1]);gl.uniform1f(u.uTime,t);gl.uniform3fv(u.uCam,B.pos.toArray());gl.uniformMatrix4fv(u.uVPp,false,A.vp.elements)};
  gl.frontFace(mir?gl.CW:gl.CCW);
  if(!mir){const p=this.p.sky;gl.useProgram(p.p);com(p);gl.uniformMatrix4fv(p.u.uIVP,false,B.ivp.elements);gl.uniform3fv(p.u.uSunDisc,lc(E.discC||E.sunC).map(v=>v*(E.discI||3)));gl.disable(gl.DEPTH_TEST);gl.bindVertexArray(this.vaoQ);gl.disable(gl.CULL_FACE);gl.drawArrays(gl.TRIANGLES,0,3)}
  const vf=new T.Frustum().setFromProjectionMatrix(B.vp);gl.enable(gl.DEPTH_TEST);gl.enable(gl.CULL_FACE);gl.cullFace(gl.BACK);
  const near=new Map();for(const x of B.L){const c=x.d.mesh.c;const v=(c?c.clone():new T.Vector3()).applyMatrix4(x.matrixWorld);near.set(x,v.distanceTo(B.pos)-(c?x.d.mesh.r*.6*x.matrixWorld.getMaxScaleOnAxis():0)+(x.d.water?1e4:0))}const Ls=B.L.filter(x=>this.seen(x,vf)).sort((a,b)=>near.get(a)-near.get(b));
  for(const kind of['m','i']){const p=this.p[kind],u=p.u;gl.useProgram(p.p);com(p);gl.uniformMatrix4fv(u.uVP,false,B.vp.elements);gl.uniformMatrix4fv(u.uShM,false,shm.elements);gl.uniform3fv(u.uAmbT,lc(E.ambT).map(v=>v*(E.ambI==null?1:E.ambI)));gl.uniform3fv(u.uAmbB,lc(E.ambB).map(v=>v*(E.ambI==null?1:E.ambI)));gl.uniform3fv(u.uLampC,lc(E.lampC||'#ffb060'));gl.uniform1f(u.uLampK,E.lamp==null?1:E.lamp);gl.uniform4fv(u.uFog,E.fog||[.01,1.5,1,0]);gl.uniform1f(u.uClipY,clip);gl.uniform4fv(u.uGrey,E.grey||[0,1,0,0]);gl.uniform1f(u.uGloss,E.gloss==null?.35:E.gloss);gl.uniform1f(u.uShK,(E.shSoft||.05)/(E.shR||24)*.5);gl.uniform2fv(u.uRes,[dst.w,dst.h]);
   const PL=(E.lights||[]).slice(0,6);gl.uniform1i(u.uNL,PL.length);if(PL.length){gl.uniform4fv(u.uPL,PL.flatMap(l=>[...l.p,l.r]));gl.uniform3fv(u.uPC,PL.flatMap(l=>lc(l.c).map(v=>v*l.i)))}
   gl.activeTexture(gl.TEXTURE0);gl.bindTexture(gl.TEXTURE_2D,this.shT);gl.uniform1i(u.uSh,0);gl.activeTexture(gl.TEXTURE2);gl.bindTexture(gl.TEXTURE_2D,S.reflY!=null&&!mir?this.refl.c.t:this.black);gl.uniform1i(u.uRefl,2);gl.uniform1i(u.uTex,1);gl.activeTexture(gl.TEXTURE1);
   for(const x of Ls){const d=x.d;if(!!d.mesh.inst!==(kind==='i'))continue;const pv=pm.get(x)||{m:x.matrixWorld,P:d.P};gl.uniformMatrix4fv(u.uM,false,x.matrixWorld.elements);gl.uniformMatrix4fv(u.uMp,false,pv.m.elements);gl.uniform1f(u.uPix,d.pix||16);gl.uniform1f(u.uEmis,d.emis==null?1:d.emis);gl.uniform3fv(u.uTint,d.tint||[1,1,1]);gl.uniform4fv(u.uGrey,d.noGrey?[0,1,0,0]:(E.grey||[0,1,0,0]));gl.uniform3fv(u.uFlash,d.flash||[0,0,0]);
    if(d.tex)gl.bindTexture(gl.TEXTURE_2D,d.tex);if(d.mesh.inst){gl.uniform4fv(u.uP,d.P);gl.uniform4fv(u.uPp,pv.P||d.P);gl.uniform4fv(u.uS,d.S||[1,1,1,1]);gl.uniform4fv(u.uBox,d.box||[1,1,1,1])}
    if(d.two)gl.disable(gl.CULL_FACE);this.draw(d.mesh,d.mesh.rg&&B.pos.clone().applyMatrix4(x.matrixWorld.clone().invert()));if(d.two)gl.enable(gl.CULL_FACE)}}
  gl.frontFace(gl.CCW)}
}
const STR=40;function attr(gl){const f=gl.FLOAT,u=gl.UNSIGNED_BYTE;[[0,3,f,false,0],[1,3,f,false,12],[2,2,f,false,24],[3,4,u,true,32],[4,4,u,true,36]].forEach(([i,n,t,z,o])=>{gl.enableVertexAttribArray(i);gl.vertexAttribPointer(i,n,t,z,STR,o)})}
export class Geo{constructor(cap=4096){this.cap=cap;this.n=0;this.buf=new ArrayBuffer(cap*STR);this.f=new Float32Array(this.buf);this.u=new Uint8Array(this.buf)}
 v(px,py,pz,nx,ny,nz,u,v,c,m,ao=1,gl=0,r=0,e=1){if(this.n>=this.cap){this.cap*=2;const b=new ArrayBuffer(this.cap*STR);new Uint8Array(b).set(this.u);this.buf=b;this.f=new Float32Array(b);this.u=new Uint8Array(b)}const i=this.n*10,j=this.n*STR;const f=this.f,k=this.u;f[i]=px;f[i+1]=py;f[i+2]=pz;f[i+3]=nx;f[i+4]=ny;f[i+5]=nz;f[i+6]=u;f[i+7]=v;k[j+32]=clamp(c[0])*255;k[j+33]=clamp(c[1])*255;k[j+34]=clamp(c[2])*255;k[j+35]=m;k[j+36]=clamp(ao)*255;k[j+37]=clamp(gl)*255;k[j+38]=r*255;k[j+39]=e*255;this.n++}
 done(R){const m=R.mesh({buf:new Uint8Array(this.buf,0,this.n*STR)},this.n);const a=[1e9,1e9,1e9],b=[-1e9,-1e9,-1e9];for(let i=0;i<this.n;i++)for(let k=0;k<3;k++){const v=this.f[i*10+k];if(v<a[k])a[k]=v;if(v>b[k])b[k]=v}m.c=new T.Vector3((a[0]+b[0])/2,(a[1]+b[1])/2,(a[2]+b[2])/2);m.r=Math.hypot(b[0]-a[0],b[1]-a[1],b[2]-a[2])/2;return m}}
const F6=[[1,0,0],[-1,0,0],[0,1,0],[0,-1,0],[0,0,1],[0,0,-1]];
const FC=[[[1,0,1],[1,0,0],[1,1,0],[1,1,1]],[[0,0,0],[0,0,1],[0,1,1],[0,1,0]],[[0,1,1],[1,1,1],[1,1,0],[0,1,0]],[[0,0,0],[1,0,0],[1,0,1],[0,0,1]],[[0,0,1],[1,0,1],[1,1,1],[0,1,1]],[[1,0,0],[0,0,0],[0,1,0],[1,1,0]]];
function boxGeo(R){const g=new Geo(24);F6.forEach((n,i)=>FC[i].forEach((c,k)=>g.v(c[0]-.5,c[1]-.5,c[2]-.5,...n,[0,1,1,0][k],[0,0,1,1][k],[1,1,1],0,n[1]<0?.7:1,0,0,1)));return g.done(R)}
// Boxes: free-size painted boxes in one mesh. c = '#hex' or [front/side, top] ; m = material
export class Boxes{constructor(){this.g=new Geo(1024);this.r=rng(7)}
 add(x,y,z,w,h,d,c,m=0,o={}){const col=typeof c==='string'?hex(c):c;const top=o.top?hex(o.top):null;const r=this.r();const g=this.g;const aoB=o.aoB==null?.78:o.aoB;F6.forEach((n,i)=>{if(o.skip&&o.skip.includes(i))return;FC[i].forEach((k,j)=>{const px=x+(k[0]-.5)*w,py=y+k[1]*h,pz=z+(k[2]-.5)*d;const uu=n[0]?pz*(n[0]>0?-1:1):px*(n[2]<0?-1:1),vv=n[1]?pz:py;let f=(i===2&&top)?top:col;if(o.grad&&k[1]<.5)f=f.map(v=>v*o.grad);const L=o.local?[(k[0]-.5)*w+.5,(k[1])*h,(k[2]-.5)*d+.5]:null;g.v(px,py,pz,...n,o.uv?[0,1,1,0][j]:(L?(n[0]?L[2]:L[0]):uu),o.uv?[1,1,0,0][j]:(L?(n[1]?L[2]:L[1]):vv),f,m,(k[1]<.5?aoB:1)*(n[1]<0?.8:1),o.glow||0,r,o.edge||0)})});return this}
 obj(R,x={}){const o=new T.Object3D();o.d=Object.assign({mesh:this.g.done(R)},x);return o}}
// Vox: block world with smooth corner shading and spreading lamp light. types: {name:{c|top,side,bot, m|mt, l}}
export class Vox{constructor(nx,ny,nz,types){Object.assign(this,{nx,ny,nz});this.a=new Uint8Array(nx*ny*nz);this.tn=['air'];this.t=[null];this.id={air:0};for(const k in types)this.type(k,types[k])}
 type(k,o){this.id[k]=this.t.length;const c=x=>x?(Array.isArray(x)?x:hex(x)):null;this.t.push({top:c(o.top||o.c),side:c(o.side||o.c),bot:c(o.bot||o.side||o.c),m:o.m||0,mt:o.mt==null?(o.m||0):o.mt,l:o.l||0,v:o.v==null?.08:o.v,soft:o.soft||0})}
 i(x,y,z){return x+this.nx*(z+this.nz*y)}
 in(x,y,z){return x>=0&&y>=0&&z>=0&&x<this.nx&&y<this.ny&&z<this.nz}
 set(x,y,z,k){x|=0;y|=0;z|=0;if(this.in(x,y,z))this.a[this.i(x,y,z)]=typeof k==='number'?k:this.id[k];return this}
 get(x,y,z){return this.in(x,y,z)?this.a[this.i(x,y,z)]:0}
 box(x,y,z,w,h,d,k){for(let j=y;j<y+h;j++)for(let q=z;q<z+d;q++)for(let i=x;i<x+w;i++)this.set(i,j,q,k);return this}
 light(){const L=this.L=new Uint8Array(this.a.length);let q=[];for(let i=0;i<this.a.length;i++){const t=this.t[this.a[i]];if(t&&t.l){L[i]=t.l;q.push(i)}}const sx=1,sz=this.nx,sy=this.nx*this.nz;while(q.length){const nq=[];for(const i of q){const l=L[i];if(l<2)continue;const x=i%sz,z=((i/sz)|0)%this.nz,y=(i/sy)|0;const tr=(j,ok)=>{if(!ok)return;const t=this.t[this.a[j]];if(t&&!t.l&&!t.soft)return;if(L[j]<l-1){L[j]=l-1;nq.push(j)}};tr(i-1,x>0);tr(i+1,x<this.nx-1);tr(i-sz,z>0);tr(i+sz,z<this.nz-1);tr(i-sy,y>0);tr(i+sy,y<this.ny-1)}q=nq}}
 obj(R,o={}){this.light();const g=new Geo(65536),s=o.scale||1,[ox,oy,oz]=o.at||[0,0,0];const a=this.a,open=(x,y,z)=>{if(!this.in(x,y,z))return true;const t=this.t[a[this.i(x,y,z)]];return!t};const Lg=(x,y,z)=>this.in(x,y,z)?this.L[this.i(x,y,z)]/15:0;
  for(let y=0;y<this.ny;y++)for(let z=0;z<this.nz;z++)for(let x=0;x<this.nx;x++){const id=a[this.i(x,y,z)];if(!id)continue;const t=this.t[id];const h=hash2(x*1.3+y*7.7,z*2.1+y*3.3,id);const vr=1+(h-.5)*2*t.v;
   for(let f=0;f<6;f++){const n=F6[f];const X=x+n[0],Y=y+n[1],Z=z+n[2];if(!open(X,Y,Z))continue;if(o.noBottom&&f===3)continue;const base=(f===2?t.top:f===3?t.bot:t.side).map(c=>c*vr);const m=f===2?t.mt:t.m;const ao=[],gw=[];
    for(const k of FC[f]){const d=k.map((q,i)=>n[i]?0:(q?1:-1));const ax=[0,1,2].filter(i=>!n[i]);const e1=[0,0,0],e2=[0,0,0];e1[ax[0]]=d[ax[0]];e2[ax[1]]=d[ax[1]];const A=!open(X+e1[0],Y+e1[1],Z+e1[2]),B=!open(X+e2[0],Y+e2[1],Z+e2[2]),C=!open(X+d[0],Y+d[1],Z+d[2]);ao.push(1-(A&&B?3:A+B+C)*.2);
     gw.push((Lg(X,Y,Z)+Lg(X+e1[0],Y+e1[1],Z+e1[2])+Lg(X+e2[0],Y+e2[1],Z+e2[2])+(A&&B?0:Lg(X+d[0],Y+d[1],Z+d[2])))/4)}
    const ord=ao[0]+ao[2]>=ao[1]+ao[3]?[0,1,2,3]:[1,2,3,0];
    for(const j of ord){const k=FC[f][j];const u=n[0]?(z+k[2])*(n[0]>0?-1:1):(x+k[0])*(n[2]<0?-1:1),v=n[1]?(z+k[2]):(y+k[1]);g.v(ox+(x+k[0])*s,oy+(y+k[1])*s,oz+(z+k[2])*s,...n,u,v,base,m,ao[j],gw[j],h,1)}}}
  const O=new T.Object3D();O.d=Object.assign({mesh:g.done(R),pix:o.pix||16},o.d||{});return O}}
// word in cubes: bright front, darker outline and depth
export function wordCubes(R,str,o={}){const H=o.rows||26,font=o.font||'Baloo2';const cv=new OffscreenCanvas(1400,220),x=cv.getContext('2d',{willReadFrequently:true});const S=4;x.font=`${o.weight||800} ${H*S}px "${font}"`;x.textBaseline='alphabetic';x.fillStyle='#fff';x.fillText(str,20,150);const w=Math.ceil(x.measureText(str).width)+44;const im=x.getImageData(0,0,Math.min(1400,w),220).data,iw=Math.min(1400,w);
 const gw=Math.ceil(iw/S),gh=55,G=new Uint8Array(gw*gh);let x0=1e9,x1=-1,y0=1e9,y1=-1;for(let j=0;j<gh;j++)for(let i=0;i<gw;i++){let s=0;for(let b=0;b<S;b++)for(let a=0;a<S;a++){const X=i*S+a;if(X<iw)s+=im[((j*S+b)*iw+X)*4+3]}if(s/(S*S*255)>(o.thr||.45)){G[j*gw+i]=1;x0=Math.min(x0,i);x1=Math.max(x1,i);y0=Math.min(y0,j);y1=Math.max(y1,j)}}
 const g=(i,j)=>i>=0&&j>=0&&i<gw&&j<gh&&G[j*gw+i];const W=x1-x0+1,Hh=y1-y0+1,u=(o.height||2)/Hh;const r=rng(o.seed||5),L=[];const c1=hex(o.c1||'#fff4d0'),c2=hex(o.c2||o.c1||'#ffd27a'),co=hex(o.out||'#7a1d2a'),sp=o.spread||9;const from=o.from||[0,0,1];
 const put=(i,j,k,c,m)=>{const px=(i-x0-(W-1)/2)*u,py=((y1-j)-(Hh-1)/2)*u;const q=()=>(r()-.5)*2;const v=1+(r()-.5)*.12;L.push({a:[px,py,k*u,u*1.002],b:[px*.9+q()*sp*.55+from[0]*sp,q()*sp*.45+sp*.35+from[1]*sp,q()*sp*.3+from[2]*sp,0],c:c.map(z=>clamp(z*v)),m,r:[r(),r(),r(),clamp((i-x0)/W*.75+r()*.25)]})};
 for(let j=y0-1;j<=y1+1;j++)for(let i=x0-1;i<=x1+1;i++){if(g(i,j)){const k=(j-y0)/Hh;put(i,j,1,c1.map((v,z)=>lerp(v,c2[z],k)),o.m==null?0:o.m)}let nb=0;for(let b=-1;b<=1;b++)for(let a=-1;a<=1;a++)nb+=g(i+a,j+b)?1:0;if(nb){const edge=!g(i,j)||nb<9;if(edge){put(i,j,0,co,0);if(o.deep!==0)put(i,j,-1,co.map(v=>v*.72),0)}}}
 const O=new T.Object3D();O.d={mesh:R.instances(L),P:[0,-1,0,0],S:[o.inDur||.3,o.outDur||.42,o.sp2||4,o.grav==null?3:o.grav],pix:6};O.w=W*u;O.h=Hh*u;O.count=L.length;
 O.at=(t,tin,tout)=>{O.visible=t>tin-.02&&(tout==null||t<tout+O.d.S[1]+.05);O.d.P=[t-tin,tout==null?-1:t-tout,t,0]};return O}
// cube wall that fills the screen: closes at tc, opens at to
export function cubeWall(R,cols,o={}){const nx=o.nx||11,ny=o.ny||20,L=[],r=rng(o.seed||9),C=cols.map(hex);const dz=-3.2;const fovH=2*Math.tan((o.fov||60)*Math.PI/360)*3.2,s=fovH/(ny-1.5);for(let j=0;j<ny;j++)for(let i=0;i<nx;i++){const x=(i-(nx-1)/2)*s,y=(j-(ny-1)/2)*s;const a=Math.atan2(y,x)+(r()-.5)*.6,q=3+r()*5;const d=clamp(1-Math.hypot(x/(nx*s),y/(ny*s))*1.6+(r()-.5)*.35);L.push({a:[x,y,dz,s*1.03],b:[Math.cos(a)*q,Math.sin(a)*q,-3+r()*7,0],c:C[(r()*C.length)|0].map(v=>v*(.94+r()*.1)),m:o.m==null?0:o.m,r:[r(),r(),r(),d]})}
 const O=new T.Object3D();O.d={mesh:R.instances(L),P:[0,-1,0,0],S:[o.inD||.30,o.outD||.55,7,1.5],noShadow:true,pix:16,emis:1};O.at=(t,tc,to)=>{const on=t>tc-O.d.S[0]&&t<to+O.d.S[1];O.visible=on;O.d.P=[t-(tc-O.d.S[0]),t-to,t,0]};return O}
export function drift(R,n,o){const r=rng(o.seed||3),b=o.box,C=o.cols.map(hex),L=[];for(let i=0;i<n;i++)L.push({a:[(r()-.5)*b[0],(r()-.5)*b[1],(r()-.5)*b[2],o.size[0]+r()*(o.size[1]-o.size[0])],b:[o.v[0]*(.6+r()*.8),o.v[1]*(.6+r()*.8),o.v[2]*(.6+r()*.8),o.sway||.4],c:C[(r()*C.length)|0],m:o.m||0,r:[r(),r(),r(),0]});const O=new T.Object3D();O.d={mesh:R.instances(L),P:[1,0,0,2],S:[1,1,1,1],box:[...b,0],noShadow:!o.shadow,emis:o.emis==null?1:o.emis};O.at=(t,k=1)=>{O.visible=k>0;O.d.P=[k,0,t,2]};return O}
// shatter/assemble of any list of cubes [{p:[x,y,z],s,c:'#',m}]
export function cubes(R,list,o={}){const r=rng(o.seed||4),sp=o.spread||10;const L=list.map(q=>({a:[...q.p,q.s],b:q.b?[...q.b,0]:[(r()-.5)*sp,(o.up||.6)*sp*(.4+r()),(r()-.5)*sp,0],c:typeof q.c==='string'?hex(q.c).map(v=>v*(.92+r()*.16)):q.c,m:q.m||0,r:[r(),r(),r(),q.d==null?r():clamp(q.d)]}));const O=new T.Object3D();O.d={mesh:R.instances(L),P:[0,-1,0,0],S:[o.inDur||1,o.outDur||.8,o.sp2||6,o.grav==null?6:o.grav],pix:o.pix||16};O.at=(t,a,b)=>{O.visible=t>a-.01&&(b==null||t<b+O.d.S[1]);O.d.P=[t-a,b==null?-1:t-b,t,0]};return O}
