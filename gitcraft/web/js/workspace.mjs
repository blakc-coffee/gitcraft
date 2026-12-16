import {fileState,counts,shortRef} from '/playground.mjs';
import {api,feedback,showCommandFeedback} from '/js/api.mjs';
import {$,esc,names} from '/js/dom.mjs';
import {applyEditorControls,closeInspector,openFile,renderInspector,saveContent} from '/js/editor.mjs';
import {closeActionPanel,closeHelp,newBranch,panel,renderComparison,renderGraph,suggestCommand,syncPanels,toggleHistory} from '/js/panels.mjs';
import {actor,busy,commandHistory,drafts,file,hasDraft,needsReconnect,projectFiles,set,snapshot,state,transcripts,version,view} from '/js/store.mjs';
import {appendOutput} from '/js/terminal.mjs';
import {quietChecks,renderJob} from '/js/job.mjs';
import {renderGuide} from '/js/guide.mjs';
import {maybeStartTour} from '/js/tour.mjs';

export function restoreControls(){
 document.querySelectorAll('#workspace button,#workspace input,#workspace select,#workspace textarea,#actors button,.project-actions select,#action-panel button,#action-panel input,#action-panel select').forEach(el=>{el.disabled=busy||!state;});
 $('reconnect').hidden=!needsReconnect;$('reconnect').disabled=busy;
 if(!state){$('command').disabled=true;$('run-command').disabled=true;return;}
 const blocked=busy||needsReconnect;
 $('undo').disabled=blocked||!state.canUndo;
 const bare=view().bare,total=counts(view());
 for(const id of ['new-branch','branch','share-toggle'])$(id).disabled=blocked||bare;
 $('command').disabled=blocked||bare;$('run-command').disabled=blocked||bare;
 $('preview-toggle').disabled=busy||bare||!!snapshot||version!=='working';
 document.querySelectorAll('[data-reference-example]').forEach(button=>{button.disabled=blocked||bare;});
 if(!$('inspector').hidden)applyEditorControls();
}
export function renderFiles(){
 const current=view(),total=counts(current);
 $('file-tabs').innerHTML=projectFiles().map(name=>{const status=current.bare?null:fileState(current.files[name]);return `<button data-tab-file="${name}" aria-pressed="${file===name}"${status?` title="${status.label}"`:''}>${name}${status&&(status.working||status.prepared)?`<span class="tab-dot" aria-hidden="true"> ·</span><span class="sr-only"> (${status.label})</span>`:''}</button>`;}).join('');
 $('flow').innerHTML=current.bare?'<span>Shared repository</span><strong>Snapshots and branch names, without a working folder.</strong>':`<div class="${total.working?'active':''}"><strong>Working files</strong><span>${total.working} unstaged change${total.working===1?'':'s'}</span></div><span class="flow-arrow" aria-hidden="true">→</span><div class="${total.prepared?'active':''}"><strong>Staged</strong><span>${total.prepared} file${total.prepared===1?'':'s'}</span></div><span class="flow-arrow" aria-hidden="true">→</span><span><strong>Known snapshots</strong>${current.graph.commits.length}${current.graph.truncated?'+':''} saved version${current.graph.commits.length===1?'':'s'}</span>`;
}
export function render(){renderWorkspace();renderJob();renderGuide();maybeStartTour();}
function renderWorkspace(){
 if(!state.views[actor])set.actor='you';
 if(!projectFiles().includes(file))set.file=projectFiles()[0];
 const current=view();$('project-name').textContent=state.mission==='playground'?'little-leaf-books · practice project':'Practice project';
 
 $('compare-toggle').hidden=!state.views.sam||!state.views.origin;
 document.querySelectorAll('[data-actor]').forEach(button=>{button.hidden=!state.views[button.dataset.actor];button.setAttribute('aria-pressed',String(button.dataset.actor===actor));});
 $('workspace-note').textContent=current.bare?'Lab observation: the actual shared repository.':actor==='sam'?'Dohn Joe’s independent copy. Your copy stays separate.':'Your independent copy. Shared changes arrive only when you fetch.';
 const branches=current.graph.refs.filter(ref=>ref.name.startsWith('refs/heads/')).map(ref=>shortRef(ref.name));
 $('branch').innerHTML=branches.map(branch=>`<option value="${esc(branch)}">${esc(branch)}</option>`).join('');$('branch').value=current.branch;
 $('branch-description').textContent=current.bare?'Shared is a bare repository, with no working folder.':`Viewing ${names[actor].toLowerCase()} on ${current.branch||'detached HEAD'}.`;
 $('prompt').textContent=actor+':'+(current.branch||'shared')+' $';$('loading').hidden=true;
 if(snapshot&&!current.graph.commits.some(commit=>commit.id===snapshot.commit)){set.snapshot=null;set.version='working';}
 renderFiles();if(!$('history-panel').hidden)renderGraph();
 if(!$('inspector').hidden)renderInspector();
 renderComparison();
 const output=transcripts[actor];$('output').textContent=output||'Your terminal is ready. Type git status and press Enter.\nThis runs native Git in the selected practice repository.\n\nPractice ends when the local server stops. Browser drafts are not a backup of commits.';
 syncPanels();
 restoreControls();
}
export function setActor(next){set.actor=next;set.historyCursor=commandHistory[actor].length;$('command').value='';set.snapshot=null;set.version='working';closeInspector();closeActionPanel();render();showCommandFeedback({summary:'Viewing '+names[actor]+'.',hint:view().bare?'Shared holds published commits and has no working files. Neither local copy was refreshed.':'Switching views did not fetch, merge or run a command. The other workspace stayed separate.'});}
document.querySelectorAll('[data-actor]').forEach(button=>button.addEventListener('click',()=>setActor(button.dataset.actor)));
$('branch').addEventListener('change',async()=>{suggestCommand('git switch '+$('branch').value);$('branch').value=view().branch;});
$('undo').addEventListener('click',async()=>{const result=await api('/api/undo',{});if(result){set.snapshot=null;quietChecks();appendOutput('Undo playground action',result);render();showCommandFeedback({summary:'Restored the whole playground to before its last action.',hint:hasDraft()?'Your unsaved browser draft was kept.':'Files, staging, branch positions and Shared were restored.'});}});
document.querySelectorAll('[data-experiment]').forEach(button=>button.addEventListener('click',()=>{$('help-panel').hidden=true;$('help-toggle').setAttribute('aria-expanded','false');const kind=button.dataset.experiment;if(kind==='branch')newBranch();if(kind==='sam'&&state.views.sam){setActor('sam');openFile('index.html');}}));
$('reset').addEventListener('click',()=>{panel('<h2>Reset this playground?</h2><p>This returns all its workspaces and Shared to the starting point. You can Undo the reset.</p><button id="confirm-reset">Reset playground</button> <button data-close-panel>Keep exploring</button>',$('reset'));$('help-panel').hidden=true;$('help-toggle').setAttribute('aria-expanded','false');$('confirm-reset').addEventListener('click',async()=>{const result=await api('/api/restore',{});if(result){set.snapshot=null;quietChecks();closeActionPanel();render();showCommandFeedback({summary:'The playground is back at its starting point.',hint:'Undo can restore the state before this reset. Browser drafts were kept.'});}});});
document.addEventListener('keydown',event=>{if((event.ctrlKey||event.metaKey)&&event.key.toLowerCase()==='s'){event.preventDefault();if(!$('workspace').hidden&&!$('inspector').inert&&state&&!busy&&!needsReconnect&&!view().bare&&!snapshot&&version==='working'&&hasDraft())saveContent($('source').value);}if(event.key==='Escape'){if(!$('action-panel').hidden)closeActionPanel(true);else if(!$('help-panel').hidden){closeHelp(true);}else if(!$('history-panel').hidden){toggleHistory(false);$('history-toggle').focus();}}});
window.addEventListener('resize',()=>{syncPanels();if(state&&!$('history-panel').hidden)renderGraph();});
