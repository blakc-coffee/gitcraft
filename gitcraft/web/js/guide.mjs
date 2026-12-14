// Step guide above the workspace: where the learner is in the Git loop and the next move.
// The step list opens by itself on a first visit; All steps opens it again. Logic lives in nextStep (playground.mjs).
import {$,esc} from '/js/dom.mjs';
import {guideSteps,nextStep,operationStatus} from '/playground.mjs';
import {actor,file,hasDraft,state,view} from '/js/store.mjs';

const SEEN='gitcraft-guide-seen';
let open=false,shown='';
try{open=!localStorage.getItem(SEEN);}catch{open=true;}

function setOpen(value){
 open=value;
 $('coach-steps').hidden=!open;
 $('coach').classList.toggle('is-open',open);
 $('coach-toggle').setAttribute('aria-expanded',String(open));
 $('coach-toggle').textContent=open?'Hide steps':'All steps';
}
function remember(){try{localStorage.setItem(SEEN,'1');}catch{}}

export function renderGuide(){
 if(!state)return;
 const unsaved=actor==='you'&&!view().bare&&hasDraft()?file:null;
 const steps=guideSteps(state),next=nextStep(state,unsaved),total=steps.length,done=next.step>total;
 const away=actor==='you'?'':`<span class="coach-away">You are viewing ${actor==='origin'?'Shared':'Dohn Joe’s workspace'}. This guide follows Your workspace.</span>`;
 const now=`<span class="coach-count">${done?'Done':`Step ${next.step} of ${total}`}</span><strong>${esc(next.title)}</strong><span class="coach-detail">${esc(next.detail)}</span>`+
  (next.command?`<span class="coach-command"><code>${esc(next.command)}</code><button class="coach-fill" data-command="${esc(next.command)}">Put in terminal</button></span>`:'')+away;
 if(now!==shown){$('coach-now').innerHTML=now;shown=now;}
 // Persistent bar while Git is paused mid-operation; the buttons only fill the terminal.
 const paused=view().bare?null:operationStatus(view().operation),bar=$('op-bar');
 const html=paused?`<strong id="op-label">${esc(paused.label)}</strong><span class="op-detail">Fix and stage any conflicts, then continue. Abort goes back to before it started.</span><button class="op-fill" data-command="${esc(paused.continue)}">Continue</button><button class="op-fill" data-command="${esc(paused.abort)}">Abort</button>`:'';
 if(bar.innerHTML!==html){bar.innerHTML=html;}bar.hidden=!paused;
 $('coach-steps').innerHTML=steps.map((label,index)=>{
  const n=index+1,kind=done||n<next.step?'done':n===next.step?'now':'todo';
  return `<li class="step-${kind}"${kind==='now'?' aria-current="step"':''}><span class="coach-dot" aria-hidden="true">${kind==='done'?'✓':n}</span>${esc(label)}${kind==='done'?'<span class="sr-only"> (done)</span>':''}</li>`;
 }).join('');
 setOpen(open);
}

$('coach-toggle').addEventListener('click',()=>{setOpen(!open);remember();});
$('coach').addEventListener('click',event=>{
 const button=event.target.closest('.coach-fill,.op-fill');if(!button)return;
 const input=$('command');input.value=button.dataset.command;input.focus();
 if(button.dataset.command.includes(' -m "'))input.setSelectionRange(input.value.indexOf('"')+1,input.value.length-1);
 remember();
});
