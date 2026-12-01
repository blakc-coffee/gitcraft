import {shortRef,graphLayout,helpTopics,compareWorkspaces} from '/playground.mjs';
import {api,feedback,showCommandFeedback} from '/js/api.mjs';
import {$,esc,names} from '/js/dom.mjs';
import {renderInspector} from '/js/editor.mjs';
import {actionTrigger,actor,busy,compareBranch,drafts,file,set,snapshot,state,view} from '/js/store.mjs';

export function syncPanels(){
 const comparison=!$('compare-panel').hidden,action=!$('action-panel').hidden;
 const right=!$('help-panel').hidden||!$('history-panel').hidden;
 $('inspector').inert=comparison||action||$('workspace').classList.contains('files-open')||(right&&innerWidth<=700);
 $('console-panel').inert=comparison||action||right;
 document.querySelector('.files-panel').inert=comparison||action||right;
}
export function closeComparison(focus=false){
 $('compare-panel').hidden=true;$('compare-toggle').setAttribute('aria-expanded','false');
 syncPanels();
 if(focus)$('compare-toggle').focus();
}
export function renderComparison(){
 if($('compare-panel').hidden||!state)return;
 const comparison=compareWorkspaces(state.views,compareBranch);set.compareBranch=comparison.branch;
 $('compare-branch').innerHTML=comparison.branches.map(branch=>`<option value="${esc(branch)}">${esc(branch)}</option>`).join('');$('compare-branch').value=compareBranch;
 const relation={same:'Same commit as Shared',different:'Different commit from Shared',unpublished:'Not published to Shared',missing:'No branch here'};
 const memory={same:'Matches Shared now',different:'Differs from Shared now',unknown:'No remembered ref',removed:'Branch is no longer on Shared'};
 const commit=entry=>`<strong>${esc(entry.message)}</strong>${entry.id?`<code>${esc(entry.id.slice(0,7))}</code>`:''}`;
 $('compare-content').innerHTML=`<p class="compare-summary">${esc(comparison.summary)}</p><div class="compare-table-wrap"><table class="compare-table"><caption>Saved branch positions · ${esc(compareBranch)}</caption><thead><tr><th scope="col">State</th>${comparison.copies.map(copy=>`<th scope="col">${names[copy.actor]}</th>`).join('')}</tr></thead><tbody><tr><th scope="row">Latest commit</th>${comparison.copies.map(copy=>`<td>${commit(copy.commit)}<span class="compare-relation">${copy.actor==='origin'?'Published here':relation[copy.relation]}</span></td>`).join('')}</tr><tr><th scope="row">Remembered Shared<br><small>origin/${esc(compareBranch)}</small></th>${comparison.copies.map(copy=>`<td>${copy.actor==='origin'?'<span>Shared has no local copy to refresh.</span>':`${copy.remembered.id?`<code>${esc(copy.remembered.id.slice(0,7))}</code>`:''}<span>${memory[copy.memory]}</span>`}</td>`).join('')}</tr></tbody></table></div><section class="compare-working"><h3>Uncommitted work</h3><p>These belong to each person’s current checkout. Saving or staging them does not publish them.</p>${comparison.copies.filter(copy=>copy.actor!=='origin').map(copy=>{const current=state.views[copy.actor],draftCount=Object.keys(current.files).filter(name=>{const key=[state.lessonId,copy.actor,current.branch,name].join(':');return Object.hasOwn(drafts,key)&&drafts[key]!==current.files[name].working;}).length;return `<div class="compare-person"><h4>${names[copy.actor]} <span>on ${esc(copy.branch||'detached HEAD')}</span></h4>${copy.files.length?`<ul>${copy.files.map(file=>`<li><code>${esc(file.name)}</code><span>${file.conflict?'Merge needs resolution':[file.working?'Unstaged edits':'',file.staged?'Staged content':''].filter(Boolean).join(' · ')}</span></li>`).join('')}</ul>`:'<p>No saved file changes.</p>'}${draftCount?`<p class="compare-draft">${draftCount} unsaved browser draft${draftCount===1?'':'s'} · Git cannot see ${draftCount===1?'it':'them'} yet.</p>`:''}</div>`;}).join('')}<p class="compare-shared-note">Shared stores commits. It has no working files or staging area.</p></section>`;
 const region=$('compare-content').querySelector('.compare-table-wrap');region.tabIndex=0;region.setAttribute('role','region');region.setAttribute('aria-label','Saved branch positions. Scroll horizontally to compare all workspaces.');
 const hint=document.createElement('p');hint.className='compare-scroll-note';hint.textContent='Scroll sideways to compare all three copies.';region.before(hint);
}
export function openComparison(){
 if(!state||busy)return;
 toggleHistory(false);$('help-panel').hidden=true;$('help-toggle').setAttribute('aria-expanded','false');
 $('workspace').classList.remove('files-open');$('files-toggle').setAttribute('aria-expanded','false');closeActionPanel();
 $('compare-panel').hidden=false;$('compare-toggle').setAttribute('aria-expanded','true');
 syncPanels();
 renderComparison();$('compare-heading').focus({preventScroll:true});
}
export function suggestCommand(command){closeActionPanel();closeHelp();toggleHistory(false);$('command').value=command;$('command').focus();showCommandFeedback({summary:'Command placed in the prompt.',hint:'Read it, edit it if needed, then press Enter to execute.'});}
export function renderGraph(){
 const current=view(),commits=current.graph.commits,layout=graphLayout(commits);
 const graph=$('graph'),width=Math.max(layout.width,$('canvas').clientWidth-24),offset=(width-layout.width)/2;
 graph.style.width=width+'px';graph.style.height=layout.height+'px';graph.replaceChildren();
 const paths=layout.edges.map(edge=>{const a={x:edge.start.x+offset,y:edge.start.y},b={x:edge.end.x+offset,y:edge.end.y};return `<path class="graph-edge" d="M${a.x},${a.y+14} C${a.x},${a.y+60} ${b.x},${b.y-60} ${b.x},${b.y-15}"/>`;}).join('');
 const svg=document.createElementNS('http://www.w3.org/2000/svg','svg');svg.setAttribute('width',width);svg.setAttribute('height',layout.height);svg.setAttribute('aria-hidden','true');svg.innerHTML=paths;graph.append(svg);
 for(const commit of commits){
  const node=document.createElement('button'),point=layout.positions.get(commit.id),refs=current.graph.refs.filter(ref=>ref.target===commit.id);
  const isHead=commit.id===current.head;
  node.className='commit-node'+(isHead?' current':'')+(snapshot?.commit===commit.id?' selected':'');
  node.style.left=(point.x+offset-17)+'px';node.style.top=(point.y-17)+'px';node.dataset.commit=commit.id;
  node.setAttribute('aria-label',`Inspect snapshot ${commit.id.slice(0,7)}: ${commit.message}, by ${commit.author}${isHead?', current HEAD':''}${refs.length?', branches '+refs.map(ref=>shortRef(ref.name)).join(', '):''}`);
  node.setAttribute('aria-pressed',String(snapshot?.commit===commit.id));
  node.innerHTML=`<span class="commit-labels">${isHead?'<span class="ref-tag head">HEAD</span>':''}${refs.map(ref=>`<span class="ref-tag ${ref.name.startsWith('refs/remotes/')?'remote':''}">${esc(shortRef(ref.name))}</span>`).join('')}</span><span class="commit-circle" aria-hidden="true"></span><span class="commit-message">${esc(commit.message)}</span><span class="commit-meta">${commit.id.slice(0,7)} · ${esc(commit.author)}</span>`;
  graph.append(node);
 }
 $('graph-text').innerHTML='<ol>'+commits.map(commit=>`<li><strong>${esc(commit.message)}</strong> (${commit.id.slice(0,7)}), by ${esc(commit.author)}. ${commit.parents.length?'Parents: '+commit.parents.map(id=>id.slice(0,7)).join(', '):'Starting snapshot.'} ${current.graph.refs.filter(ref=>ref.target===commit.id).map(ref=>esc(shortRef(ref.name))).join(', ')}</li>`).join('')+'</ol>'+(current.graph.truncated?'<p>Showing the 60 most recent known snapshots.</p>':'');
}
export function toggleHistory(open){
 if(open)closeComparison();
 if(open){closeHelp();closeFiles();closeActionPanel();}
 $('history-panel').hidden=!open;$('history-toggle').setAttribute('aria-expanded',String(open));
 syncPanels();
 if(open){renderGraph();$('history-title').focus({preventScroll:true});}
}
export async function inspectCommit(id){
 const result=await api('/api/snapshot',{actor,commit:id});if(!result)return;
 set.snapshot=result;$('help-panel').hidden=true;$('help-toggle').setAttribute('aria-expanded','false');$('inspector').hidden=false;renderInspector();renderGraph();$('inspector-title').focus({preventScroll:true});
}
export function showHelp(topic){
 closeComparison();
 toggleHistory(false);closeFiles();closeActionPanel();
 $('help-panel').hidden=false;$('help-toggle').setAttribute('aria-expanded','true');
 syncPanels();
 $('help-heading').focus({preventScroll:true});
 if(topic){const entry=$('help-topics').querySelector(`[data-topic="${topic}"]`);if(entry){entry.open=true;entry.scrollIntoView({block:'nearest'});}}
}
export function closeHelp(focus=false){$('help-panel').hidden=true;$('help-toggle').setAttribute('aria-expanded','false');syncPanels();if(focus)$('help-toggle').focus();}
export function closeFiles(focus=false){$('workspace').classList.remove('files-open');$('files-toggle').setAttribute('aria-expanded','false');syncPanels();if(focus)$('files-toggle').focus();}
export function panel(html,trigger=$('share-toggle')){closeComparison();closeHelp();closeFiles();toggleHistory(false);closeActionPanel();set.actionTrigger=trigger;$('action-panel').innerHTML=html;$('action-panel').querySelector('h2').id='action-heading';$('action-panel').hidden=false;actionTrigger.setAttribute('aria-expanded','true');syncPanels();$('action-panel').querySelector('input,button,select')?.focus();}
export function closeActionPanel(focus=false){$('action-panel').hidden=true;actionTrigger?.setAttribute('aria-expanded','false');syncPanels();if(focus){const target=actionTrigger?.isConnected&&!actionTrigger.closest('[hidden]')?actionTrigger:$('help-toggle');target.focus();}}
export function newBranch(){
 if(view().bare)return;
 panel(`<h2>New branch command</h2><p>A branch starts at your current commit. This helper fills the terminal; you decide when to run it.</p><form id="branch-form"><label for="branch-name">Branch name<input id="branch-name" placeholder="For example: book-list" maxlength="32" autocomplete="off"></label><button class="primary" type="submit">Put in terminal</button><button type="button" data-close-panel>Cancel</button></form>`,$('new-branch'));
 $('branch-form').addEventListener('submit',async event=>{event.preventDefault();const name=$('branch-name').value.trim();if(!/^[A-Za-z][A-Za-z0-9_-]{0,31}$/.test(name)){feedback('Use a short branch name beginning with a letter, with letters, numbers, hyphens or underscores.');$('branch-name').focus();return;}suggestCommand('git switch -c '+name);closeActionPanel();});$('branch-name').focus();
}
export function exchange(){
 if(view().bare)return;
 const current=view(),targets=current.graph.refs.filter(ref=>ref.name.startsWith('refs/heads/')||ref.name.startsWith('refs/remotes/')).map(ref=>shortRef(ref.name)).filter(name=>name!==current.branch);
 const hasRemote=!!state.views.origin;
 panel(`<h2>Share and combine work</h2><p>Choose a command to put in the terminal. Nothing runs until you submit it.</p><div class="exchange-buttons">${hasRemote?'<button data-exchange="fetch">Suggest fetch</button><button data-exchange="push">Suggest push</button>':''}<button data-close-panel>Close</button></div>${targets.length?`<form id="merge-form"><label for="merge-target">Merge into ${esc(current.branch)}<select id="merge-target">${targets.map(name=>`<option>${esc(name)}</option>`).join('')}</select></label><button type="submit">Put merge in terminal</button></form>`:'<p>Create another branch to explore merging.</p>'}`);
 const merge=$('merge-form');if(merge)merge.addEventListener('submit',async event=>{event.preventDefault();suggestCommand('git merge '+$('merge-target').value);closeActionPanel();});
}
$('compare-toggle').addEventListener('click',()=>{$('compare-panel').hidden?openComparison():closeComparison(true);});
$('close-compare').addEventListener('click',()=>closeComparison(true));
$('compare-branch').addEventListener('change',()=>{set.compareBranch=$('compare-branch').value;renderComparison();});
document.addEventListener('keydown',event=>{if(event.key==='Escape'&&!$('compare-panel').hidden)closeComparison(true);});
$('prepared').addEventListener('click',event=>{const button=event.target.closest('[data-unstage]');if(button)suggestCommand('git restore --staged '+button.dataset.unstage);});
$('graph').addEventListener('click',event=>{const button=event.target.closest('[data-commit]');if(button)inspectCommit(button.dataset.commit);});
$('new-branch').addEventListener('click',()=>{if(!$('action-panel').hidden&&actionTrigger===$('new-branch'))closeActionPanel(true);else newBranch();});
$('share-toggle').addEventListener('click',()=>{$('action-panel').hidden||actionTrigger!==$('share-toggle')?exchange():closeActionPanel(true);});
$('action-panel').addEventListener('click',event=>{if(event.target.closest('[data-close-panel]'))closeActionPanel(true);const kind=event.target.closest('[data-exchange]')?.dataset.exchange;if(kind==='fetch')suggestCommand('git fetch origin');if(kind==='push')suggestCommand('git push -u origin '+view().branch);});
$('history-toggle').addEventListener('click',()=>toggleHistory($('history-panel').hidden));
$('close-history').addEventListener('click',()=>{toggleHistory(false);$('history-toggle').focus();});
$('help-toggle').addEventListener('click',()=>{if($('help-panel').hidden)showHelp();else closeHelp(true);});
$('close-help').addEventListener('click',()=>closeHelp(true));
$('files-help').addEventListener('click',()=>showHelp('files'));$('stage-help').addEventListener('click',()=>showHelp('stage'));
$('help-topics').innerHTML=Object.entries(helpTopics).map(([id,topic])=>`<details data-topic="${id}"><summary>${esc(topic.title)}</summary><p>${esc(topic.text)}</p>${topic.command?`<code>${esc(topic.command)}</code>`:''}</details>`).join('');
$('graph-text-toggle').addEventListener('click',()=>{const open=$('graph-text').hidden;$('graph-text').hidden=!open;$('graph-text-toggle').setAttribute('aria-expanded',String(open));});
$('files-toggle').addEventListener('click',()=>{if($('workspace').classList.contains('files-open')){closeFiles(true);return;}closeComparison();closeHelp();toggleHistory(false);closeActionPanel();$('workspace').classList.add('files-open');$('files-toggle').setAttribute('aria-expanded','true');syncPanels();$('files-heading').focus({preventScroll:true});});
$('close-files').addEventListener('click',()=>closeFiles(true));
