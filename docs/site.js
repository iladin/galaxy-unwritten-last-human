{
const $=id=>document.getElementById(id), hero=$('hero');
// the crowd: x, y, size
const bots=(id,list)=>$(id).innerHTML=list.map(([x,y,w])=>`<use class="${x<-60?'left':''}" href="#bot" x="${x}" y="${y}" width="${w}" height="${w*17/12}"/>`).join('');
bots('crowdfar',[[-30,505,84],[60,540,84],[150,500,84],[560,500,84],[650,530,84],[735,500,84],[830,536,84],[920,505,84],[1010,535,84],[1100,505,84],[-120,536,84],[-210,505,84],[-300,535,84],[-390,505,84]]);
bots('crowdmid',[[-46,622,132],[100,648,132],[530,640,132],[676,618,132],[820,645,132],[965,622,132],[1110,645,132],[-190,645,132],[-335,622,132],[-480,645,132]]);
$('stars').innerHTML=Array.from({length:90},(_,i)=>`<circle cx="${(i*197)%1700-(i%2?60:0)}" cy="${(i*211)%500}" r="${1+i%3*.7}" opacity="${.35+i%4*.15}"/>`).join('');

// every eye follows the pointer
addEventListener('pointermove',e=>{
  const r=$('scene').getBoundingClientRect(), x=e.clientX-(r.left+r.width/2), y=e.clientY-(r.top+r.height*.27), far=Math.max(Math.hypot(x,y),160);
  hero.style.setProperty('--ex',(x/far).toFixed(2)); hero.style.setProperty('--ey',(y/far).toFixed(2));
},{passive:true});

const POINTS={machine:-7,odd:8,human:22,confess:100}, SAID={machine:'Sounds like a machine',odd:'Odd',human:'Sounds human',confess:'A confession'};
let turn,sus,echoes;
const meter=()=>{$('sus').value=sus;$('num').textContent=sus+'%'};
const button=(text,cls,run)=>{const b=document.createElement('button');b.type='button';b.textContent=text;b.className=cls;b.onclick=run;return b};
const say=(who,text,verdict)=>{const b=document.createElement('b');b.textContent=who+': ';$('last').replaceChildren(b,`“${text}” ${verdict}`)};
const again=text=>{$('answers').replaceChildren(button(text,'again',()=>start(true)));$('answers').firstChild.focus({preventScroll:true})};
function show(focus){
  const t=TALK[turn]; $('ask').textContent=t.q;
  const own=t.a.filter(a=>!a.echo), n=turn%own.length, list=[...own.slice(n),...own.slice(0,n)];
  $('answers').replaceChildren(...list.map(a=>button(a.t,'',()=>answer(a))),button('Echo, answer that for me','echo',()=>answer(t.a.find(a=>a.echo))));
  if(focus)$('answers').firstChild.focus({preventScroll:true});
}
function answer(a){
  let by=POINTS[a.v], why=SAID[a.v];
  if(a.echo&&++echoes>2){by+=6;why+=', but another unit keeps answering'}
  sus=Math.max(0,Math.min(100,sus+by)); meter();
  say(a.echo?'Echo, for you':'You',a.t,`${why}, ${by<0?'−'+-by:'+'+by}.`);
  turn++;
  if(sus>=100){
    hero.classList.add('hunted'); $('ask').textContent='You have 40 seconds. Run.';
    $('react').textContent='That was no machine. That was a human. All stations, all ships: I have found the last human!'; again('Put the box back on');
  }else if(turn>=TALK.length){
    $('react').textContent=''; $('ask').textContent=`The call ends. You passed with suspicion at ${sus}%. The next captain is already calling.`; again('Take the next call');
  }else{$('react').textContent=a.r; show(true)}
}
function start(focus){
  turn=0;sus=35;echoes=0;hero.classList.remove('hunted');meter();$('last').textContent='';
  $('react').textContent='Unit, this is a routine census call. We are counting minds today.';show(focus);
}
start(false);
$('copy').onclick=async()=>{try{await navigator.clipboard.writeText($('cmd').textContent);$('copy').textContent='Copied'}catch{getSelection().selectAllChildren($('cmd'))}};
}
