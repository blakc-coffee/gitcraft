// Step guide above the workspace: where the learner is in the Git loop and the next move.
// The step list opens by itself on a first visit; All steps opens it again. Logic lives in nextStep (playground.mjs).
import {$,esc} from '/js/dom.mjs';
import {guideSteps,guideSupport,jobCode,nextStep,operationStatus,recommendedJob} from '/playground.mjs';
import {requestJSON} from '/connection.mjs';
import {api} from '/js/api.mjs';
import {loadProgress} from '/js/progress.mjs';
import {actor,file,hasDraft,state,view} from '/js/store.mjs';
import {render} from '/js/workspace.mjs';

const SEEN='gitcraft-guide-seen';
let open=false,shown='',revealed='';
try{open=!localStorage.getItem(SEEN);}catch{open=true;}

function setOpen(value){
 open=value;
 $('coach-steps').hidden=!open;
 $('coach').classList.toggle('is-open',open);
 $('coach-toggle').setAttribute('aria-expanded',String(open));
 $('coach-toggle').textContent=open?'Hide steps':'All steps';
}
function remember(){try{localStorage.setItem(SEEN,'1');}catch{}}

// "Next: LL-xx title" once a job is delivered or the free-practice loop is complete.
// The job list is fetched once per finished job (statuses change as jobs are delivered).
let jobs=null,jobsFor='';
function nextJobLink(finishedKey){
 if(jobsFor!==finishedKey){
  jobsFor=finishedKey;jobs=null;
  requestJSON('/api/incidents').then(({response,result})=>{if(response.ok&&jobsFor===finishedKey){jobs=result.incidents;shown='';renderGuide();}}).catch(()=>{});
 }
 if(!jobs)return '';
 const job=recommendedJob(jobs,loadProgress().jobs);
 return job?`<span class="coach-next"><button class="coach-job" data-job="${esc(job.id)}">Next: ${esc(jobCode(job))} ${esc(job.title)} <span aria-hidden="true">→</span></button></span>`
  :'<span class="coach-next"><a class="coach-job" href="#/jobs">Every job is delivered. Take one again from the board →</a></span>';
}

// Starter jobs show the next command; Core jobs hide it behind a button; Advanced jobs show the goal only.
// Conflict and paused-operation steps always show their command: they are the way out, not the lesson.
function commandPart(next){
 if(!next.command)return '';
 const support=next.rescue?'show':guideSupport(state),key=`${state.lessonId}:${next.step}:${next.command}`;
 if(support==='goal')return '<span class="coach-support">Advanced job: work out the command yourself. Hints are in the job panel.</span>';
 if(support==='reveal'&&revealed!==key)return `<span class="coach-command"><button class="coach-reveal" data-key="${esc(key)}">Show the command</button></span>`;
 return `<span class="coach-command"><code>${esc(next.command)}</code><button class="coach-fill" data-command="${esc(next.command)}">Put in terminal</button></span>`;
}

export function renderGuide(){
 if(!state)return;
 const unsaved=actor==='you'&&!view().bare&&hasDraft()?file:null;
 const steps=guideSteps(state),next=nextStep(state,unsaved),total=steps.length,done=next.step>total;
 const finished=state.incident?.resolved||(!state.incident&&next.step>total);
 const after=finished?nextJobLink(`${state.lessonId}:${state.incident?.id||'practice'}`):'';
 const away=actor==='you'?'':`<span class="coach-away">You are viewing ${actor==='origin'?'Shared':'Dohn Joe’s workspace'}. This guide follows Your workspace.</span>`;
 const now=`<span class="coach-count">${done?'Done':`Step ${next.step} of ${total}`}</span><strong>${esc(next.title)}</strong><span class="coach-detail">${esc(next.detail)}</span>`+
  commandPart(next)+after+away;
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
$('coach').addEventListener('click',async event=>{
 const reveal=event.target.closest('.coach-reveal');
 if(reveal){revealed=reveal.dataset.key;shown='';renderGuide();$('coach-now').querySelector('.coach-fill')?.focus();return;}
 const job=event.target.closest('.coach-job[data-job]')?.dataset.job;
 if(job){if(await api('/api/incident',{id:job})){render();location.hash='#/workspace';$('job-title')?.focus();}return;}
 const button=event.target.closest('.coach-fill,.op-fill');if(!button)return;
 const input=$('command');input.value=button.dataset.command;input.focus();
 if(button.dataset.command.includes(' -m "'))input.setSelectionRange(input.value.indexOf('"')+1,input.value.length-1);
 remember();
});
