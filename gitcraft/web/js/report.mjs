// Job report: post-incident review written from the real event log and graphs.
import {$,esc} from '/js/dom.mjs';
import {state} from '/js/store.mjs';
import {stampFor,who} from '/js/job.mjs';
import {jobCode,parSummary} from '/playground.mjs';

const AUTHORS={Learner:'you','Dohn Joe':'sam',Priya:'priya'};

function graphList(graph,caption){
 if(!graph)return `<figure class="mini-graph"><figcaption>${caption}</figcaption><p>Not recorded.</p></figure>`;
 const labels={};
 for(const ref of graph.refs){const name=ref.name.replace(/^refs\/(heads|remotes)\//,'');(labels[ref.target]??=[]).push(name);}
 return `<figure class="mini-graph"><figcaption>${caption}</figcaption><ol>${graph.commits.slice(0,10).map(commit=>`<li class="${commit.parents.length>1?'merge':''}">${who(AUTHORS[commit.author]||'team')}<code>${esc(commit.id.slice(0,7))}</code><span>${esc(commit.message)}${commit.parents.length>1?' <em>(merge)</em>':''}</span>${(labels[commit.id]||[]).map(name=>`<span class="ref">${esc(name)}</span>`).join('')}</li>`).join('')}</ol>${graph.commits.length>10?'<p class="job-map-note">Older commits not shown.</p>':''}</figure>`;
}

const checks=job=>`<ul class="job-checks">${job.checks.map(check=>`<li><span class="box${check.ok?' ok':''}" aria-hidden="true">${check.ok?'✓':''}</span><span>${esc(check.label)}<span class="sr-only">${check.ok?': passed':': not yet'}</span></span></li>`).join('')}</ul>`;

// Repeating the job on a real repository turns practice into something worth putting on a CV.
function forReal(job){
 const commands=job.path.map(step=>step.command).filter(Boolean);
 return `<section class="report-card for-real" aria-labelledby="real-heading"><h3 id="real-heading">Do it for real</h3><ol>
<li>Create a free repository on <a href="https://github.com/new" target="_blank" rel="noopener noreferrer">GitHub</a> with a README, and clone it into two folders: one is you, the other plays your teammate.</li>
<li>Recreate the situation from the ticket: make the teammate’s change in the second folder and push it first.</li>
<li>In your folder, solve it with the same commands:${commands.length?`<span class="real-commands">${commands.map(command=>`<code>${esc(command)}</code>`).join('')}</span>`:''}</li>
<li>Open the repository on GitHub and check the history matches what this report shows.</li></ol></section>`;
}

// Explaining a fix in your own words before reading the team's version helps it stick.
// The note stays in this browser only.
const noteKey=job=>'gitcraft-explain-'+job.id;
function savedNote(job){try{return localStorage.getItem(noteKey(job))||'';}catch{return '';}}
function explainCard(job){
 const note=savedNote(job),{used,par,model}=parSummary(job);
 const count=`<p class="par-line">You ran <b>${used}</b> Git command${used===1?'':'s'}. The model solution uses <b>${par}</b>${model.length?`: ${model.map(command=>`<code>${esc(command)}</code>`).join(' ')}`:''}. Extra commands that look around, such as <code>git status</code>, are a good habit, not a mistake.</p>`;
 const ask=note?`<p class="explain-saved"><b>Your explanation:</b> ${esc(note)}</p>`:
  `<form id="explain-form" class="explain-form"><label for="explain-text">In one line, why did your fix work?</label><textarea id="explain-text" rows="2" maxlength="400" required></textarea><span class="explain-actions"><button type="submit" class="ws-button">Save and compare</button><button type="button" id="explain-skip" class="text-button">Skip</button></span></form>`;
 return `<section class="report-card explain-card" aria-labelledby="explain-heading"><h3 id="explain-heading">In your own words</h3>${ask}${count}</section>`;
}
let skipped='';
export function renderReport(){
 const job=state?.incident,root=$('report-content');
 if(!job){root.innerHTML='<p class="report-empty">No job is open. Take one from the <a href="#/jobs">job board</a>; its report is written here when you deliver it.</p>';return;}
 const [tone,label]=stampFor(job);
 const head=`<header class="report-head"><div><span class="label">Job ${job.number} · Little Leaf Books</span><h2>${esc(job.title)}</h2><a class="report-link" href="/?job=${esc(jobCode(job))}">Link to this job</a></div><span class="stamp ${tone}">${label}</span></header>`;
 if(!job.resolved){root.innerHTML=head+`<section class="report-card"><h3>Not delivered yet</h3><p>The report is written when Shared main passes every check. Current checks:</p>${checks(job)}<p><a class="ws-button" href="#/workspace">Back to the bench</a></p></section>`;return;}
 const lanes=job.timeline.map(entry=>{const mine=entry.actor==='you',cell=`<div class="lane-entry${entry.ok?'':' bad'}">${who(entry.actor)}<span>${entry.kind==='command'?`<code>${esc(entry.text)}</code>`:esc(entry.text)}${entry.ok?'':' <em>failed</em>'}</span></div>`;return `<li><span class="seq">${entry.seq}</span><div>${mine?cell:''}</div><div>${mine?'':cell}</div></li>`;}).join('');
 root.innerHTML=head+`<div class="report-grid"><section class="report-card" aria-labelledby="timeline-heading"><h3 id="timeline-heading">Timeline</h3><ol class="lanes"><li class="lanes-head" aria-hidden="true"><span></span><div>You</div><div>The crew and CI</div></li>${lanes}</ol></section><div class="report-side"><section class="report-card"><h3>Outcome checks</h3>${checks(job)}</section>${explainCard(job)}<section class="report-card" id="what-happened"${savedNote(job)||skipped===job.id?'':' hidden'}><h3>What happened</h3><p>${esc(job.review.what||'')}</p></section><aside class="report-note"><b>What would have prevented it</b><p>${esc(job.review.prevent)}</p></aside>${forReal(job)}</div><section class="report-card report-graphs" aria-labelledby="graphs-heading"><h3 id="graphs-heading">Your copy’s history, before and after</h3><div>${graphList(job.review.graphBefore,'Before: just before the crew acted')}${graphList(job.review.graphAfter,'After: when the job was delivered')}</div></section></div>`;
}

$('report-content').addEventListener('submit',event=>{
 if(event.target.id!=='explain-form')return;
 event.preventDefault();
 const text=$('explain-text').value.trim(),job=state?.incident;if(!text||!job)return;
 try{localStorage.setItem(noteKey(job),text.slice(0,400));}catch{skipped=job.id;}
 renderReport();$('what-happened')?.querySelector('h3')?.setAttribute('tabindex','-1');$('what-happened')?.querySelector('h3')?.focus();
});
$('report-content').addEventListener('click',event=>{
 if(!event.target.closest('#explain-skip')||!state?.incident)return;
 skipped=state.incident.id;renderReport();$('what-happened')?.querySelector('h3')?.setAttribute('tabindex','-1');$('what-happened')?.querySelector('h3')?.focus();
});
