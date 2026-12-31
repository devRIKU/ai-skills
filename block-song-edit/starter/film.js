// My block song edit. 9 seconds, 4 shots. Change the words, times, people, places and cameras: everything is here.
import {film,look,mixLook,mix3,sea,lampPost,petals,fireflies,Person,guest,lantern,tree,island,haveli,windmill,cloud,mountains,balloon,boat,lights,fall,fence,cow,hen,clothes,pots,crate,skyLamp,waterLamps,twin,lerp,ss,eIO,eO,eI} from './engine/stage.js';

export const boot=(cv,W,H,q)=>film(cv,W,H,q,{
 dur:9, handle:'@yourname', cover:7.9,
 cuts:[0,2.35,4.55,6.75],
 wall:['#ffb3cf','#ff8fb8','#ffd3e2','#ff7fae','#ffe6ee'],          // blocks open the film and close it, so it loops
 changes:[{into:1,kind:'word'},{into:2,kind:'columns'},{into:3,kind:'heart',at:[.5,.45]}],
 // t = second the word is sung. x,y: -1 to 1 on screen. d: distance from the lens. w: share of the width
 words:[
  {t:1.00,s:'चलो',style:'gold',x:0,y:.40,d:19,w:.56},
  {t:3.05,s:'घर',style:'pink',x:.02,y:.46,d:11,w:.42},
  {t:5.25,s:'चलें',style:'ice',x:0,y:.50,d:15,w:.54},
  {t:7.25,s:'साथ',style:'fire',x:0,y:.47,d:13,w:.56}],

 world(R,root,add,h){const A={};                                       // build everything once
  A.here=add(island(R,{seed:3,path:1}),-17,0,0);A.home=add(island(R,{seed:8,path:-1,g1:'#7cb83a',g2:'#98cc4a'}),17,0,0);
  add(haveli(R),16.6,0,-4.9);add(tree(R,{seed:4,s:.22}),22.5,0,5.2);add(tree(R,{seed:9,s:.17,n:40}),13.4,0,6.6);
  add(tree(R,{seed:6,s:.22,c1:'#ff9a2e',c2:'#ffc04d',c3:'#e06a1c'}),-22.6,0,-5.6);
  const post=lampPost(R),rail=fence(R,72),box=crate(R);               // twin(thing) = the same thing once more, costs nothing
  for(const s of[-1,1])for(const z of[-1,1]){add(twin(post),s*9.2,0,z*2.3);add(twin(rail),s>0?10.3:-17.5,0,z*2.75)}
  for(const[x,z,n]of[[-11.8,-3.4,2],[-12.8,-3.7,1],[-11.4,3.5,1]])for(let i=0;i<n;i++)add(twin(box),x,.4+i*.8,z,i*.3+x);
  add(windmill(R),-16.6,0,-6.2,-2.5,.95);add(pots(R),12.6,0,-2.5,1.4);add(mountains(R));
  A.cow=add(cow(R),-14.2,0,4,2.5);A.hen=add(hen(R),12.6,0,2.2,.6);A.wash=add(clothes(R),19.4,0,4.6,.3);A.nani=guest(R,1);root.add(A.nani.root);
  add(lights(R,[13.3,4.4,-1.8],[13.4,4.6,6.4],14,1,['#ffd27a','#ff9fc0','#ffe9b0']));
  add(sea(R),0,-10,0);A.falls=[add(fall(R),-8.2,-6.2,-5),add(fall(R),8.6,-6.4,-4.6)];
  A.clouds=[0,1,2,3,4,5,6,7].map(i=>add(cloud(R,20+i,18+(i%3)*8),Math.cos(i*.8)*(46+i%4*11),13+(i*7%11),Math.sin(i*.8)*(46+i%4*11),i));
  A.ships=[[30,9,-15],[-30,12,-24],[2,16,-40],[12,13,-26]].map(([x,y,z],i)=>{const o=add(balloon(R,[['#ff5d73','#fff1d6','#ffb02e'],['#3fa7d6','#fff1d6','#ffd23f'],['#8f6bd8','#ffe3f0','#ffb02e'],['#ff9a2e','#fff1d6','#2f9f8f']][i]),x,y,z,i);o.y0=y;return o});
  A.boat=add(boat(R,'#c8433c'),0,-10.1,0,0,2.2);                       // the boat that takes them home
  A.boy=new Person(R,false,{top:'#2f7bd0',stole:'#ff8a2b'});A.girl=new Person(R,true);root.add(A.boy.root,A.girl.root);
  A.lamp=lantern(R);A.petals=add(petals(R));A.fly=add(fireflies(R));A.sea=add(waterLamps(R,220,{x:[-24,24],z:[-46,14],seed:6}),0,-10,0);
  A.sky=[...Array(26)].map((_,i)=>{const o=add(skyLamp(R,.8+(i%5)*.12));o.b=[Math.sin(i*12.9)*17,-8+(i*7.7%20),-6-(i*5.3%30)];return o});
  h.hide(A.boy,A.girl,A.nani,A.lamp,A.petals,A.fly,A.sea,A.sky,A.boat);        // off until a shot shows them
  return A},

 shots:[
  // 0: two islands, he stands with a lamp. wide, small people
  (u,t,A,h)=>{base(A,t);h.put(A.boy,-10,.3,1.2);A.boy.pose(t,{wind:.7,aL:[-1.9,.18],face:{m:'flat'}});h.hold(A.boy.aL.hand,A.lamp);h.show(A.fly);A.fly.at(t);A.fly.position.set(-8,2,0);
   const k=ss(-.3,2.6,u);return{look:look('dusk'),wordLight:.62,cam:{pos:mix3([-22,6.4,4.6],[-19.6,4.9,3.0],k),at:[5,.6,-1.2]},shadow:17,shadowAt:[-10,0,0],lights:[{p:[-8.6,2.6,1],r:9,c:'#ffc080',i:3}]}},
  // 1: her door, she waves
  (u,t,A,h)=>{base(A,t);h.put(A.girl,11.2,.2,-Math.PI/2-.15);A.girl.pose(t,{wind:.7,aR:[-2.6,-.3+Math.sin(t*12)*.28],aL:[-.3,-.3],face:{m:u>.5?'big':'smile',look:-.2}});h.show(A.petals);A.petals.at(t);A.petals.position.set(11,3,0);
   h.put(A.nani,13.1,-1.9,-1.75);A.nani.pose(t,{aL:[-1.35,-.2+.1*Math.sin(t*11)],aR:[-1.35,.2-.1*Math.sin(t*11)],eL:-.55,eR:-.55,face:{m:'smile',happy:u>1}});
   const k=ss(-.3,2.3,u);return{look:look('morning'),cam:{pos:mix3([.6,4.2,4.6],[2.2,3.7,3.8],k),at:[14,2.7,-1.4]},lights:[{p:[8.6,3,2.4],r:9,c:'#ffe6cc',i:2.4}]}},
  // 2: night, the boat crosses the sea of lamps
  (u,t,A,h)=>{base(A,t);const x=-3+u*1.5,y=-10.05+Math.sin(t*1.6)*.12;h.put(A.boat,x,0,0,y);A.boat.rotation.z=Math.sin(t*1.3)*.04;h.put(A.boy,x-.9,.1,Math.PI/2,y+.3);A.boy.pose(t,{wind:.5,aL:[-1.6,.3],face:{m:'smile'}});h.hold(A.boy.aL.hand,A.lamp);h.put(A.girl,x+1.4,.1,-Math.PI/2,y+.3);A.girl.pose(t,{wind:.5,face:{m:'smile',happy:u>1.1}});
   h.show(A.sea,A.sky);A.sea.at(t,0,null);A.sea.position.y=-10+Math.sin(t*1.3)*.05;A.sky.forEach((o,i)=>o.position.set(o.b[0]+Math.sin(t*.7+i)*.4,o.b[1]+t*.5-3,o.b[2]));
   const k=ss(-.3,2.4,u);return{look:look('moon'),mirror:-10,cam:{pos:mix3([5.2,-6.6,22.5],[2.6,-7.0,20],k),at:mix3([-.6,-3.6,0],[.2,-3.9,0],k)},lights:[{p:[x,-6.5,2.6],r:9,c:'#ffb35c',i:5}]}},
  // 3: home. they jump for joy under the lights, the camera pulls back
  (u,t,A,h)=>{base(A,t);const j=Math.abs(Math.sin(u*5.5))*.35*ss(.3,.5,u);h.put(A.boy,10.6,1.0,-Math.PI/2+.35,j);h.put(A.girl,10.6,-1.0,-Math.PI/2-.35,Math.abs(Math.sin(u*5.5+.9))*.3*ss(.3,.5,u));A.boy.pose(t,{wind:.6,aL:[-2.7,.3],aR:[-2.7,-.3],face:{m:'big',happy:u>.6}});A.girl.pose(t,{wind:.6,aL:[-2.7,.3],aR:[-2.7,-.3],face:{m:'big',happy:u>.4}});
   h.show(A.petals,A.fly);A.petals.at(t);A.petals.position.set(9,3,0);A.fly.at(t);A.fly.position.set(9,2,0);const k=eO(u/2.2);
   return{look:look('festival'),cam:{pos:mix3([2.4,2.6,.6],[.4,3.6,1.2],k),at:[13,2.6,-.2]},lights:[{p:[7.4,3.4,0],r:11,c:'#fff0e0',i:4.6}]}}]});

// what moves in every shot
const base=(A,t)=>{A.clouds.forEach((c,i)=>{c.position.x=Math.cos(i*.8)*(46+i%4*11)+t*.35});A.ships.forEach((o,i)=>{o.position.y=o.y0+Math.sin(t*.8+i*2)*.3});for(const f of A.falls)f.at(t);A.cow.at(t);A.wash.at(t,1);A.hen.rotation.z=.55*Math.max(0,Math.sin(t*2.2))};
