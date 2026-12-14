// Job board: tickets from the crew. Any job can be taken in any order; levels suggest a learning path.
import {$,esc} from '/js/dom.mjs';
import {requestJSON} from '/connection.mjs';
import {api} from '/js/api.mjs';
import {CREW} from '/js/job.mjs';
import {render} from '/js/workspace.mjs';
import {jobCode,recommendedJob} from '/playground.mjs';
import {clearProgress,exportProgress,importProgress,loadProgress} from '/js/progress.mjs';

const AREAS={sharing:'Sharing',conflict:'Conflicts',undo:'Undo',history:'History'};
const STAMPS={new:['open','OPEN'],open:['hold','IN PROGRESS'],resolved:['done','DONE']};
const LEVELS={1:['Starter','Everyday sharing, your first conflict, stash and tags.'],2:['Core','Harder conflicts and undoing mistakes safely.'],3:['Advanced','Broken builds, rewritten history and leaked secrets.']};
let filter='all';
const code=jobCode;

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
 // The server sends jobs in learning-path order (level, then number); the first unfinished one is next.
 const next=recommendedJob(jobs,saved);
 renderNext(next,jobs.length);
 const shown=jobs.filter(job=>filter==='all'||(filter==='first'?job.goodFirst:job.areas.includes(filter)));
 $('board-count').textContent=`${shown.length} of ${jobs.length} jobs shown`;
 list.innerHTML=shown.map((job,index)=>{const [tone,label]=STAMPS[job.status]||STAMPS.new;
  const head=filter==='all'&&job.level!==shown[index-1]?.level&&LEVELS[job.level]?`<li class="level-head"><h2>Level ${job.level} · ${LEVELS[job.level][0]}</h2><p>${LEVELS[job.level][1]}</p></li>`:'';
  const badge=job===next?'<span class="first next">recommended next</span>':job.goodFirst?'<span class="first">good first job</span>':'';
  return `${head}<li><button class="tag tag-${job.status}" data-job="${esc(job.id)}">${badge}<span class="label">${code(job)} · from ${esc(CREW[job.from]?.[1]||job.from)}</span><span class="tag-title">${esc(job.title)}</span><span class="tag-text">${esc(job.ticket)}</span><span class="tag-foot">${job.areas.map(area=>`<span class="area">${esc(AREAS[area]||area)}</span>`).join('')}<span class="stamp ${tone}">${label}</span></span></button></li>`;}).join('')||'<li class="board-empty">No jobs match this filter.</li>';
}

function renderNext(next,total){
 const box=$('board-next');
 box.innerHTML=next?`<span>Recommended next</span><button data-job="${esc(next.id)}">${code(next)} · ${esc(next.title)} <span aria-hidden="true">→</span></button>`:`<span>All ${total} jobs delivered.</span> Take any job again to practise with fewer hints.`;
}

function renderProgress(jobs,saved){
 const delivered=jobs.filter(job=>saved[job.id]).length;
 $('progress-count').textContent=`${delivered} of ${jobs.length} jobs delivered`;
 $('progress-clear').hidden=!delivered;
}

$('progress-clear').addEventListener('click',()=>{if(confirm('Clear the progress saved in this browser? Jobs open in this session are not affected.')){clearProgress();renderBoard();}});
$('progress-copy').addEventListener('click',async()=>{
 const value=exportProgress(),field=$('progress-code'),status=$('progress-move-status');
 field.value=value;
 try{await navigator.clipboard.writeText(value);status.textContent='Code copied. Paste it on the job board in the other browser.';}
 catch{field.select();status.textContent='Copy the selected code, then paste it on the job board in the other browser.';}
});
$('progress-import').addEventListener('click',()=>{
 const changed=importProgress($('progress-code').value),status=$('progress-move-status');
 status.textContent=changed<0?'That is not a GitCraft progress code. Copy the whole code, starting with GC1.':changed?`Imported ${changed} job${changed===1?'':'s'}.`:'Nothing new: this browser already has that progress.';
 if(changed>0)renderBoard();
});
$('board-next').addEventListener('click',async event=>{
 const id=event.target.closest('[data-job]')?.dataset.job;
 if(id&&await api('/api/incident',{id})){render();location.hash='#/workspace';}
});
$('board-filters').addEventListener('click',event=>{const button=event.target.closest('[data-filter]');if(!button)return;filter=button.dataset.filter;renderBoard();});
$('job-list').addEventListener('click',async event=>{
 const id=event.target.closest('[data-job]')?.dataset.job;
 if(!id)return;
 if(await api('/api/incident',{id})){render();location.hash='#/workspace';}
});
