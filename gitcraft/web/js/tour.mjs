// First-visit tour: dims the page, spotlights one control at a time and says what it does.
// Runs once per browser (localStorage); Help > Take the tour replays it. Skipped controls that are not on screen.
import {$,esc} from '/js/dom.mjs';

const DONE='gitcraft-tour-done';
const STEPS=[
 ['#coach','Your step guide','This bar always tells you the next move and the command for it. Follow it and you cannot get lost. Put in terminal fills the command box for you.'],
 ['#job-panel','Your job','The ticket, the checklist that must pass on Shared, crew chat, and hints. Hints appear one at a time, only when you ask.'],
 ['#actors','Three places','Your copy, Dohn Joe’s copy, and Shared, the repository you both push to. Switching only changes what you are looking at.'],
 ['#inspector','Edit the files','Pick a file tab, change the text, then press Save file (or Ctrl+S). Git only sees saved files.'],
 ['#console-form','Run Git','Type a real Git command and press Enter. A plain-language note under the output explains what happened.'],
 ['#help-toggle','Help lives here','Explanations, ideas to try, and Reset. You can replay this tour from Help at any time.'],
 ['#undo','Undo','Made a mess? Undo action steps the whole playground back one action.']];

let steps=[],index=0,returnFocus=null;
const visible=element=>{if(!element||element.closest('[hidden]'))return false;const box=element.getBoundingClientRect();return box.width>0&&box.height>0;};

function place(){
 const target=document.querySelector(steps[index][0]),spot=$('tour-spot'),card=$('tour-card');
 target.scrollIntoView({block:'nearest',inline:'nearest'});
 const pad=6,box=target.getBoundingClientRect(),vw=innerWidth,vh=innerHeight;
 const top=Math.max(box.top-pad,4),left=Math.max(box.left-pad,4);
 Object.assign(spot.style,{top:top+'px',left:left+'px',width:Math.min(box.width+pad*2,vw-left-4)+'px',height:Math.min(box.height+pad*2,vh-top-4)+'px'});
 const width=card.offsetWidth,height=card.offsetHeight,gap=12;
 let y=box.bottom+gap;
 if(y+height>vh-8)y=box.top-gap-height>=8?box.top-gap-height:Math.max(8,vh-height-8);
 const x=Math.min(Math.max(box.left,12),vw-width-12);
 Object.assign(card.style,{top:y+'px',left:Math.max(12,x)+'px'});
}

function show(){
 const [,title,text]=steps[index],last=index===steps.length-1;
 $('tour-card').innerHTML=`<p class="tour-count">Step ${index+1} of ${steps.length}</p><h2 id="tour-title">${esc(title)}</h2><p>${esc(text)}</p>`+
  `<div class="tour-actions"><button class="text-button" data-tour="skip">Skip tour</button>${index?'<button data-tour="back">Back</button>':''}<button class="tour-next" data-tour="next">${last?'Start':'Next'}</button></div>`;
 place();
 $('tour-card').querySelector('.tour-next').focus();
}

export function startTour(){
 steps=STEPS.filter(([selector])=>visible(document.querySelector(selector)));
 if(!steps.length)return;
 index=0;returnFocus=document.activeElement;
 $('tour').hidden=false;
 show();
}

function endTour(){
 $('tour').hidden=true;
 try{localStorage.setItem(DONE,'1');}catch{}
 if(returnFocus?.isConnected)returnFocus.focus();
}

// Called after every workspace render: starts the tour once, on the first visit to a loaded workspace.
export function maybeStartTour(){
 let done=true;try{done=!!localStorage.getItem(DONE);}catch{}
 if(done||!$('tour').hidden||$('workspace').hidden)return;
 requestAnimationFrame(startTour);
}

$('tour').addEventListener('click',event=>{
 const action=event.target.closest('[data-tour]')?.dataset.tour;
 if(action==='skip')endTour();
 if(action==='back'&&index>0){index-=1;show();}
 if(action==='next'){if(index===steps.length-1)endTour();else{index+=1;show();}}
});
$('tour').addEventListener('keydown',event=>{
 if(event.key==='Escape'){event.preventDefault();endTour();return;}
 if(event.key==='ArrowRight'&&index<steps.length-1){index+=1;show();}
 if(event.key==='ArrowLeft'&&index>0){index-=1;show();}
 if(event.key==='Tab'){
  const buttons=[...$('tour-card').querySelectorAll('button')],first=buttons[0],last=buttons.at(-1);
  if(event.shiftKey&&document.activeElement===first){event.preventDefault();last.focus();}
  else if(!event.shiftKey&&document.activeElement===last){event.preventDefault();first.focus();}
 }
});
$('take-tour').addEventListener('click',()=>{$('close-help').click();requestAnimationFrame(startTour);});
addEventListener('resize',()=>{if(!$('tour').hidden)place();});
