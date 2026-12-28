'use strict'
// Shared physics for solo play and the server. Coordinates: X, ground Y, elevation Z.
const R=Math.random,rand=n=>Math.floor(R()*n),pick=a=>a[rand(a.length)],range=n=>Array.from({length:n},(_,i)=>i),clamp=(x,a,b)=>Math.max(a,Math.min(b,x)),shuffle=a=>{a=a.slice();for(let i=a.length-1;i>0;i--){let j=rand(i+1);[a[i],a[j]]=[a[j],a[i]]}return a}
let G
const mid={x:320,y:320},dist=(a,b)=>Math.hypot(a.x-b.x,a.y-b.y),along=(p,r,t)=>({x:p.x+r*Math.cos(t),y:p.y+r*Math.sin(t)}),spot=()=>({x:45+rand(550),y:45+rand(550)}),nearest=(p,q)=>q.reduce((a,b)=>!a||dist(p,b)<dist(p,a)?b:a,null)||mid
function make(i,people,len){
 let g={i,t:len,len,ready:3,age:0,fx:[],q:[],z:[],board:range(100).map(()=>-1),at:0,zone:spot(),owner:-1,lock:0,bomb:5,posts:range(i===7?6:3).map(k=>along(mid,239,k*2*Math.PI/(i===7?6:3)-1.57)),p:people.map((p,j)=>({...p,...along(mid,190,j*6.283/people.length),s:0,idx:j,h:0,c:0,b:0,d:0,k:0,hit:0,ai:0,wait:0,cp:0,yv:0,lift:0,z:0,vz:0,jumpCD:0,angle:0,step:0,lean:0,velocity:0,combo:0}))}
 if(i===0||i===3||i===9)g.q=range(i===3?19:9).map(()=>item(i))
 if(i===6)g.owner=rand(g.p.length)
 if(i===2)g.zone={...mid}
 if(i>=10)g.p.forEach(p=>question(g,p))
 if(i===14)g.p.forEach(p=>p.q={...g.p[0].q})
 return g
}
function item(i){let q=spot();while(dist(q,mid)<96)q=spot();return {...q,v:i===9?1+rand(3):i===3?(R()<.24?-2:1):R()<.2?3:1,a:R()*6}}
function score(p,n){p.s=Math.max(0,p.s+n);if(G.i<10&&G.fx.length<10)G.fx.push({x:p.x,y:p.y,t:.52,m:(n>0?'+':'')+n})}
function aim(p,i){
 let a=G.zone,o=G.p[G.owner],other=nearest(p,G.p.filter(q=>p!==q)),dash=false
 if(i===0||i===9)a=p.h?(i===0?mid:G.posts[p.h-1]):nearest(p,G.q)
 if(i===2||i===6){
  let run=i===2?p===o:o&&p!==o
  if(run){let enemy=i===2?other:o;a=along(p,180,Math.atan2(p.y-enemy.y,p.x-enemy.x)+.65);if(a.x<0||a.y<0||a.x>640||a.y>640)a=mid}
  else a=i===2?o||mid:other
 }
 if(i===3)a=nearest(p,G.q.filter(q=>q.v>0))
 if(i===4)a=mid
 if(i===5){if(!p.target||dist(p,p.target)<26)p.target=spot();a=p.target}
 if(i===7)a=G.posts[p.cp]
 if(i===8){a=dist(p,mid)>210?mid:other;dash=a===other&&dist(p,a)<123}
 let z=G.z.find(z=>dist(z,p)<115&&z.t>0&&z.t<.69)
 if(z){a=along(p,170,Math.atan2(p.y-z.y,p.x-z.x)+.5);dash=true}
 return [a.x-p.x,a.y-p.y,dash]
}
function arena(dt){
 let {i,p:P}=G
 if(i===1&&G.age>=G.at){G.zone={x:110+rand(420),y:110+rand(420)};G.at=G.age+5}
 if((i===0||i===4)&&G.age>=G.at){
 let a=pick(P);G.z.push({x:a.x,y:a.y,t:1});if(i===4)G.z.push({...spot(),t:1});G.at=G.age+(i===4?.48:1.5)}
 for(let z of G.z){let was=z.t;z.t-=dt;if(was>0&&z.t<=0)for(let p of P)if(dist(p,z)<103&&p.b<=0&&p.z<31){p.b=.8;if(p.h){G.q.push(item(i));p.h=0}score(p,i===4?-4:-1)}}
 G.z=G.z.filter(z=>z.t>-.33)
 if(i===0)for(let q of G.q){q.a+=R()*.42-.21;q.x+=dt*63*Math.cos(q.a);q.y+=dt*63*Math.sin(q.a);if(dist(q,mid)<100)q.a=Math.atan2(q.y-320,q.x-320);if(q.x<20||q.y<20||q.x>620||q.y>620)q.a+=Math.PI}
 if(i===6){G.bomb-=dt;if(G.bomb<=0){let p=P[G.owner];score(p,-5);p.b=.85;G.bomb=5;G.owner=(G.owner+1)%P.length;G.lock=G.age+.6}}
 for(let p of P){
 p.b-=dt;p.c-=dt;p.d-=dt;p.jumpCD-=dt
 p.vz-=dt*980;p.z=Math.max(0,p.z+p.vz*dt);if(!p.z)p.vz=0
 if(p.b>0){p.jump=p.tap=false;continue}
 if((p.jump||p.bot&&G.z.some(z=>z.t<.38&&z.t>0&&dist(p,z)<115))&&p.jumpCD<=0&&p.z===0){p.vz=352;p.jumpCD=1.7}
 p.jump=false
 let [x,y,boost]=p.bot?aim(p,i):[...p.u,p.tap];p.tap=false
 let l=Math.max(1,Math.hypot(x,y));x/=l;y/=l
 if(boost&&p.c<=0){p.d=.15;p.c=1.5;p.dx=x||(!y?1:0);p.dy=y}
 if(p.d>0){x=p.dx;y=p.dy}
 if(x*x+y*y>.01){p.angle=Math.atan2(x,y);p.step+=dt*13}
 let v=dt*(p.d>0?740:p.bot?148:195)*(G.t<9?1.2:1)
 p.x=clamp(p.x+x*v,20,620);p.y=clamp(p.y+y*v,20,620)
 if(p.d>0)for(let a of P)if(p!==a&&dist(p,a)<49&&a.b<=0&&Math.abs(p.z-a.z)<34){
 a.vz=214
 if(i===8){let h=Math.atan2(a.y-p.y,a.x-p.x);Object.assign(a,along(a,132,h));a.last=p.idx;a.push=G.age}
 if(i===0&&!p.h&&a.h){p.h=a.h;a.h=0}
 a.b=.31
 }
 if(i===0||i===9||i===3){
 let k=G.q.findIndex(q=>dist(p,q)<37&&p.z<34)
 if(k>=0&&!p.h){let q=G.q.splice(k,1)[0];if(i===3){score(p,q.v);G.q.push(item(i))}else p.h=q.v}
 if(p.h&&dist(p,i===0?mid:G.posts[p.h-1])<(i===0?64:54)){score(p,i===0?p.h:3);p.h=0;G.q.push(item(i))}
 }
 if(i===1&&dist(p,G.zone)<95)p.s+=dt*5
 if(i===2||i===6){
 if(G.owner<0&&dist(p,mid)<45){G.owner=p.idx;G.lock=G.age+.9}
 if(G.owner===p.idx&&G.lock<G.age){let a=P.find(a=>a!==p&&dist(p,a)<47&&Math.abs(a.z-p.z)<34);if(a){G.owner=a.idx;G.lock=G.age+.85}}
 if((i===2)===(p.idx===G.owner))p.s+=dt*2
 }
 if(i===4)p.s+=dt*2
 if(i===5)G.board[Math.floor(p.y/64)*10+Math.floor(p.x/64)]=p.idx
 if(i===7&&dist(p,G.posts[p.cp])<46){p.cp=(p.cp+1)%6;score(p,p.cp?1:4)}
 }
 if(i===5)P.forEach(p=>p.s=G.board.filter(x=>x===p.idx).length)
 if(i===8)for(let p of P)if(dist(p,mid)>291){if(G.age-p.push<1)score(P[p.last],3);score(p,-1);Object.assign(p,along(mid,68,R()*6));p.b=.6;p.d=0;p.push=-2}
 G.fx=G.fx.filter(f=>(f.t-=dt)>0)
}

const shades=['#ff5577','#54bcff','#ffda52','#52e491'],words=['Qırmızı','Mavi','Sarı','Yaşıl'],symbols=['🍩','🐔','🍕','🍉','🛸','🤡','🍒','🍓','🎾','🚕','🍋','🎃'],arrows=['⬆','➡','⬇','⬅']
function question(g,p){
 let i=g.i,a=rand(16)+3,b=rand(9)+1,q=p.q={born:g.age,o:[],good:0,title:'',cols:2,show:0}
 function choices(ans){q.o=shuffle([ans,ans+1,ans+2,ans>1?ans-1:ans+3]);q.good=q.o.indexOf(ans)}
 if(i===13){q.cols=3;q.good=rand(9);q.o=range(9).map(k=>k===q.good?'🐹':'🌵');q.title='Köstəbəyi tut!'}
 if(i===14){q.x=85+rand(470);q.y=160+rand(390);q.show=.25+R()*.8}
 if(i===15)q.x=635
 if(i===16){q.good=rand(4);q.o=shuffle([0,1,2,3]);q.title=words[q.good];q.good=q.o.indexOf(q.good)}
 if(i===18){q.good=rand(3);q.cols=3;q.o=['1','2','3']}
 if(i===19){q.good=rand(3);q.cols=3;q.o=['🚪','🚪','🚪'];q.show=1.7;q.from=rand(3);q.to=(q.from+1+rand(2))%3;q.start=q.good===q.from?q.to:q.good===q.to?q.from:q.good}
 if(i===20){let op=rand(3);q.title=a+[' + ',' − ',' × '][op]+b+' = ?';if(op===1&&a<b)q.title=b+' − '+a+' = ?';choices([a+b,Math.abs(a-b),a*b][op])}
 if(i===21){q.title=pick(words);q.good=rand(4);q.o=words}
 if(i===22){q.cols=4;q.good=rand(16);let pair=pick([['😀','😃'],['🤪','😜'],['😐','😑'],['🌝','🌚'],['😄','😁']]);q.o=range(16).map(k=>pair[+(k===q.good)]);q.title='Biri fərqlidir'}
 if(i===23){q.seq=range(Math.min(6,3+Math.floor(p.s/9))).map(()=>rand(4));q.show=q.seq.length*.63;q.n=0;q.o=['1','2','3','4']}
 if(i===24){let c=rand(16)+4;if(c===a+b)c++;q.o=[a+' + '+b,(c+3)+' − 3'];q.good=+(c>a+b);q.title='Hansının cavabı böyükdür?'}
 if(i===25){let n=rand(8)+2;q.icons=shuffle(range(12).map(k=>k<n?'🐸':'🐢'));choices(n)}
 if(i===26){let k=rand(4);q.title=arrows[k];q.good=(k+2)%4;q.o=arrows}
 if(i===27){let s=shuffle(symbols).slice(0,6);q.o=shuffle([...s,...s]);q.cols=4;q.open=[];q.done=[]}
 if(i===28){q.o=shuffle(range(9).map(x=>x+1));q.cols=3;q.n=1;q.title='1 → 9'}
 if(i===29){q.o=shuffle(symbols).slice(0,4);q.good=rand(4);q.show=1.65;q.list=shuffle(q.o);q.title='Yadda saxla'}
}
function green(g){return (g.age%3.4)<1.89}
function needle(g){return 320+260*Math.sin(g.age*3.6)}
function rhythm(q){return 80+(G.age-q.born)*355}
function judge(p,ok,n=1,again=true){
 score(p,ok?n:-1);p.hit=ok?.24:-.28;p.wait=G.age+(ok?.12:.32)
 if(again)question(G,p)
}
function hit(p,k){
 let {i,age}=G,q=p.q,elapsed=age-q.born
 if(p.wait>age)return
 switch(i){
 case 10:p.combo++;score(p,p.combo%10?1:6);p.wait=age+.045;p.hit=.11;break
 case 11:score(p,green(G)?1:-3);p.hit=green(G)?.1:-.21;p.wait=age+.08;break
 case 12:{let d=Math.abs(needle(G)-320);judge(p,d<71,d<23?5:2,false);p.wait=age+.43;break}
 case 14:if(k===0&&elapsed>=q.show){judge(p,true,3,false);question(G,p);for(let a of G.p)a.q={...p.q}}else judge(p,false,1,false);break
 case 15:if(p.lift===0)p.yv=745;break
 case 17:p.velocity+=k===0?-1.25:1.25;break
 case 18:judge(p,k===q.good&&Math.abs(rhythm(q)-472)<65,3);break
 case 23:if(elapsed<q.show)return;if(k!==q.seq[q.n])judge(p,false);else if(++q.n===q.seq.length)judge(p,true,3);else p.hit=.12;break
 case 27:if(q.done.includes(k)||q.open.includes(k)||q.open.length===2)return
 q.open.push(k)
 if(q.open.length===2){if(q.o[k]===q.o[q.open[0]]){q.done.push(...q.open);q.open=[];judge(p,true,2,q.done.length===12)}else q.close=age+.61}break
 case 28:if(q.o[k]===q.n){q.n++;judge(p,true,1,q.n===10)}else judge(p,false,1,false);break
 default:if(elapsed>=q.show)judge(p,k===q.good,2)
 }
}
function puzzle(p,dt){
 let {age,i}=G,q=p.q
 p.hit=Math.sign(p.hit)*Math.max(0,Math.abs(p.hit)-dt)
 if(i===15){
 p.yv-=dt*1850;p.lift=Math.max(0,p.lift+dt*p.yv)
 q.x-=dt*(282+Math.min(135,age*4))
 if(!q.past&&q.x<173&&q.x>83&&p.lift<66){q.past=true;judge(p,false,1,false)}
 if(q.x<0){if(!q.past)judge(p,true,2,false);q.x=650+rand(170);q.past=false}
 }
 if(i===17){
 p.velocity+=dt*(1.9*p.lean+2*Math.sin(age*3.5)+.45);p.velocity*=1-dt*.8;p.lean+=dt*p.velocity
 if(Math.abs(p.lean)>.91){p.lean=0;p.velocity=0;judge(p,false,1,false)}else if(Math.abs(p.lean)<.42)p.s+=dt*4
 }
 if(i===27&&q.open.length===2&&age>=q.close)q.open=[]
 if((i===13&&age-q.born>1.28)||(i===16&&age-q.born>2.4))question(G,p)
 if(i===18&&rhythm(q)>570)judge(p,false)
 if(!p.bot||p.ai>age)return
 q=p.q;let e=age-q.born
 p.ai=age+.61+R()*.7
 if(i===10||i===11){p.ai=age+.14+R()*.18;if(i===10||green(G)||R()<.18)hit(p,0);return}
 if(i===12){p.ai=age+.08;if(Math.abs(needle(G)-320)<55&&R()<.52)hit(p,0);return}
 if(i===15){p.ai=age+.05;if(q.x<245&&q.x>190&&R()<.66)hit(p,0);return}
 if(i===17){p.ai=age+.27;if(Math.abs(p.lean+p.velocity*.4)>.3)hit(p,p.lean+p.velocity*.4>0?0:1);return}
 if(i===18){p.ai=age+.1;if(rhythm(q)>439&&R()<.67)hit(p,q.good);return}
 if(e<q.show+.32)return
 if(i===27){let k=pick(range(12).filter(k=>!q.done.includes(k)&&!q.open.includes(k)));if(q.open.length&&R()<.51)k=q.o.findIndex((s,j)=>j!==q.open[0]&&q.o[q.open[0]]===s);if(k!=null)hit(p,k);return}
 let correct=i===23?q.seq[q.n]:i===28?q.o.indexOf(q.n):q.good
 hit(p,R()<.8?correct:rand(q.o.length||1))
}
function tick(dt,inputs){
 if(G.ready>0){G.ready-=dt;return}
 G.t=Math.max(0,G.t-dt);G.age=G.len-G.t
 for(let p of G.p){
 if(!p.bot){
 let src=inputs[p.idx]
 p.u=src?.u||[0,0]
 for(let [id,k] of (src?.a||[]))if(id>p.k){p.k=id;if(G.i<10){if(k===1)p.jump=true;else p.tap=true}
 else if(allowed(G.i,p.q,k))hit(p,k)}
 }
 if(G.i>=10)puzzle(p,dt)
 }
 if(G.i<10)arena(dt)
}


function allowed(i,q,k){
 if(!Number.isInteger(k))return false
 if(i===14)return k===0||k===-1
 if([10,11,12,15].includes(i))return k===0
 if(i===17)return k===0||k===1
 return k>=0&&k<q.o.length
}
// One trusted game process, JSON messages from the local Python gateway only.
if(typeof process!=='undefined'&&typeof require==='function'&&require.main===module){
 const games=new Map()
 const reply=x=>process.stdout.write(JSON.stringify(x,(key,value)=>typeof value==='number'?Math.round(value*1000)/1000:value)+'\n')
 require('node:readline').createInterface({input:process.stdin}).on('line',line=>{
  const m=JSON.parse(line)
  try{
   if(m.op==='close'){games.delete(m.code);return}
   if(m.op==='start'){
    G=make(m.game,m.players,m.length)
    games.set(m.code,G)
   }else{
    G=games.get(m.code)
    if(!G)return
    let left=m.dt
    while(left>0&&G.t>0){let dt=Math.min(.02,left);tick(dt,m.inputs);left-=dt}
   }
   reply({code:m.code,round:m.round,g:G})
   if(G.t===0)games.delete(m.code)
  }catch(e){console.error(e);games.delete(m.code);reply({code:m.code,error:true})}
 })
}
