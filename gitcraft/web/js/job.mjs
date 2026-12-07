// Bench job panel: ticket tag, live state map, crew chat and the 3-level hint ladder.
import {$,esc} from '/js/dom.mjs';
import {api} from '/js/api.mjs';
import {counts} from '/playground.mjs';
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

let last=null,lastJob=null;
export function renderJob(){
 const job=state?.incident,panel=$('job-panel');
 $('workspace').classList.toggle('has-job',!!job);panel.hidden=!job;$('nav-report').hidden=!job;
 if(!job){last=lastJob=null;panel.replaceChildren();return;}
 if(lastJob!==job.id)last=null;
 if(job.resolved)recordDelivery(job);
 const level=job.hints.length,map=stateMap(state.views),[tone,label]=stampFor(job);
 panel.innerHTML=`<article class="job-ticket" aria-labelledby="job-title"><span class="label">Job ${job.number} · Little Leaf Books</span><h2 id="job-title" tabindex="-1">${esc(job.title)}</h2><p>${esc(job.ticket)}</p><h3 class="label">Done when Shared main has</h3><ul class="job-checks">${job.checks.map(check=>`<li><span class="box${check.ok?' ok':check.ok===null?' wait':''}" aria-hidden="true">${check.ok?'✓':check.ok===null?'…':''}</span><span>${esc(check.label)}<span class="sr-only">${check.ok?': true now':check.ok===null?': waiting for a teammate':': not yet'}</span></span></li>`).join('')}</ul><div class="job-foot"><span class="stamp ${tone}">${label}</span>${job.resolved?'<a class="ws-button" href="#/report">Read the job report</a>':''}</div></article>`+
 `<section class="job-map" aria-labelledby="map-heading"><h3 id="map-heading">State map</h3><p class="job-map-note">Highlighted rows changed with your last action.</p><dl>${map.map(([key,name,value])=>`<div class="${last&&last[key]!==value?'changed':''}"><dt>${name}</dt><dd>${esc(value)}</dd></div>`).join('')}</dl></section>`+
 `<section class="job-chat" aria-labelledby="chat-heading"><h3 id="chat-heading">Crew chat</h3><ol>${job.chat.map(message=>`<li class="chat-note chat-${message.from}">${who(message.from)}<p><b>${esc(CREW[message.from]?.[1]||message.from)}:</b> ${esc(message.text)}</p></li>`).join('')}</ol></section>`+
 `<section class="job-hints" aria-labelledby="hint-heading"><h3 id="hint-heading">Hints</h3>${job.hints.map((hint,index)=>`<p id="hint-${index+1}" tabindex="-1"><span class="label">Hint ${index+1}</span> ${esc(hint)}</p>`).join('')}${level<job.hintCount?`<button id="next-hint">${level?'Another hint':'Show a hint'} (${level+1} of ${job.hintCount})</button>`:'<p class="job-map-note">That is every hint. The Manual has each command in detail.</p>'}</section>`+
 `<p class="job-leave"><a href="#/jobs">Job board</a><button id="free-practice" class="text-button">Free practice</button><button id="restart-job" class="text-button">Restart job</button></p>`;
 last=Object.fromEntries(map.map(([key,,value])=>[key,value]));lastJob=job.id;
 const chat=panel.querySelector('.job-chat ol');chat.scrollTop=chat.scrollHeight;
}

$('job-panel').addEventListener('click',async event=>{
 const job=state?.incident;if(!job)return;
 if(event.target.closest('#next-hint')&&await api('/api/hint',{})){render();$('hint-'+state.incident.hints.length)?.focus();}
 if(event.target.closest('#free-practice')&&await api('/api/switch',{mission:'playground'})){render();$('command').focus();}
 if(event.target.closest('#restart-job')&&confirm('Restart this job? Your work on it and the crew’s actions are reset.')){
  if(await api('/api/incident',{id:job.id,fresh:true})){render();$('job-title').focus();}
 }
});
