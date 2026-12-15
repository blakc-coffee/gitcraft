import {$} from '/js/dom.mjs';
import {requestJSON} from '/connection.mjs';
import {actor,busy,draftStorageAvailable,drafts,needsReconnect,set,state} from '/js/store.mjs';
import {render,restoreControls} from '/js/workspace.mjs';

export function recoveryAdvice(){return draftStorageAvailable?'Browser drafts can return after a refresh of this running session; they do not restore repositories after a server restart.':'Draft recovery is unavailable. Copy unsaved text before refreshing or closing this tab.';}
export function feedback(text){$('feedback').textContent=text;}
export function showCommandFeedback({summary,hint='',tone='info',command=''}){
 const area=$('command-effect'),title=document.createElement('strong');title.textContent=summary;
 area.dataset.tone=tone;area.setAttribute('aria-atomic','true');area.replaceChildren(title);
 // terminal.mjs puts data-suggest commands in the prompt; nothing runs until Enter.
 // The button comes right after the summary so it stays visible in the short box on phones.
 if(command){const button=document.createElement('button');button.type='button';button.className='command-suggest';button.dataset.suggest=command;button.textContent='Put in terminal: '+command;area.append(button);}
 if(hint){const detail=document.createElement('span');detail.className='command-hint';detail.textContent=hint;area.append(detail);}
 area.scrollTop=0;feedback('');
}
export function setBusy(value){set.busy=value;$('workspace').setAttribute('aria-busy',String(value));$('run-command').textContent=value?'Working…':'Run command';restoreControls();}
// 401 = the session ended (idle or server restart); 403 = wrong address. Neither is retried.
export const sessionLost=status=>status===401||status===403;
export async function api(path,body){
 if(busy)return null;
 if(needsReconnect&&body!==undefined){feedback('Reconnect and inspect the actual state before making another change.');return null;}
 const focusId=document.activeElement?.id;setBusy(true);
 // The free host sleeps when idle; waking takes about a minute, so say so instead of looking frozen.
 // Opening a job builds its repositories, which takes several seconds on the free plan's small CPU.
 const slow=setTimeout(()=>feedback('Still working… if GitCraft was idle, the free server is waking up. This can take about a minute.'),4000);
 try{
  const {response,result}=await requestJSON(path,body===undefined?{}:{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)},{timeout:path==='/api/state'?75000:path==='/api/incident'?45000:20000});
  clearTimeout(slow);feedback('');
  if(result.state){set.state=result.state;if(!state.views[actor])set.actor='you';}
  if(!response.ok){
   const error=(result.error||'The operation could not be confirmed.').replace('Open Command reference for supported forms.','Open Commands in the top navigation for supported forms.');
   if(path==='/api/command')set.commandError={output:error,requestStatus:response.status,...(result.suggestion?{suggestion:result.suggestion}:{})};
   // An operation may have partially run. Inspect; never automatically retry it.
   if(!sessionLost(response.status)){const {response:sync,result:actual}=await requestJSON('/api/state');if(sync.ok){set.state=actual.state;if(!state.views[actor])set.actor='you';}else set.needsReconnect=true;}else set.needsReconnect=true;
   if(state)render();
   feedback(response.status===401?error:response.status===403?'Open GitCraft through its usual address, then refresh.':error+' You can inspect the files or use Undo.');
   return null;
  }
  set.needsReconnect=false;
  return result;
 }catch{
  clearTimeout(slow);set.needsReconnect=true;
  if(path==='/api/command')set.commandError={output:'The connection was interrupted. The command may have run; reconnect and inspect before retrying.',requestStatus:0};
  feedback('The connection was interrupted or took too long. Reconnect to inspect; the last action may have run. '+recoveryAdvice());
  return null;
 }finally{setBusy(false);if(focusId&&document.activeElement===document.body)$(focusId)?.focus();}
}
