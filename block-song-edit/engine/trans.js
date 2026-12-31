// trans.js : scene changes that can be SEEN. Both worlds are rendered (A = leaving, B = coming) and one shader joins them.
// kinds: 1 word window, 2 block flip, 3 falling columns, 4 water, 5 pixel heart, 6 screen as a turning block, 7 pixels grow, 8 gold cubes burn outwards
import {lerp,clamp} from './mc.js';
const FS=`#version 300 es
precision highp float;precision highp int;in vec2 vP;out vec4 o;uniform sampler2D A,B,C,E;uniform vec4 u,w,x,y;
float h(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
float ss(float a,float b,float v){return smoothstep(a,b,v);}
float eio(float k){k=clamp(k,0.,1.);return k<.5?4.*k*k*k:1.-pow(-2.*k+2.,3.)/2.;}
vec3 a(vec2 p){return texture(A,clamp(p,0.,1.)).rgb;}vec3 b(vec2 p){return texture(B,clamp(p,0.,1.)).rgb;}
float heart(vec2 p){float x=abs(p.x);return length(vec2(x*1.08,p.y+.04-.80*x*(1.-.10*x)));}
vec3 bev(vec2 f,vec3 c){float e=min(min(f.x,f.y),min(1.-f.x,1.-f.y));c*=mix(.72,1.,ss(.0,.10,e));c*=1.+.22*ss(.10,.0,1.-f.y)-.0;return c;}
vec3 at(vec2 uv,float k){float asp=u.y/u.x;int m=int(u.z);
 if(m==1){ // the next world is seen inside the letters, the letters grow until they are the frame
  float g=pow(ss(0.,1.,k),1.7);float ww=x.y*pow(x.z,g);vec2 an=y.xy;vec2 c=(uv-vec2(.5))*vec2(1.,asp);vec2 P0=vec2(w.z-.5,(w.w-.5)*asp)+(an-.5)*vec2(x.y,x.y*x.x);vec2 P=mix(P0,vec2(0.),ss(0.,.75,k));vec2 q=an+(c-P)/vec2(ww,ww*x.x);
  float in0=(q.x>0.&&q.y>0.&&q.x<1.&&q.y<1.)?texture(C,vec2(q.x,1.-q.y)).r:0.;vec2 px=vec2(1.)/vec2(textureSize(C,0));float r=0.;for(int j=-1;j<=1;j++)for(int i=-1;i<=1;i++){vec2 z=q+px*1.0*vec2(i,j);if(z.x>0.&&z.y>0.&&z.x<1.&&z.y<1.)r=max(r,texture(C,vec2(z.x,1.-z.y)).r);}
  vec2 cell=fract(q/px);vec3 gold=bev(cell,vec3(1.,.80,.36))*(1.+.5*(1.-k));vec3 bk=a((uv-.5)*(1.-.10*g)+.5)*(1.-.35*g);
  if(in0>.5){float s=ss(.0,.22,k-.10*q.x);return mix(gold,b((uv-.5)*mix(1.25,1.,ss(0.,1.,k))+.5),s);}
  if(r>.5)return bev(cell,vec3(.78,.24,.30))*1.05;return bk;}
 if(m==2){ // every block turns over, from one side to the other
  vec2 n=vec2(9.,16.);vec2 id=floor(uv*n),f=fract(uv*n)-.5;float d=(id.x/n.x*.75+(1.-id.y/n.y)*.35+h(id)*.10)/1.2;float kk=clamp(k*2.1-d*1.1,0.,1.);kk=eio(kk);float an=kk*3.14159,c=cos(an);float q=f.x/max(abs(c),.001);float lift=sin(an);
  if(abs(q)>.5||lift*.04>.5-abs(f.y)){return mix(vec3(.10,.05,.09),x.xyz*.62,.75);}
  vec2 p=(id+vec2(q,f.y)+.5)/n;vec3 col=c>0.?a(p):b(p);col=mix(col,x.xyz*(.8+.3*h(id)),.55*lift);col*=1.-.45*lift*(q*sign(c)*.6+.5);float e=max(abs(q),abs(f.y));col+=x.xyz*.8*ss(.44,.5,e)*lift;return col;}
 if(m==3){ // columns of blocks drop in, each carries its strip of the next world
  float n=7.;float id=floor(uv.x*n),fx=fract(uv.x*n);float d=h(vec2(id,3.7))*.55+abs(id-3.)*.02;float kk=clamp((k-d*.62)/.42,0.,1.);float e=1.-pow(1.-kk,2.2);float bo=kk>.75?abs(sin((kk-.75)/.25*3.14159))*.016:0.;float o1=1.12-1.12*pow(kk,1.7)+bo;if(kk<=0.)o1=1.2;
  float th=1./(n*asp);if(uv.y>o1){vec3 c=b(vec2(uv.x,uv.y-min(o1,1.)*0.55));float l=1.-ss(0.,.05,min(fx,1.-fx))*1.;c+=x.xyz*l*.7*(1.-ss(.8,1.,k));return c;}
  float ny=(o1-uv.y)/th;if(ny<2.&&kk<1.){vec2 cf=vec2(fx,fract(ny));return bev(cf,x.xyz*(.75+.4*h(vec2(id,floor(ny)))))*1.2;}
  vec3 c=a(uv);if(kk>0.&&kk<1.)c*=.80;return c;}
 if(m==4){ // the camera falls into the sea, then comes up somewhere else
  float cell=1./30.;vec2 g=vec2(floor(uv.x/cell)*cell,floor(uv.y*asp/cell)*cell/asp);float wv=.030*sin(g.x*9.+k*16.)+.022*sin(g.x*23.-k*23.)+.03*(h(vec2(g.x,1.))-.5);
  float lv=k<.5?mix(-.12,1.15,eio(k/.44)):mix(1.15,-.15,eio((k-.56)/.44));vec2 dis=vec2(sin(uv.y*26.+k*20.),cos(uv.x*20.+k*17.))*.010;
  float top=lv+wv;if(g.y>top){vec3 c=k<.5?a(uv):b(uv);if(g.y<top+cell*3./asp*h(g+floor(k*30.)))c=mix(c,vec3(.93,.98,1.),.85);return c;}
  vec3 deep=mix(vec3(.02,.10,.26),vec3(.10,.48,.70),ss(0.,1.,uv.y));vec3 s=k<.5?a(uv+dis):b(uv+dis);float mixk=k<.5?ss(.12,.42,k):1.-ss(.58,.88,k);vec3 c=mix(s*vec3(.55,.85,1.05),deep,.35+.6*mixk);
  float edge=(top-g.y)*asp/cell;if(edge<1.5)c=vec3(.95,.99,1.);else if(edge<3.5)c=mix(c,vec3(.75,.93,1.),.65);
  for(int l=0;l<3;l++){float z=14.+float(l)*9.;vec2 p=vec2(uv.x,uv.y*asp)*z;p.y-=k*(26.+float(l)*14.);vec2 i=floor(p),f=abs(fract(p)-.5);float r=h(i+float(l)*17.);if(r>.86){float si=.16+.28*h(i+3.);if(max(f.x,f.y)<si)c=mix(c,max(f.x,f.y)>si-.09?vec3(.9,.98,1.):vec3(.45,.80,.95),.75);}}
  return c;}
 if(m==5){ // a heart of pixels opens
  float cell=1./26.;vec2 p=vec2(uv.x-w.z,(uv.y-w.w)*asp);vec2 g=(floor(p/cell)+.5)*cell;vec2 f=fract(p/cell);float R=1.95*pow(k,2.3)+.24*ss(0.,.18,k)-.05*sin(ss(.16,.42,k)*3.14159);float d=heart(g)+(h(floor(p/cell))-.5)*.02;
  if(d<R-cell*1.6)return b((uv-.5)*mix(1.18,1.,ss(0.,1.,k))+.5);if(d<R)return bev(f,mix(vec3(1.,.93,.95),vec3(1.,.34,.50),step(R-cell*.8,d)))*1.12;return a((uv-.5)*(1.-.05*k)+.5)*(1.-.30*ss(0.,.6,k));}
 if(m==6){ // the screen is one side of a big block and the block turns
  float D=1.55,zo=.62*sin(k*3.14159),th=eio(k)*1.5708;vec3 ro=vec3(0.,0.,D+zo+.5),rd=normalize(vec3((uv.x-.5),(uv.y-.5)*asp,-D));float c=cos(th),s=sin(th);mat3 M=mat3(c,0.,-s,0.,1.,0.,s,0.,c);ro=ro*M;rd=rd*M;
  float t1=(.5-ro.z)/rd.z,t2=(-.5-ro.x)/rd.x;vec3 p1=ro+rd*t1,p2=ro+rd*t2;float H=.5*asp;bool h1=t1>0.&&abs(p1.x)<=.5&&abs(p1.y)<=H&&rd.z<0.,h2=t2>0.&&abs(p2.z)<=.5&&abs(p2.y)<=H&&rd.x>0.;
  vec2 q;vec3 col;float sh;if(h1){q=vec2(p1.x+.5,p1.y/asp+.5);col=a(q);sh=mix(1.,.45,ss(0.,1.2,th));}else if(h2){q=vec2(p2.z+.5,p2.y/asp+.5);col=b(q);sh=mix(.45,1.,ss(.3,1.5,th));}
  else{vec2 g=vec2(uv.x,uv.y*asp)*12.;g.x+=k*3.;vec3 bg=mix(x.xyz*.35,x.xyz*.9,uv.y);return bev(fract(g),bg*(.82+.36*h(floor(g))));}
  float e=min(min(q.x,1.-q.x),min(q.y,1.-q.y)*asp);float an=sin(k*3.14159);col*=sh;if(e<.022*an){vec2 g=vec2(q.x,q.y*asp)/.022;col=bev(fract(g),vec3(1.,.93,.80)*(.8+.3*h(floor(g))))*mix(.7,1.,sh);}return col;}
 if(m==7){ // pixels grow until the picture is a few blocks, then the next one comes out of them
  float z=1.-abs(k*2.-1.);float n=floor(mix(130.,7.,pow(ss(0.,1.,z),.55)));vec2 G=vec2(n,floor(n*asp));vec2 id=floor(uv*G),f=fract(uv*G);vec2 c=(id+.5)/G;float r=h(id)*.16-.08;vec3 col=(k+r<.5)?a(c):b(c);if(z<.04)return k<.5?a(uv):b(uv);col*=1.+(h(id+5.)-.5)*.30*z;col=mix(col,x.xyz,.10*z);return mix(col,bev(f,col),ss(.15,.6,z));}
 // 8: gold cubes burn outwards from one point
 float cell=1./20.;vec2 p=vec2(uv.x-w.z,(uv.y-w.w)*asp);vec2 id=floor(p/cell),f=fract(p/cell)-.5;float d=length((id+.5)*cell)+(h(id)-.5)*.34;float R=k*1.75-.18;float q=(R-d)/.30;if(q<=0.)return a(uv)*(1.+.25*ss(-.6,0.,q));if(q>=1.)return b(uv);
 float sz=.5*sin(q*3.14159*.5+.0);float si=q<.5?ss(0.,.5,q)*.5:.5*(1.-ss(.5,1.,q));vec3 under=q<.5?a(uv):b(uv);if(max(abs(f.x),abs(f.y))<si)return bev(f/(2.*si)+.5,mix(vec3(1.,.72,.22),vec3(1.,.96,.80),h(id+2.)))*1.25;return under*(q<.5?1.25:1.);}
void main(){vec2 uv=vP*.5+.5;vec3 c=vec3(0);float j=h(gl_FragCoord.xy);for(int i=0;i<6;i++)c+=at(uv,clamp(w.x-w.y*(float(i)+j)/6.,0.,1.));c/=6.;vec4 e=texture(E,vec2(uv.x,1.-uv.y));c=mix(c,e.rgb/max(e.a,.001),e.a);o=vec4(c,1.);}`;
const QVS=`#version 300 es
out vec2 vP;void main(){vec2 p=vec2((gl_VertexID<<1)&2,gl_VertexID&2);vP=p*2.-1.;gl_Position=vec4(vP,0.,1.);}`;
// word mask, same letter grid as wordCubes; returns {tex, asp, an} (an = a solid spot inside a letter)
export function wordMask(R,str,o={}){const H=o.rows||30,S=4,font=o.font||'Baloo2';const cv=new OffscreenCanvas(1400,220),x=cv.getContext('2d',{willReadFrequently:true});x.font=`800 ${H*S}px "${font}"`;x.fillStyle='#fff';x.fillText(str,20,150);const w=Math.min(1400,Math.ceil(x.measureText(str).width)+44),im=x.getImageData(0,0,w,220).data,gw=Math.ceil(w/S),gh=55,G=[];let x0=1e9,x1=-1,y0=1e9,y1=-1;for(let j=0;j<gh;j++)for(let i=0;i<gw;i++){let s=0;for(let b=0;b<S;b++)for(let a=0;a<S;a++){const X=i*S+a;if(X<w)s+=im[((j*S+b)*w+X)*4+3]}if(s/(S*S*255)>.45){G[j*gw+i]=1;x0=Math.min(x0,i);x1=Math.max(x1,i);y0=Math.min(y0,j);y1=Math.max(y1,j)}}
 const W=x1-x0+1,Hh=y1-y0+1,c2=new OffscreenCanvas(W,Hh),z=c2.getContext('2d');z.fillStyle='#000';z.fillRect(0,0,W,Hh);z.fillStyle='#fff';let best=0,an=[.5,.5];for(let j=0;j<Hh;j++)for(let i=0;i<W;i++)if(G[(j+y0)*gw+i+x0]){z.fillRect(i,j,1,1);let r=1;const ok=r=>{for(let b=-r;b<=r;b++)for(let a=-r;a<=r;a++)if(i+a<0||i+a>=W||!G[(j+b+y0)*gw+i+a+x0])return false;return true};while(ok(r))r++;const sc=r-Math.abs(i/W-.5)*1.5;if(sc>best){best=sc;an=[(i+.5)/W,1-(j+.5)/Hh]}}
 return{tex:R.tex(c2,true),asp:Hh/W,an}}
export class Changes{constructor(R){this.R=R;R.p.tr=R.prog(QVS,FS,'tr');this.a=R.rt(R.W,R.H);this.b=R.rt(R.W,R.H)}
 // tr: {kind,t0,t1,a,b, c:[x,y], col:[r,g,b], mask, mw:first width, zoom, ease}
 draw(S,t,tr){const R=this.R,e=tr.ease||(k=>k),K=q=>clamp(e(clamp((q-tr.t0)/(tr.t1-tr.t0)))),k=K(t),dk=Math.max(0,k-K(t-1/60*.8));R.render(S,t,{shot:tr.a,to:this.a});R.render(S,t,{shot:tr.b,to:this.b});const m=tr.mask;const c=tr.c||[.5,.5],col=tr.col||[1,.8,.4];
  R.q('tr',null,{A:this.a.t,B:this.b.t,C:m?m.tex:R.black,E:R.over},{u:[R.W,R.H,tr.kind,t],w:[k,dk,c[0],c[1]],x:m?[m.asp,tr.mw,tr.zoom||70,0]:[...col,0],y:m?[...m.an,0,0]:[0,0,0,0]})}}
