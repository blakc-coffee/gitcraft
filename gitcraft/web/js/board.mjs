// Job board: tickets from the crew. Any job can be taken in any order.
import {$,esc} from '/js/dom.mjs';
import {requestJSON} from '/connection.mjs';
import {api} from '/js/api.mjs';
import {CREW} from '/js/job.mjs';
import {render} from '/js/workspace.mjs';
import {clearProgress,loadProgress} from '/js/progress.mjs';

const AREAS={sharing:'Sharing',conflict:'Conflicts',undo:'Undo',history:'History'};
const STAMPS={new:['open','OPEN'],open:['hold','IN PROGRESS'],resolved:['done','DONE']};
let filter='all';

export async function renderBoard(){
 const list=$('job-list');
 let jobs;
 try{
  const {response,result}=await requestJSON('/api/incidents');
  if(!response.ok)throw new Error(result.error||'');
  jobs=result.incidents;
 }catch(error){list.innerHTML=`<li class="board-empty">The job board could not load. ${esc(error.message)} Refresh to reconnect.</li>`;return;}
 document.querySelectorAll('[data-filter]').forEach(button=>button.setAttribute('aria-pressed',String(button.dataset.filter===filter)));
 const saved=loadProgress().jobs;
 // A job delivered in an earlier session shows as done until it is taken again in this one.
 for(const job of jobs)if(job.status==='new'&&saved[job.id])job.status='resolved';
 renderProgress(jobs,saved);
 const shown=jobs.filter(job=>filter==='all'||(filter==='first'?job.goodFirst:job.areas.includes(filter)));
 $('board-count').textContent=`${shown.length} of ${jobs.length} jobs shown`;
 list.innerHTML=shown.map(job=>{const [tone,label]=STAMPS[job.status]||STAMPS.new;return `<li><button class="tag tag-${job.status}" data-job="${esc(job.id)}">${job.goodFirst?'<span class="first">good first job</span>':''}<span class="label">LL-${String(job.number).padStart(2,'0')} · from ${esc(CREW[job.from]?.[1]||job.from)}</span><span class="tag-title">${esc(job.title)}</span><span class="tag-text">${esc(job.ticket)}</span><span class="tag-foot">${job.areas.map(area=>`<span class="area">${esc(AREAS[area]||area)}</span>`).join('')}<span class="stamp ${tone}">${label}</span></span></button></li>`;}).join('')||'<li class="board-empty">No jobs match this filter.</li>';
}

function renderProgress(jobs,saved){
 const delivered=jobs.filter(job=>saved[job.id]).length;
 $('progress-count').textContent=`${delivered} of ${jobs.length} jobs delivered`;
 $('progress-clear').hidden=!delivered;
}

$('progress-clear').addEventListener('click',()=>{if(confirm('Clear the progress saved in this browser? Jobs open in this session are not affected.')){clearProgress();renderBoard();}});
$('board-filters').addEventListener('click',event=>{const button=event.target.closest('[data-filter]');if(!button)return;filter=button.dataset.filter;renderBoard();});
$('job-list').addEventListener('click',async event=>{
 const id=event.target.closest('[data-job]')?.dataset.job;
 if(!id)return;
 if(await api('/api/incident',{id})){render();location.hash='#/workspace';}
});
