import {$} from '/js/dom.mjs';
import {api,feedback,showCommandFeedback} from '/js/api.mjs';
import {closeActionPanel,closeComparison,closeHelp,toggleHistory} from '/js/panels.mjs';
import {renderReference} from '/js/reference.mjs';
import {renderBoard} from '/js/board.mjs';
import {renderReport} from '/js/report.mjs';
import {quietChecks} from '/js/job.mjs';
import {drafts,initializing,set,state,view} from '/js/store.mjs';
import {jobCode,jobFromLink} from '/playground.mjs';
import {requestJSON} from '/connection.mjs';
import {render,restoreControls} from '/js/workspace.mjs';
import '/js/editor.mjs';
import '/js/terminal.mjs';
import '/js/layout.mjs';

// Report page errors to the server log (message and file:line only, at most 5 per visit).
let reported=0;
function reportError(message,where=''){
 if(reported++>=5)return;
 fetch('/api/client-error',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify({message:String(message).slice(0,300),where:String(where).slice(0,200)})}).catch(()=>{});
}
addEventListener('error',event=>reportError(event.message,`${event.filename}:${event.lineno}`));
addEventListener('unhandledrejection',event=>reportError(event.reason?.message||event.reason));

// After a server restart the old session is gone; offer to reopen the job from its start.
function offerJob(job){
 const button=document.createElement('button');button.type='button';button.className='command-suggest';
 button.textContent=`Reopen ${jobCode(job)} ${job.title} from the start`;
 button.addEventListener('click',async()=>{if(await api('/api/incident',{id:job.id,fresh:true})){quietChecks();render();location.hash='#/workspace';$('job-title')?.focus();}});
 $('command-effect').querySelector('strong').after(button);
}
$('reconnect').addEventListener('click',async()=>{
 const previous=state?.lessonId,job=state?.incident?{id:state.incident.id,number:state.incident.number,title:state.incident.title}:null,result=await api('/api/state');
 if(!result)return;
 if(!previous&&!await enterPlayground())return;
 set.snapshot=null;set.version='working';closeComparison();closeActionPanel();render();
 if(!$('commands-page').hidden)renderReference();
 const ended=previous&&previous!==state.lessonId;
 showCommandFeedback({summary:ended?'Connected to a new practice session.':'Reconnected to the actual Git state.',hint:ended?'The old session ended. Its commits and staging were not restored; old drafts remain separate. No action was retried.':'No action was retried. Inspect git status and the relevant diff before deciding what to do next.'});
 if(ended&&job&&state.incident?.id!==job.id)offerJob(job);
 if(!$('commands-page').hidden)$('commands-heading').focus();else(view().bare?$('output'):$('command')).focus();
});
export function currentPage(){const hash=location.hash;return hash.startsWith('#/commands')?'commands':hash.startsWith('#/workspace')?'workspace':hash.startsWith('#/jobs')?'jobs':hash.startsWith('#/report')?'report':'home';}
export async function enterPlayground(){
 if(state.mission==='playground'||currentPage()==='home')return true;
 return !!await api('/api/switch',{});
}
export async function ensureWorkspace(){
 if(state?.mission==='playground')return;
 if(initializing)return initializing;
 set.initializing=(async()=>{
  const initial=await api('/api/state');
  if(!initial)return;
  // A delayed response must not switch a legacy lesson after returning Home.
  if(!await enterPlayground())return;
  render();
  if(currentPage()==='workspace')feedback('Start in the terminal: type git status. Edit files when you need a change to track, then inspect, stage and commit it yourself.');
 })().finally(()=>{set.initializing=null;});
 return initializing;
}
export function showPage(focus=false){
 const page=currentPage(),reference=page==='commands',home=page==='home',board=page==='jobs',report=page==='report',away=reference||home||board||report;
 if(away){closeActionPanel();closeComparison();closeHelp();toggleHistory(false);}
 $('landing').hidden=!home;document.body.classList.toggle('is-home',home);
 $('commands-page').hidden=!reference;$('workspace').hidden=away;$('board-page').hidden=!board;$('report-page').hidden=!report;
 $('project-name').hidden=home;$('nav-how').hidden=!home;
 $('nav-workspace').textContent=home?'Open playground':'Workspace';
 for(const element of document.querySelectorAll('.workspace-bar,.project-actions,.coach'))element.hidden=away;
 document.querySelector('.status-bar').hidden=reference||home;
 for(const id of ['nav-workspace','guide-toggle','nav-jobs','nav-report'])$(id).removeAttribute('aria-current');
 if(board||report){$(board?'nav-jobs':'nav-report').setAttribute('aria-current','page');Promise.resolve(ensureWorkspace()).then(()=>report&&state?api('/api/state'):null).then(()=>{if(currentPage()==='jobs')renderBoard();if(currentPage()==='report')renderReport();if(focus)$(board?'board-heading':'report-heading').focus();});}
 if(reference){$('guide-toggle').setAttribute('aria-current','page');renderReference();if(focus)$('command-detail').querySelector('h2').focus();}
 else if(!home&&!board&&!report){$('nav-workspace').setAttribute('aria-current','page');if(focus&&state)(view().bare?$('output'):$('command')).focus();}
 else if(focus){
  const target=location.hash&&!location.hash.startsWith('#/')?document.getElementById(location.hash.slice(1)):null;
  if(target&&target.closest('#landing')){if(target.tagName==='DETAILS')target.open=true;target.setAttribute('tabindex','-1');target.focus({preventScroll:true});target.scrollIntoView({block:'start',behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth'});}
  else{window.scrollTo(0,0);$('home-heading').focus({preventScroll:true});}
 }
 document.title=home?'GitCraft | Make Git make sense':reference?'GitCraft | Commands':board?'GitCraft | Job board':report?'GitCraft | Job report':'GitCraft | Workspace';
 const skip=document.querySelector('.skip');skip.textContent=home?'Skip to introduction':reference?'Skip to command explanation':board?'Skip to jobs':report?'Skip to the report':'Skip to the terminal';skip.href=home?'#home-heading':reference?'#command-detail':board?'#board-heading':report?'#report-heading':'#command';
 if(!home&&!board&&!report)ensureWorkspace();
}

document.querySelector('.skip').addEventListener('click',event=>{event.preventDefault();(currentPage()==='home'?$('home-heading'):currentPage()==='commands'?$('command-detail').querySelector('h2'):currentPage()==='jobs'?$('board-heading'):currentPage()==='report'?$('report-heading'):state&&view().bare?$('output'):$('command')).focus();});
$('command-search').addEventListener('input',()=>renderReference({detail:false}));
window.addEventListener('hashchange',()=>showPage(true));
// Shared job links: /?job=LL-05 opens that job. The query is removed once it has been used.
const linked=new URLSearchParams(location.search).get('job');
restoreControls();
if(linked){
 history.replaceState(null,'','/#/workspace');
 showPage();
 Promise.resolve(ensureWorkspace()).then(async()=>{
  const {response,result}=await requestJSON('/api/incidents');
  const id=response.ok?jobFromLink('?job='+encodeURIComponent(linked),result.incidents):null;
  if(!id){feedback(`No job called ${linked} was found. Pick one from the job board.`);return;}
  // On failure api() has already explained what went wrong.
  if(await api('/api/incident',{id})){render();$('job-title')?.focus();}
 }).catch(()=>feedback('The linked job could not be opened. Pick it from the job board.'));
}else showPage();
