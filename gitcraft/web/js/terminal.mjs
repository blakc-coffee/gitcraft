import {$} from '/js/dom.mjs';
import {commandFeedback} from '/playground.mjs';
import {api,showCommandFeedback} from '/js/api.mjs';
import {actor,busy,commandError,commandHistory,file,hasDraft,historyCursor,set,state,transcripts,view} from '/js/store.mjs';
import {render} from '/js/workspace.mjs';
import {suggestCommand} from '/js/panels.mjs';

export function appendOutput(command,result){let entry=`${actor}@${view().branch||'shared'} $ ${command}\n${result.output||'(No output)'}`;if(result.requestStatus!==undefined)entry+=result.requestStatus?`\nRequest returned HTTP ${result.requestStatus}.`:'\nConnection interrupted; command outcome unknown.';else if(result.code)entry+=`\nExit code: ${result.code}`;transcripts[actor]=(transcripts[actor]+'\n\n'+entry).trim().slice(-40000);$('output').textContent=transcripts[actor];$('output').scrollTop=$('output').scrollHeight;}
export function requireSavedDraft(){if(hasDraft()){showCommandFeedback({summary:'Git has not seen your browser draft yet.',hint:'Save file before this command. Nothing has run.'});$('save-file').focus();return false;}return true;}
export async function runGit(command){
 set.commandError=null;
 const inspection=/^git\s+(status|diff|log|show|remote)(\s|$)/.test(command)||/^git branch(?: -vv)?$/.test(command);
 if(!inspection&&!requireSavedDraft())return;
 const started=performance.now();
 const before=state,active=actor,result=await api('/api/command',{actor,command});
 $('command-timing').textContent=Math.round(performance.now()-started)+' ms';
 if(!result){if(commandError){const failure={...commandError,code:1};appendOutput(command,failure);showCommandFeedback(commandFeedback(before,state,active,command,failure));}return;}
 appendOutput(command,result);render();
 showCommandFeedback(commandFeedback(before,state,active,command,{...result,hasDraft:hasDraft()}));
 return result;
}
$('terminal-size').addEventListener('click',()=>{const expanded=$('workspace').classList.toggle('terminal-focus');$('terminal-size').textContent=expanded?'Show editor':'Expand terminal';$('terminal-size').setAttribute('aria-pressed',String(expanded));(view().bare?$('output'):$('command')).focus();});
$('console-form').addEventListener('submit',async event=>{event.preventDefault();const command=$('command').value.trim();if(command&&!busy){commandHistory[actor].push(command);set.historyCursor=commandHistory[actor].length;const result=await runGit(command);if(result?.code===0)$('command').value='';$('command').focus();}});
$('command-effect').addEventListener('click',event=>{const command=event.target.closest('[data-suggest]')?.dataset.suggest;if(command)suggestCommand(command);});
$('command').addEventListener('keydown',event=>{if(event.key==='ArrowUp'||event.key==='ArrowDown'){event.preventDefault();const history=commandHistory[actor];set.historyCursor=Math.max(0,Math.min(history.length,historyCursor+(event.key==='ArrowUp'?-1:1)));$('command').value=history[historyCursor]||'';}});
