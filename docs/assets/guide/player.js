import {recordedMotion,nativeMotion} from './speech.js';
import {tracks} from './cues.js';

const rest=[0,0,0,0,0];
const blend=x=>x<=0?0:x>=1?1:x*x*(3-2*x);

export function createGuide(host) {
  const reduced=matchMedia('(prefers-reduced-motion: reduce)');
  const image=host.querySelector('img');
  let inView=true, active=false, motion=null, renderer, pending, frame=0, previous=0, audio;
  let blinkAt=0, glanceAt=0, lookX=0,lookY=0,nextX=0,nextY=0;
  const mouth=rest.slice();

  function tick(now) {
    frame=0;
    if(!active||!inView||document.hidden||!renderer) return;
    const moving=!reduced.matches;
    if(moving||motion) frame=requestAnimationFrame(tick);
    const dt=now-previous;
    if(frame && dt<(motion || (now>=blinkAt && now<blinkAt+305)?29:60)) return;
    previous=now;
    const target=motion?.read(now)||rest;
    const ease=motion?1-Math.exp(-dt/29):1;
    for(let i=0;i<5;i++) mouth[i]+=(target[i]-mouth[i])*ease;
    const [jaw,press,round,spread,amount]=mouth;
    const t=now/1000;
    if(now>blinkAt+284) blinkAt=now+2350+Math.random()*2900;
    const b=now-blinkAt;
    const blink=blend(b/84)*(1-blend((b-123)/155));
    if(now>glanceAt) {
      nextX=(Math.random()-.5)*2.9;
      nextY=(Math.random()-.5)*1.3;
      glanceAt=now+800+Math.random()*1900;
    }
    lookX+=(nextX-lookX)*Math.min(1,dt/74);
    lookY+=(nextY-lookY)*Math.min(1,dt/74);
    const energy=motion?1:.42;
    const p=moving?energy:0;
    renderer({
      jaw,press:Math.min(1,press*1.13),round,spread,active:amount,
      yaw:p*(.033*Math.sin(1.49*t)+.013*Math.sin(.79*t)),
      nod:p*(.023*Math.sin(1.85*t)+.009*Math.sin(4.01*t)+.00063*jaw),
      roll:p*(.014*Math.sin(1.11*t)+.008*Math.sin(.64*t)),
      blink:moving?blink:0,lookX:p*lookX,lookY:p*lookY,
      brow:p*(1.32*Math.sin(2.75*t)+.09*jaw),breath:p*2.4*Math.sin(t*1.51)
    });
  }
  function update(){
    cancelAnimationFrame(frame);
    previous=0;
    if(active && !document.hidden && renderer) frame=requestAnimationFrame(tick);
  }
  function show(){
    active=true;
    blinkAt=performance.now()+1200+Math.random()*750;
    if(renderer) return update();
    // Loading the mesh must never block a user's first play gesture.
    pending??=Promise.all([import('./renderer.js'),image.decode()]).then(([module])=>{
      renderer=module.makeRenderer(host);
      update();
    }).catch(()=>{ pending=null; }); // The original portrait remains visible.
  }
  function stop(){
    motion=null;
    mouth.fill(0);
    if(audio) {
      audio.onplaying=audio.onended=audio.onerror=audio.onwaiting=audio.onpause=null;
      audio.pause();
      audio.removeAttribute('src');
      audio.load();
      audio=null;
    }
    update();
  }
  function hide(){
    active=false;
    stop();
  }
  function speak(utterance,since=performance.now()){
    if(!active) return;
    motion=nativeMotion(utterance,since);
    update();
  }
  function word(event){
    if(event.name!=='sentence') motion?.boundary?.(event.charIndex,performance.now());
  }
  function play(index,text,{start,end,fail}){
    const data=tracks[index];
    if(!active || !data || data[0]!==text || typeof Audio==='undefined') return false;
    const clip=audio=new Audio();
    const sync=recordedMotion(data[1],clip);
    function failed(){
      if(clip!==audio) return;
      stop();
      fail();
    }
    clip.onplaying=()=>{
      if(clip!==audio) return;
      motion=sync;
      update();
      start();
    };
    clip.onwaiting=clip.onpause=()=>{
      if(clip===audio) { motion=null; update(); }
    };
    clip.onended=()=>{
      if(clip!==audio) return;
      stop();
      end();
    };
    clip.onerror=failed;
    clip.src=new URL('./tour-'+String(index+1).padStart(2,'0')+'.mp3',import.meta.url).href;
    try { clip.play().catch(failed); } catch { failed(); }
    return true;
  }
  if ('IntersectionObserver' in window) {
    new IntersectionObserver(entries=>{
      inView=entries.at(-1).isIntersecting;
      update();
    }).observe(host);
  }
  reduced.addEventListener('change',update);
  document.addEventListener('visibilitychange',update);
  return {show,hide,stop,speak,word,play};
}
