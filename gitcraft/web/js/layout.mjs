// Drag handles between the job panel, the editor and the terminal.
// The job panel keeps a pixel width; the editor and terminal share what is left by ratio,
// so the split survives window resizes. Saved in localStorage like the rest of the progress.
import {$} from '/js/dom.mjs';

const KEY='gitcraft-layout',MIN_JOB=220,MIN_CODE=260,MIN_TERM=300,STEP=24;
const ws=$('workspace'),gutterJob=$('gutter-job'),gutterCode=$('gutter-code');
const clamp=(value,low,high)=>Math.min(Math.max(value,low),Math.max(low,high));
let size=load();

function load(){
 try{const saved=JSON.parse(localStorage.getItem(KEY))||{};return {job:Number(saved.job)||0,share:Number(saved.share)||0};}
 catch{return {job:0,share:0};}
}
function save(){try{localStorage.setItem(KEY,JSON.stringify(size));}catch{/* storage blocked: the layout still works for this visit */}}
function measure(){
 const job=$('job-panel').hidden?0:$('job-panel').offsetWidth,code=$('inspector').offsetWidth;
 return {job,code,room:code+$('console-panel').offsetWidth};
}
function apply(){
 if(size.job)ws.style.setProperty('--job-size',size.job+'px');else ws.style.removeProperty('--job-size');
 if(size.share){ws.style.setProperty('--code-share',size.share+'fr');ws.style.setProperty('--term-share',(1-size.share)+'fr');}
 else{ws.style.removeProperty('--code-share');ws.style.removeProperty('--term-share');}
 requestAnimationFrame(describe);
}
function describe(){
 const {job,code,room}=measure(),percent=room?Math.round(code/room*100):50;
 gutterJob.setAttribute('aria-valuemin',String(MIN_JOB));gutterJob.setAttribute('aria-valuemax',String(Math.max(MIN_JOB,job+code-MIN_CODE)));
 gutterJob.setAttribute('aria-valuenow',String(job));gutterJob.setAttribute('aria-valuetext',`Job panel ${job} pixels wide`);
 gutterCode.setAttribute('aria-valuemin','0');gutterCode.setAttribute('aria-valuemax','100');
 gutterCode.setAttribute('aria-valuenow',String(percent));gutterCode.setAttribute('aria-valuetext',`Editor ${percent}%, terminal ${100-percent}%`);
}
// Moving the job edge trades width with the editor only; the terminal keeps its size.
function moveJob(start,delta){
 const job=clamp(start.job+delta,MIN_JOB,start.job+start.code-MIN_CODE),room=start.room-(job-start.job);
 size={job,share:(start.code-(job-start.job))/room};apply();
}
function moveCode(start,delta){
 size={...size,share:clamp(start.code+delta,MIN_CODE,start.room-MIN_TERM)/start.room};apply();
}
function bind(gutter,move,reset){
 gutter.addEventListener('pointerdown',event=>{
  if(event.button!==0)return;
  event.preventDefault();gutter.setPointerCapture(event.pointerId);
  const start=measure(),x=event.clientX;
  document.body.classList.add('is-resizing');gutter.classList.add('is-dragging');
  const onMove=next=>move(start,next.clientX-x);
  const onEnd=()=>{gutter.removeEventListener('pointermove',onMove);document.body.classList.remove('is-resizing');gutter.classList.remove('is-dragging');save();};
  gutter.addEventListener('pointermove',onMove);
  gutter.addEventListener('pointerup',onEnd,{once:true});gutter.addEventListener('pointercancel',onEnd,{once:true});
 });
 gutter.addEventListener('keydown',event=>{
  const step=event.shiftKey?STEP*4:STEP,delta={ArrowLeft:-step,ArrowRight:step,Home:-1e4,End:1e4}[event.key];
  if(delta===undefined)return;
  event.preventDefault();move(measure(),delta);save();
 });
 gutter.addEventListener('dblclick',()=>{reset();apply();save();});
}
bind(gutterJob,moveJob,()=>{size={...size,job:0};});
bind(gutterCode,moveCode,()=>{size={...size,share:0};});
addEventListener('resize',()=>requestAnimationFrame(describe));
apply();
