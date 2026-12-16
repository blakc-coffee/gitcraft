// Bench job panel: ticket tag, live state map, crew chat and the 3-level hint ladder.
import {$,esc} from '/js/dom.mjs';
import {api} from '/js/api.mjs';
import {counts,fullAnswer,reportProblemUrl,undoneChecks} from '/playground.mjs';
import {state} from '/js/store.mjs';
import {render} from '/js/workspace.mjs';
import {recordDelivery} from '/js/progress.mjs';

export const CREW={you:['Y','You'],sam:['D','Dohn Joe'],priya:['P','Priya'],ci:['CI','CI bot'],team:['✓','Team']};
export const who=actor=>{const [initial,name]=CREW[actor]||['?',actor];return `<span class="who w-${CREW[actor]?actor:'team'}" aria-hidden="true" title="${esc(name)}">${esc(initial)}</span>`;};
export const stampFor=job=>job.resolved?['done','DELIVERED']:job.triggered?['hold','ON HOLD']:['open','OPEN'];
const short=id=>id?id.slice(0,7):'none';
const tip=view=>{if(!view?.head)return 'no commits';const commit=view.graph.commits.find(c=>c.id===view.head);return `${short(view.head)} ${commit?commit.message:''}`.trim();};

export function stateMap(views){
 const you=views.you,total=counts(you);
 return [
  ['working','Your working files',`${total.working} unstaged change${total.working===1?'':'s'}${total.conflicts?` · ${total.conflicts} in conflict`:''}`],
  ['staged','Your staging area',`${total.prepared} staged file${total.prepared===1?'':'s'}`],
  ['commits','Your commits',`${you.branch||'detached HEAD'} at ${tip(you)}`],
  ['shared','Shared main',tip(views.origin)],
  ['sam','Dohn Joe’s copy',tip(views.sam)],
  ['priya','Priya’s copy',tip(views.priya)]];
}

let last=null,lastJob=null,lastChecks=null,undone=[],answerShown=false,quiet=false;
// Undo, reset and restart change checks without a typed command, so they start a new baseline instead of a warning.
export function quietChecks(){quiet=true;}
// Keeps the off-track notice until the checks change again; a new job clears everything.
function trackChecks(job){
 const now=JSON.stringify(job.checks);
 if(lastJob!==job.id){undone=[];answerShown=false;}
 else if(quiet)undone=[];
 else if(lastChecks!==null&&now!==lastChecks)undone=undoneChecks(JSON.parse(lastChecks),job.checks);
 lastChecks=now;quiet=false;
}
function answerBox(job){
 return `<div id="full-answer" class="full-answer-box" tabindex="-1"${answerShown?'':' hidden'}><ol class="full-answer">${fullAnswer(job).map(step=>`<li><span>${esc(step.title)}</span>${step.command?`<code>${esc(step.command)}</code>`:''}</li>`).join('')}</ol>`+
  `<p class="job-map-note">Reading the answer is not the same as doing it. Restart the job and type each step yourself while the answer stays open.</p><button id="answer-redo">Restart and do it myself</button></div>`;
}
function stuckMenu(job){
 return `<div class="still-stuck" role="group" aria-labelledby="stuck-heading"><h4 id="stuck-heading">Still stuck?</h4><div class="stuck-actions">`+
  `<button id="show-answer" aria-expanded="${answerShown}" aria-controls="full-answer">Show the full answer</button><button id="stuck-undo"${state.canUndo?'':' disabled'}>Undo last action</button><button id="stuck-restart">Restart job</button>`+
  `<a href="${esc(reportProblemUrl(job))}" target="_blank" rel="noopener noreferrer">Report a problem with this job ↗</a></div>${answerBox(job)}</div>`;
}
export function renderJob(){
 const job=state?.incident,panel=$('job-panel');
 $('workspace').classList.toggle('has-job',!!job);panel.hidden=!job;$('nav-report').hidden=!job;
 if(!job){last=lastJob=lastChecks=null;undone=[];answerShown=false;panel.replaceChildren();return;}
 trackChecks(job);
 if(lastJob!==job.id)last=null;
 if(job.resolved)recordDelivery(job);
 const level=job.hints.length,map=stateMap(state.views),[tone,label]=stampFor(job);
 panel.innerHTML=`<article class="job-ticket" aria-labelledby="job-title"><span class="label">Job ${job.number} · Little Leaf Books</span><h2 id="job-title" tabindex="-1">${esc(job.title)}</h2><p>${esc(job.ticket)}</p><h3 class="label">Done when Shared main has</h3><ul class="job-checks">${job.checks.map(check=>`<li><span class="box${check.ok?' ok':check.ok===null?' wait':''}" aria-hidden="true">${check.ok?'✓':check.ok===null?'…':''}</span><span>${esc(check.label)}<span class="sr-only">${check.ok?': true now':check.ok===null?': waiting for a teammate':': not yet'}</span></span></li>`).join('')}</ul>${undone.length&&!job.resolved?`<p class="off-track" role="status">Your last command undid: ${undone.map(name=>`<code>${esc(name)}</code>`).join(', ')}.<button id="off-track-undo"${state.canUndo?'':' disabled'}>Undo</button></p>`:''}<div class="job-foot"><span class="stamp ${tone}">${label}</span>${job.resolved?'<a class="ws-button" href="#/report">Read the job report</a>':''}</div></article>`+
 `<section class="job-map" aria-labelledby="map-heading"><h3 id="map-heading">State map</h3><p class="job-map-note">Highlighted rows changed with your last action.</p><dl>${map.map(([key,name,value])=>`<div class="${last&&last[key]!==value?'changed':''}"><dt>${name}</dt><dd>${esc(value)}</dd></div>`).join('')}</dl></section>`+
 `<section class="job-chat" aria-labelledby="chat-heading"><h3 id="chat-heading">Crew chat</h3><ol>${job.chat.map(message=>`<li class="chat-note chat-${message.from}">${who(message.from)}<p><b>${esc(CREW[message.from]?.[1]||message.from)}:</b> ${esc(message.text)}</p></li>`).join('')}</ol></section>`+
 `<section class="job-hints" aria-labelledby="hint-heading"><h3 id="hint-heading">Hints</h3>${job.hints.map((hint,index)=>`<p id="hint-${index+1}" tabindex="-1"><span class="label">Hint ${index+1}</span> ${esc(hint)}</p>`).join('')}${level<job.hintCount?`<button id="next-hint">${level?'Another hint':'Show a hint'} (${level+1} of ${job.hintCount})</button>${answerShown&&!job.resolved?answerBox(job):''}`:'<p class="job-map-note">That is every hint. The Manual has each command in detail.</p>'+(job.resolved?'':stuckMenu(job))}</section>`+
 `<p class="job-leave"><a href="#/jobs">Job board</a><button id="free-practice" class="text-button">Free practice</button><button id="restart-job" class="text-button">Restart job</button></p>`;
 last=Object.fromEntries(map.map(([key,,value])=>[key,value]));lastJob=job.id;
 const chat=panel.querySelector('.job-chat ol');chat.scrollTop=chat.scrollHeight;
}

$('job-panel').addEventListener('click',async event=>{
 const job=state?.incident;if(!job)return;
 if(event.target.closest('#next-hint')&&await api('/api/hint',{})){render();$('hint-'+state.incident.hints.length)?.focus();}
 if(event.target.closest('#free-practice')&&await api('/api/switch',{mission:'playground'})){render();$('command').focus();}
 if(event.target.closest('#show-answer')){
  if(answerShown){answerShown=false;render();$('show-answer')?.focus();}
  else if(confirm('Show every step and command for this job? Try the hints first if you can: working it out is how it sticks.')){answerShown=true;render();$('full-answer')?.focus();}
 }
 // The workspace Undo button already restores the playground and explains what happened.
 if(event.target.closest('#stuck-undo,#off-track-undo'))$('undo').click();
 // Same job id after a restart, so the answer stays open while the learner redoes it.
 if(event.target.closest('#answer-redo')&&await api('/api/incident',{id:job.id,fresh:true})){quietChecks();render();$('command').focus();return;}
 if(event.target.closest('#restart-job,#stuck-restart')&&confirm('Restart this job? Your work on it and the crew’s actions are reset.')){
  if(await api('/api/incident',{id:job.id,fresh:true})){quietChecks();render();$('job-title').focus();}
 }
});
