"use strict";
const $=s=>document.querySelector(s),$$=s=>Array.from(document.querySelectorAll(s));
const paths={
 home:'<path d="M3 11 12 3l9 8v10h-6v-6H9v6H3z"/>',
 library:'<path d="M3 4h4v16H3zm7 0h4v16h-4zM17 5l3-1 3 15-3 1z"/>',
 settings:'<path d="M4 6h2m4 0h10M4 12h10m4 0h2M4 18h5m4 0h7"/><circle cx="8" cy="6" r="2"/><circle cx="16" cy="12" r="2"/><circle cx="11" cy="18" r="2"/>',
 pad:'<path d="M8.4 6.3C5 5.3 3.6 7.2 2.8 10.5l-1.1 5C1 19.2 3.6 20.3 5.6 18l2.3-2.7h8.2l2.3 2.7c2 2.3 4.6 1.2 3.9-2.5l-1.1-5c-.8-3.3-2.2-5.2-5.6-4.2a11.8 11.8 0 0 1-7.2 0Z"/><path d="M5.1 10.8h4m-2-2v4"/><circle cx="15.4" cy="11.7" r="1" fill="currentColor" stroke="none"/><circle cx="18.1" cy="9.5" r="1" fill="currentColor" stroke="none"/>',
 plus:'<path d="M12 5v14M5 12h14"/>',
 start:'<path d="M6.5 4.5v15L19 12Z" fill="currentColor" stroke="none"/>',
 help:'<circle cx="12" cy="12" r="9"/><path d="M9 9a3 3 0 1 1 4.5 2.6Q12 12.2 12 14M12 17h.01"/>',
 folder:'<path d="M3 6q0-2 2-2h5l2 3h7q2 0 2 2v9q0 2-2 2H5q-2 0-2-2zm0 4h18"/>',
 x:'<path d="m6 6 12 12M6 18 18 6"/>',
 back:'<path d="m10 5-7 7 7 7m-6-7h17"/>',
 dot:'<circle cx="12" cy="12" r="8.7"/><circle cx="12" cy="12" r="3" fill="currentColor" stroke="none"/>',
 go:'<path d="m9 5 7 7-7 7"/>',
 check:'<path d="m4 13 5 5L20 6"/>',
 menu:'<path d="M4 6h16M4 12h16M4 18h16"/>',
 tune:'<path d="M4 18a9 9 0 1 1 16 0ZM12 14l5-6"/><circle cx="12" cy="14" r="1.3"/>',
 chip:'<rect x="5" y="5" width="14" height="14" rx="2"/><path d="M9 9h6v6H9zM9 2v3m6-3v3M9 19v3m6-3v3M2 9h3m-3 6h3m14-6h3m-3 6h3"/>',
 save:'<path d="M12 3v12m-5-5 5 5 5-5M4 16v4h16v-4"/>',
 display:'<rect x="2" y="4" width="20" height="14" rx="2"/><path d="M8 21h8m-4 0v-3"/>',
 mini:'<rect x="2" y="7" width="20" height="10" rx="3"/><path d="M5 12h4m6 0h4"/>',
 eye:'<path d="M2 12Q12-2 22 12 12 26 2 12Z"/><circle cx="12" cy="12" r="3"/>',
 arrow:'<path d="M3 12h18l-6-6m6 6-6 6"/>'
};
const icon=k=>`<svg class="symbol" viewBox="0 0 24 24" aria-hidden="true">${paths[k]}</svg>`;
const esc=s=>String(s).replace(/[<>&"']/g,c=>({"<":"&lt;",">":"&gt;","&":"&amp;",'"':"&quot;","'":"&#39;"}[c]));
const b=(act,label,ic="",kind="")=>`<button class="button ${kind}" data-action="${act}">${ic?icon(ic):""}${esc(label)}</button>`;
const row=(act,label,desc,ic="go",sel=false)=>`<button class="listItem ${sel?"selected":""}" data-action="${act}"><div><b>${esc(label)}</b>${desc?`<small>${esc(desc)}</small>`:""}</div>${icon(ic)}</button>`;
const info=(a,d,v)=>`<div class="listItem"><div><b>${esc(a)}</b><small>${esc(d)}</small></div><strong>${esc(v)}</strong></div>`;
function send(cmd,data=""){
 if(!window.Deck){if(cmd==="zipList")window.receive("backups",JSON.stringify({id:data.id,items:[]}));else toast("Use this feature in the Android app.");return;}
 window.Deck.send(cmd,typeof data==="string"?data:JSON.stringify(data));
}
let state={hiddenIds:[],games:[],mode:"balanced",still:matchMedia("(prefers-reduced-motion:reduce)").matches,clock24:false};
try{Object.assign(state,JSON.parse(localStorage.getItem("ppss44")||"{}"));}catch(_){}
let linkedId="",viewRatio=0;
let page="home",section="power",index=0,editing="",art="",activeId="",returnFocus=null,toastTimer,scrollTarget=0;
function persist(){
 try{localStorage.setItem("ppss44",JSON.stringify(state));return true;}
 catch(e){toast("Local storage is full. Try without cover art.");return false;}
}
function toast(s){clearTimeout(toastTimer);$("#toast").textContent=s;$("#toast").classList.add("on");toastTimer=setTimeout(()=>$("#toast").classList.remove("on"),4100);}
function clock(){$("time").textContent=new Date().toLocaleTimeString("en-US",{hour:"numeric",minute:"2-digit",hour12:!state.clock24});}
function backdrop(){
 $("#bands").innerHTML=Array.from({length:20},(_,i)=>`<path opacity="${.33-i*.014}" stroke-width=".83" d="M-200 ${317-i*2} C400 ${-8-i*3} 689 ${1040+i*5} 1810 ${142-i*10}"/>`).join("");
 let seed=337;function rnd(){seed=seed*16807%2147483647;return seed/2147483647;}
 $("#dust").innerHTML=Array.from({length:55},()=>`<circle cx="${rnd()*1600}" cy="${rnd()*760}" r="${.5+rnd()*2.3}" opacity="${.12+rnd()*.42}"/>`).join("");
}
function modal(title,html){
 if($("#overlay").hidden)returnFocus=document.activeElement;
 $("#overlay").hidden=false;
 $("#overlay").innerHTML=`<section class="sheet" role="dialog" aria-modal="true" aria-label="${esc(title)}"><div class="between"><h2>${esc(title)}</h2><button class="close" aria-label="Close" data-action="close">${icon("x")}</button></div>${html}</section>`;
 focusEl($("#overlay button.primary")||$("#overlay .listItem[data-action]")||$("#overlay .button")||$(".close"));
}
function closeModal(){
 $("#overlay").hidden=true;$("#overlay").innerHTML="";
 if(returnFocus?.isConnected)focusEl(returnFocus);returnFocus=null;
}
function focusEl(el){if(el){el.focus({preventScroll:true});if(!el.classList.contains("tile"))el.scrollIntoView({block:"nearest",inline:"nearest"});}}
function titles(){
 return [...state.games.map(g=>({game:g,label:g.title,act:"play-"+g.id,sub:g.id+"   ·   "+(g.missing?"Folder unavailable · Check Options":g.linked?"Play from folder":"Ready to play"),color:g.id==="CUSA15000"&&!g.art?"maxi":color(g.id),caption:"Start"})),
 {label:state.games.length?"Manage games":"Add a game",act:"sources",sub:"Play from an existing game folder or import a copy.",ic:state.games.length?"pad":"plus",color:"blue",caption:"Add"},

 {label:"Quick settings",act:"settings",sub:"Manage graphics drivers, performance and controls.",ic:"settings",color:"purple",caption:"Settings"},
 {label:"Game library",act:"collection",sub:"Browse your games and manage shortcuts.",ic:"library",color:"indigo",caption:"Library"},
 {label:"Getting started",act:"guide",sub:"Learn how to play and what each setting does.",ic:"help",color:"coral",caption:"Help"}];
}
const color=id=>["indigo","teal","coral","purple","ink","blue"][Number(id.slice(-3))%6];
const thumbnails=new Map();
const artFor=g=>renderArt(g,g.art||thumbnails.get(g.id));
const renderArt=(g,picture)=>picture&&/^data:image\/jpeg;base64,[a-zA-Z0-9+/=]+$/.test(picture)?`<img draggable="false" alt="" src="${picture}">`:g.id==="CUSA15000"?'<div class="mb"><em>MAXI</em><em>BOOST</em><i>ON</i></div>':`<strong>${esc(g.title.split(/\s+/).slice(0,2).map(t=>t[0]).join("").toUpperCase())}</strong>`;
const footerButton=(act,label,ic)=>`<button data-action="${act}">${icon(ic)}${label}</button>`;
function footer(){
 let home=page==="home",game=home&&titles()[index]?.game;
 $("footer").innerHTML=`<div class="row">${home?footerButton("activate","Select","dot"):footerButton("back","Back","back")}${game?footerButton("saves-"+game.id,"Save Data","save")+footerButton("game-"+game.id,"Options","menu"):footerButton(home?"sources":"guide",home?"Add game":"Help",home?"plus":"help")}</div><button data-action="settings" class="tag">${icon("chip")}PS4 &nbsp;·&nbsp; Settings</button>`;
}
function homeScreen(){
 const list=titles();index=Math.max(0,Math.min(index,list.length-1));
 $("main").innerHTML=`<div id="rail">${list.map((t,i)=>`<button class="tile ${t.color}" data-action="select-${i}" aria-label="${esc(t.label)}" tabindex="-1">${t.game?artFor(t.game):icon(t.ic)}<span class="caption"></span></button>`).join("")}</div><section class="detail"></section>`;
 let start=0;
 $("#rail").addEventListener("touchstart",e=>start=e.touches[0].clientX,{passive:true});
 $("#rail").addEventListener("touchend",e=>{let delta=e.changedTouches[0].clientX-start;if(Math.abs(delta)>30)choose(index+(delta<0?1:-1));},{passive:true});
 $("#rail").addEventListener("wheel",e=>{if(Date.now()<scrollTarget)return;scrollTarget=Date.now()+180;choose(index+(e.deltaY+e.deltaX>0?1:-1));});
 choose(index,true);
}
function choose(n,instant=false){
 const list=titles();index=Math.min(list.length-1,Math.max(0,n));
 const card=list[index];
 $$(".tile").forEach((x,i)=>{
   const yes=i===index;
   x.classList.toggle("chosen",yes);x.tabIndex=yes?0:-1;
   x.setAttribute("aria-pressed",String(yes));
   x.querySelector(".caption").innerHTML=yes?(icon("start")+(list[i].game?"Start":"Open")):(list[i].game?"":list[i].caption);
 });
 const rail=$("#rail"),current=$(".chosen");
 const tile=Math.min((viewRatio?innerWidth*viewRatio:innerHeight)*.285,innerWidth*.15),gap=parseFloat(getComputedStyle(rail).getPropertyValue("gap"))||0;
 const overflow=Math.max(0,(list.length+.3)*tile+(list.length-1)*gap-innerWidth*.854);
 const offset=Math.max(0,Math.min(overflow,(index-1)*(tile+gap)));
 rail.style.scrollBehavior=(instant||state.still)?"auto":"smooth";rail.scrollLeft=offset;
 focusEl(current);
 $(".detail").innerHTML=`<h1>${esc(card.label)}</h1><p>${esc(card.sub)}</p>`;
 footer();
}
function collection(){
 $("main").innerHTML=`<section class="pane"><div class="between"><h2>Game library</h2><div class="actions">${b("link","Play from folder","folder","primary")}${b("sources","More options","menu")}</div></div>
 ${state.games.length?`<div class="shelf">${state.games.map(g=>`<button data-action="game-${g.id}" class="game"><div class="cover ${g.id==="CUSA15000"&&!g.art?"maxi":color(g.id)}">${artFor(g)}</div><span>${esc(g.title)}</span><small>${g.id}</small></button>`).join("")}</div>`:`<div class="list">${row("sources","Add your first game","Pick a game folder or import a copy.","plus")}${row("guide","How to get started","Add games and adjust settings.","help")}</div>`}</section>`;
 focusEl($(".game")||$("main .primary"));footer();
}
function show(next){
 closeModal();page=next;document.body.classList.toggle("sub",page!=="home");document.body.classList.toggle("still",state.still);
 $("#nav").innerHTML=[["home","Home","home"],["collection","Library","library"],["settings","Settings","settings"]].map(([id,label,ic])=>`<button data-action="${id}" class="${id===page?"active":""}">${icon(ic)}${label}</button>`).join("");
 if(page==="home")homeScreen();else if(page==="collection")collection();else settings();
}
function settings(){
 $("main").innerHTML=`<section class="pane powerPane"><div class="split"><div class="side">${[["power","Performance","tune"],["graphics","Graphics","chip"],["engine","Emulator","pad"],["presets","Picture","display"],["explain","Game help","help"],["look","Home screen","display"]].map(([act,title,ic])=>`<button class="navItem ${act===section?"here":""}" data-action="tab-${act}">${icon(ic)}${title}</button>`).join("")}</div><div class="right"></div></div></section>`;
 drawRight();focusEl($(".navItem.here"));footer();
}
let power={mode:"optimized",family:"auto",cpu:true,gpu:false,ram:false};
const modes={balanced:["Balanced","Less heat"],optimized:["Optimized","Everyday play"],performance:["Performance","Extra buffering"]};
const families={auto:"Auto",adreno:"Adreno",mali:"Mali",off:"Off"};
function powerPanel(graphics=false){
 const chips=(kind,options,active)=>'<div class="choices">'+Object.entries(options).map(([key,v])=>
   `<button data-action="${kind}-${key}" aria-pressed="${key===active}" class="choice ${key===active?"selected":""}">${Array.isArray(v)?esc(v[0])+"<small>"+esc(v[1])+"</small>":esc(v)}</button>`).join("")+'</div>';
 const toggle=(id,label,desc)=>`<button class="listItem toggle" data-action="switch-${id}" role="switch" aria-checked="${power[id]}"><div><b>${label}</b><small>${desc}</small></div><span class="slider"><i></i></span></button>`;
 const defaults={balanced:[false,false,false],optimized:[true,false,false],performance:[true,true,true]}[power.mode];
 const custom=defaults.some((v,i)=>v!==power[["cpu","gpu","ram"][i]]);
 const warning=power.hot?"The phone is hot. Extra CPU, graphics and memory use will pause if it’s still hot at launch.":power.tight?"Memory is low. Extra graphics and memory use will pause if it’s still low at launch.":power.ram&&power.boostAvailable===false?"Extra memory needs about 8 GB of total RAM and 3 GB available at launch.":"";
 const help={auto:"Check the graphics chip when the game starts. Your chosen driver stays in place.",adreno:"On Adreno, show the newest ready frame for quick controls. Use a supported Turnip driver or the phone driver.",mali:"On Mali, show frames in order for steadier pacing. Start with the phone driver.",off:"Keep the emulator’s usual frame timing."};
 if(graphics)return `<h2>Graphics chip</h2>${chips("family",families,power.family)}
 <p class="fine">${help[power.family]} Manual frame timing in Picture or Game settings takes priority.</p>
 <div class="list">${row("drivers","Install or choose a driver","Import a trusted Android Turnip ZIP like Gen8 V41, or choose a built-in driver.","chip")}${row("driverhelp","Which driver works on my phone?","Check your ZIP type and see what to try first.","help")}</div>`;
 return `<div class="between"><h2>Performance${custom?" · Custom":""}</h2><small>${esc(power.model||"PS4")}${power.free!=null?" · "+(power.free/1024).toFixed(1)+" GB available":""}</small></div>
 ${chips("plan",modes,power.mode)}
 <p class="fine">Pick a mode or adjust the switches. Changes apply next launch.</p>
 ${warning?'<p class="warm">'+warning+'</p>':""}
 <div class="list">
 ${toggle("cpu","Use more CPU cores","Use all available cores. Turn off to favor the faster cores and save power.")}
 ${toggle("gpu","Extra graphics buffer","Queue another frame if supported. This can reduce stutter or add delay.")}
 ${toggle("ram","Use more memory","Keep memory ready for reuse. Pauses if your phone is low on RAM.")}
 </div>`;
}
function changePower(key,arg,act){
 if(key==="plan" && modes[arg]){
   power.mode=arg; power.cpu=arg!=="balanced"; power.ram=power.gpu=arg==="performance";
 }else if(key==="family" && families[arg])power.family=arg;
 else if(key==="switch" && ["cpu","gpu","ram"].includes(arg))power[arg]=!power[arg];
 else return;
 const {mode,family,cpu,gpu,ram}=power;
 redrawPower(act);
 send("power",{mode,family,cpu,gpu,ram});
}
function redrawPower(act){
 if(page!=="settings"||!["power","graphics"].includes(section))return;
 const pane=$(".right"),offset=pane.scrollTop;
 drawRight();pane.scrollTop=offset;
 if(act&&$("#overlay").hidden)focusEl($('[data-action="'+act+'"]'));
}
function drawRight(){
 let p=profiles[state.mode],body="";
 if(section==="power"||section==="graphics"){body=powerPanel(section==="graphics");}
 else if(section==="presets"){
  body=`<h2>Picture</h2><p>Tap a preset to change global graphics and audio settings. Game overrides take priority.</p><div class="list">${Object.entries(profiles).map(([id,v])=>row("mode-"+id,v.label,v.desc,"go")).join("")}</div><div class="actions">${b("details","Preview "+p.label)}${b("defaults","Reset preset values")}</div>`;
 }else if(section==="explain"){
  body=`<h2>Game help</h2><p>Auto lets the emulator choose. “Use main setting” follows the choice you made for all games.</p><div class="list">${row("help-black","I hear sound but see a black screen","Change the picture for just this game")}${row("help-heat","My phone gets hot","Reduce the work needed to draw each frame")}${row("help-flicker","The picture looks wrong","Fix flickering, missing objects or strange colors")}${row("help-stuck","A game won’t start","Check the folder, then try a different way to run it")}${row("help-normal","What can I leave alone?","Sound, smoothness and graphics storage")}</div>`;
 }else if(section==="look"){
  body=`<h2>Home screen</h2><p>These changes take effect here immediately.</p><div class="list">${row("motion","Moving background",state.still?"Off":"On",state.still?"go":"check",!state.still)}${row("time","24-hour clock",state.clock24?"On":"Off",state.clock24?"check":"go",state.clock24)}${row("controls","Touch and controller","Show controls","pad")}</div>`;
 }else{
  body=`<h2>Emulator</h2><p>Global settings · PPSS44 ARM64</p><div class="list">${row("advanced","PS4 settings","Graphics, performance, audio, controls and configuration files.","settings")}${row("drivers","Graphics drivers","Choose the phone driver, Android Turnip or a built-in Linux driver.","chip")}${row("sources","Manage games","Link a game folder or import a copy.","pad")}${row("about","About PPSS44","Version 0.3","help")}</div>`;
 }
 $(".right").innerHTML=body;
}

const help={
 black:[["Why the counter moves","The game can produce sound and count frames even if your screen never receives a picture.","FPS"],["Change one game","Stop the game. Open Options → Graphics driver on its tile. Try the phone driver first, then restart the game.","System"],["If you use Adreno","Select your trusted Gen8 V41 ZIP and leave Game engine on Auto. To use the built-in Gen8 v5, choose GLIBC.","Turnip"]],
 heat:[["Try Cooler","Draws a smaller picture to reduce work. It may look a little softer.","540p"],["Frame timing","Shows pictures in order so the phone can wait for the screen.","Fifo"],["Game timing","Keep the usual timing. Raising this can speed up the entire game.","Auto"]],
 flicker:[["Compatibility","Tries a different way to move picture data. Restart the game to compare.","Try"],["Brighter highlights","If the picture looks washed out, try switching HDR off.","Off"],["Graphics drivers","Keep a working driver. If the game still draws incorrectly, try the phone driver or a compatible Turnip driver.","Compare"]],
 stuck:[["Folder access","Check that your folder still contains eboot.bin and sce_sys. Choose it again under Options if you moved it.","Check"],["How to run the game","Try the phone driver first. If it fails, choose a driver for your graphics chip and restart the game.","Auto"],["Game version","Updates can affect compatibility. Some games cannot run yet.","Check"]],
 normal:[["How sound plays","Only change this if sound cuts out or crackles.","SDL"],["Save graphics files for testing","Keeps extra files for developers. Leave it off to save space.","Off"],["Reuse graphics work","Helps reduce stutter when returning to a scene.","On"],["When pictures appear","Shows the latest picture that is ready to display.","Mailbox"]]
};
function linkDialog(g=null){
 editing=g?.id||"";art=g?.art||"";
 modal(g?"Edit shortcut":"Add a game",`<p>${g?"Only the home shortcut will change.":"For a hidden game, pick its folder or enter its ID. Use Play from folder to add a new game."}</p>
 <div class="actions">${b("folder","Choose game folder","folder")}${b("cover",art?"Change cover":"Add cover","eye")}</div>
 <div class="fields"><div><label for="name">Game title</label><input id="name" placeholder="Optional" autocomplete="off" maxlength="64" value="${esc(g?.title||"")}"></div><div><label for="gid">Game ID</label><input id="gid" maxlength="9" placeholder="CUSA00000" spellcheck="false" autocapitalize="characters" value="${esc(g?.id||"")}"></div></div>
 <div class="actions">${b("pin",g?"Save changes":"Pin to Home","check","primary")}${g?b("remove","Unpin"):b("library","Manage games","pad")}</div>`);
 if(!g)focusEl($('[data-action="folder"]'));
}
function pin(){
 const id=$("#gid").value.trim().toUpperCase(),title=$("#name").value.trim()||id;
 if(!/^[A-Z]{4}[0-9]{5}$/.test(id)){toast("Use four letters and five digits, like CUSA00000.");$("#gid").focus();return;}
 if(id!==editing&&state.games.some(g=>g.id===id)){toast("This game is already pinned.");return;}
 let before=state.games;
 state.hiddenIds=state.hiddenIds.filter(k=>k!==id);
 state.games=[{id,title,art},...before.filter(g=>g.id!==editing)];
 if(!persist()){state.games=before;return;}
 index=0;show("home");
}
function cover(data){
 if(!$("#gid"))return;
 if(!data.startsWith("iVBORw0K")&&!data.startsWith("/9j/")){toast("Use a PNG or JPEG cover.");return;}
 let pic=new Image(),target=$("#gid");
 pic.onload=()=>{
   if(target!==$("#gid"))return;
   let canvas=document.createElement("canvas"),n=Math.min(pic.width,pic.height);
   canvas.width=canvas.height=320;
   canvas.getContext("2d").drawImage(pic,(pic.width-n)/2,(pic.height-n)/2,n,n,0,0,320,320);
   art=canvas.toDataURL("image/jpeg",.84);
   $('[data-action="cover"]').textContent="Cover added";
 };
 pic.onerror=()=>toast("Couldn’t read the cover. You can still pin the game.");
 pic.src="data:image/"+(data.startsWith("/9j/")?"jpeg":"png")+";base64,"+data;
}
function guide(){
 modal("Getting started",`<div class="list">${row("link","1. Play from folder","Choose the game folder containing eboot.bin, such as PS4/CUSA15000. The game stays there.","folder")}${row("sources","2. Start your game","Tap its tile on Home. Complete setup on the first run. To use a copy instead, pick Import a copy.","pad")}${row("settings","3. Set up graphics","Select a driver or use the system default. Open Game settings to override global settings.","settings")}${row("controls","Controls","Touch, D-pad and buttons.","pad")}</div>`);
}
let saveId="",savedList=[],saveIndex=0;
function saves(id){
  saveId=id; savedList=[];
  modal("Save Data",`<p>Checking backups for ${esc(id)}…</p>`);
  send("zipList",{id});
}
function savePanel(){
 const g=state.games.find(it=>it.id===saveId);
 if(!g)return;
 const act=b("capture","Back up game","save","primary");
 modal("Save Data  ·  "+saveId,`<p>${esc(g.title)}. Save in the game once, then close it. Import a ZIP and tap the backup to restore it.</p>
 <div class="actions">${b("zipin","Import ZIP","folder","primary")}${act}</div>
 <div class="list">${savedList.length?savedList.map((f,i)=>row("copy-"+i,new Date(Number(f.name.split("-")[0])).toLocaleString(),((f.bytes/1048576).toFixed(2))+" MB  ·  "+(f.name.endsWith("-id.zip")?"Game ID matched":"ID unconfirmed")+"  ·  Export ZIP","save")).join(""):info("No copies yet","Choose a ZIP from your phone. Originals stay in place.","")}</div>
 <small>Export important backups before uninstalling PPSS44.</small>`);
}
function zipAction(command){
 const f=savedList[saveIndex];
 send(command,{id:saveId,name:f?.name||""});
}
function backupOptions(i){
 saveIndex=i;
 let f=savedList[i];if(!f)return;
 const verified=f.name.endsWith("-id.zip");
 modal("Backup  ·  "+saveId,`<p>${esc(new Date(Number(f.name.split("-")[0])).toLocaleString())} · ${(f.bytes/1048576).toFixed(2)} MB</p>
 <p>${verified?"The ZIP references this game. Only the game can confirm that the progress loads.":"No matching game ID found. Treat this as an unverified copy."}</p>
 <div class="actions">${b("zipout","Export ZIP","save","primary")}${verified?b("askrestore","Restore","check"):""}${b("askremove","Remove copy")}</div>
 <div class="actions">${b("savelist","All backups","back")}</div>`);
}

function action(a){
 if(!a)return;
 const [key,...rest]=a.split("-"),arg=rest.join("-");
 const g=state.games.find(x=>x.id===arg);
 switch(key){
 case "plan":case "switch":case "family":changePower(key,arg,a);break;
 case "driverhelp":modal("Choosing a driver",`<div class="list">${info("Start with System","Use the graphics software already on your phone. No download needed.","Any phone")}${info("Snapdragon and Adreno","For the Snapdragon 8s Gen 4, the included Turnip gen8 is an option if System has trouble.","Turnip")}${info("Mali and Immortalis","Some newer Mali chips can also use the included PanVK V4 driver.","PanVK")}</div><p>Tap Add driver ZIP and select your trusted Turnip driver. Under Game engine, Auto runs Android Turnip with Native Bionic on supported phones. Choose GLIBC for Linux drivers. Restart the game after changes.</p><div class="actions">${b("drivers","Open drivers","chip","primary")}</div>`);break;
 case "saves":saves(arg);break;
 case "savelist":savePanel();break;
 case "zipin":zipAction("zipIn");break;
 case "zipout":zipAction("zipOut");break;
 case "capture":zipAction("zipSnapshot");break;
 case "copy":backupOptions(+arg);break;
 case "askremove":modal("Remove this copy?",`<p>Only the backup stored in PPSS44 will be deleted. The original ZIP and the game’s live save stay in place.</p><div class="actions">${b("savelist","Cancel","","primary")}${b("zap","Remove copy")}</div>`);break;
 case "zap":zipAction("zipRemove");break;
 case "askrestore":modal("Replace all saved progress?",`<p>This will replace every save slot for ${saveId} in PPSS44. The current progress will be backed up automatically before replacement. Make sure the game is closed.</p><div class="actions">${b("savelist","Cancel","","primary")}${b("restore","Replace saves")}</div>`);break;
 case "restore":zipAction("zipRestore");break;

 case "mbtip":modal("Maxiboost ON",`<p>Start with Optimized and Auto. Link the CUSA15000 folder with eboot.bin. The game stays in place.</p><div class="list">${info("Dump Shaders","Skip writing debug files.","Off")}${info("Using Gen8 V41?","Open Options → Graphics driver. Leave Game engine on Auto to use Native Bionic on supported phones.","Display")}${info("Phone getting warm?","Switch to the Cooler picture preset and restart the game.","540p")}</div><div class="actions">${b("settings","Settings","tune","primary")}${b("close","Done")}</div>`);break;

 case "home":case "collection":case "settings":if(key==="settings")section="power";show(key);break;
 case "select":if(index===+arg)action("activate");else choose(+arg);break;
 case "activate":action(titles()[index].act);break;
 case "tab":section=arg;show("settings");break;
 case "mode":state.mode=arg;persist();drawRight();footer();focusEl($('[data-action="mode-'+arg+'"]'));action("apply");break;
 case "defaults":modal("Reset preset values?",`<p>This clears global resolution, fullscreen, frame timing, shader, buffer, direct memory and audio backend choices. Your driver, game profiles and saves stay in place.</p><div class="actions">${b("close","Cancel")}${b("reset","Reset values","check","primary")}</div>`);break;
 case "reset":closeModal();send("apply",{schemaVersion:1,values:{}});break;
 case "apply":send("apply",makeProfile(state.mode));break;

 case "sources":modal("Add a game",`<div class="list">${row("link","Play from folder","Choose the folder with eboot.bin, such as PS4/CUSA15000. PPSS44 checks the files once when you link them.","folder")}${row("library","Import a copy or manage games","Choose Add Game to copy a folder or install a PKG. This uses extra space.","pad")}${row("add","Restore a hidden shortcut","Show a game you unpinned from Home.","plus")}</div>`);break;
 case "link":case "unlink":closeModal();send(key,{id:arg});break;
 case "detach":if(g?.linked)modal("Remove folder link?",`<p>PPSS44 will forget this folder. Your game files and saves will stay where they are. ${g.local?"Your imported copy will appear on Home again.":""}</p><div class="actions">${b("close","Cancel","","primary")}${b("unlink-"+arg,"Remove link")}</div>`);break;
 case "drivers":case "advanced":case "library":case "play":closeModal();send(key,{id:g?.id||""});break;
 case "guide":guide();break;
 case "add":linkDialog();break;
 case "game":if(g)modal(g.title,`<p>${g.id}${g.linked?(g.missing?" · Folder unavailable. Reconnect storage or choose the folder again.":" · Playing directly from your folder."):""}${g.linked&&g.local?" An imported copy also exists.":""}</p>${g.linked&&g.scan?`<small>When linked · ${esc(g.scan)}</small>`:""}<div class="actions">${b("play-"+arg,"Start","start","primary")}${b("saves-"+arg,"Save Data","save")}${b("advanced-"+arg,"Game settings","tune")}${b("drivers-"+arg,"Graphics driver","chip")}${b("edit-"+arg,"Edit shortcut","settings")}${g.linked?b("link-"+arg,"Choose folder again","folder")+b("detach-"+arg,"Remove link"):b("link-"+arg,"Play from folder","folder")}${arg==="CUSA15000"?b("mbtip","Game tips","help"):""}</div>`);break;
 case "edit":if(g)linkDialog(g);break;
 case "remove":activeId=editing;modal("Unpin this game?",`<p>Your game files and saves will stay where they are.</p><div class="actions">${b("close","Keep shortcut","","primary")}${b("confirm","Unpin")}</div>`);break;
 case "confirm":state.hiddenIds.push(activeId);state.games=state.games.filter(g=>g.id!==activeId);persist();index=0;show(page);break;
 case "pin":pin();break;

 case "cover":case "folder":case "website":case "exit":send(key);break;

 case "details":{let p=profiles[state.mode];modal("Inside "+p.label,`<p>These are requested values. Some games set their own resolution or need a specific patch.</p><div class="list">${info("Picture","Target size, in full screen.",p.w+" × "+p.h)}${info("Frame timing",p.timing==="Mailbox"?"Shows the latest ready frame.":"Displays frames in order.",p.timing)}${info("Sound","Standard audio output.","SDL")}${info("Graphics cache","Keep reusable graphics data.","On")}${info("Dump Shaders","Skip writing debug files.","Off")}${state.mode==="safe"?info("Extra compatibility","Move graphics data more carefully. This may fix a broken picture but can be slower.","On"):""}</div><p>Your controls, game engine and graphics driver stay the same.</p><div class="actions">${b("tab-explain","Game help","help")}${b("close","Done","","primary")}</div>`);break;}
 case "controls":modal("Controls",`<div class="list">${info("Choose a tile","Swipe or tap a different tile.","D-pad")}${info("Open selection","Tap the highlighted tile.","A / Enter")}${info("Go back","Use Android Back.","B / Esc")}${info("Switch tabs","Tap Home, Library or Settings.","L1 / R1")}${info("Edit a game","Select a game, then tap Options.","Start")}</div>`);break;
 case "about":modal("PPSS44  ·  0.3",`<p>A standalone PS4 emulator built with shadPS4, FEX and the open Bachata S4 Android sources. No affiliation with Sony or PPSSPP. Use only games you have the right to play.</p><div class="actions">${b("website","PPSS44 on GitHub","arrow")}</div>`);break;
 case "help":modal("Game settings",`<div class="list">${help[arg].map(r=>info(...r)).join("")}</div><div class="actions">${b("advanced","Advanced settings","pad")}${b("close","Done","","primary")}</div>`);break;
 case "motion":case "time":{let pref=key==="motion"?"still":"clock24";state[pref]=!state[pref];persist();clock();show("settings");focusEl($('[data-action="'+key+'"]'));break;}
 case "close":closeModal();break;
 case "back":if(!$("#overlay").hidden)closeModal();else if(page!=="home")show("home");else modal("Leave PPSS44?",`<div class="actions">${b("close","Stay","","primary")}${b("exit","Exit")}</div>`);break;
 }
}
window.receive=(type,data)=>{
 switch(type){
 case "backups":{
   const report=JSON.parse(data);
   if(report.message)toast(report.message);
   if(!$("#overlay").hidden&&saveId===report.id){savedList=report.items;savePanel();}
   break;
 }
 case "power":{
  const current=document.activeElement?.closest?.(".right")?document.activeElement.dataset.action:null;
  power=JSON.parse(data);redrawPower(current);break;
 }
 case "status":

   $("#status").innerHTML=icon("pad")+(data?"<span></span>":"");
   $("#status").title=data?"Emulator available":"Game controller";
   if($("#overlay").hidden)show(page);
   break;
 case "scanning":toast(data);break;
 case "linked":
   linkedId=data;state.hiddenIds=state.hiddenIds.filter(id=>id!==data);persist();toast("Folder linked. Your game stays in place.");break;
 case "synced":{
   const list=JSON.parse(data);
   thumbnails.clear();
   for(const game of list)if(game.thumb)thumbnails.set(game.id,game.thumb);
   const fresh=list.filter(g=>!state.hiddenIds.includes(g.id)&&!state.games.some(x=>x.id===g.id)).map(({id,title})=>({id,title}));
   const keep=state.games.filter(g=>list.some(x=>x.id===g.id));
   if(fresh.length||keep.length!==state.games.length)index=0;
   const sources=new Map(list.map(x=>[x.id,x]));
   state.games=[...fresh,...keep].map(game=>{
     const {linked,missing,local,scan}=sources.get(game.id);
     return {...game,linked:!!linked,missing:!!missing,local:!!local,scan:typeof scan==="string"?scan:""};
   });
   persist();
   if(linkedId&&sources.has(linkedId)){
     index=Math.max(0,state.games.findIndex(x=>x.id===linkedId));linkedId="";show("home");break;
   }
   if($("#overlay").hidden&&page!=="settings")show(page);
   break;
 }

 case "viewport":{
  const ratio=Number(data);
  if(Number.isFinite(ratio)&&ratio>0&&ratio!==viewRatio){
   viewRatio=ratio;
   document.documentElement.style.setProperty("--vh",ratio+"vw");
   if(page==="home"&&$("#overlay").hidden&&$("#rail"))choose(index,true);
  }
  break;
 }
 case "key":keys(data);break;

 case "game":{const game=JSON.parse(data);if($("#gid")){$("#gid").value=game.id;$("#name").value=game.title.slice(0,64);art="";if(game.art)cover(game.art);focusEl($('[data-action="pin"]'));}break;}
 case "cover":cover(data);break;
 case "error":case "notice":toast(data);break;
 }
};
function keys(key){
 let dialog=!$("#overlay").hidden,cur=document.activeElement;
 if(key==="Escape"){action("back");return;}
 if(cur?.tagName==="INPUT"){
   if(key==="Enter")focusEl(cur.id==="name"?$("#gid"):$('[data-action="pin"]'));
   else if(key==="ArrowDown"||key==="ArrowUp")focusEl(key==="ArrowDown"?$('[data-action="pin"]'):$('[data-action="folder"]'));
   return;
 }
 document.body.classList.add("pad");
 if(!dialog&&(key==="PageUp"||key==="PageDown")){
  const pages=["home","collection","settings"];
  action(pages[(pages.indexOf(page)+(key==="PageDown"?1:2))%3]);return;
 }
 if(key==="Options"&&!dialog&&page==="home"&&titles()[index].game){action("game-"+titles()[index].game.id);return;}
 if(key==="Enter"){if(cur?.tagName==="BUTTON")cur.click();else if(page==="home"&&!dialog)action("activate");return;}
 if(!key.startsWith("Arrow"))return;
 if(!dialog&&page==="home"&&(cur?.classList.contains("tile")||cur===document.body)){
   if(key==="ArrowLeft"||key==="ArrowRight")choose(index+(key==="ArrowRight"?1:-1));
   else focusEl(key==="ArrowUp"?$("nav .active"):$("footer button"));
   return;
 }
 if(!dialog&&page==="home"&&((key==="ArrowDown"&&cur.closest("nav"))||(key==="ArrowUp"&&cur.closest("footer")))){focusEl($(".chosen"));return;}
 if(!dialog&&page==="settings"){
  if(cur.closest(".side")&&key==="ArrowRight"){focusEl($(".right .selected")||$(".right button"));return;}
  if(cur.closest(".right")&&key==="ArrowLeft"&&(!cur.closest(".choices")||!cur.previousElementSibling)&&(!cur.previousElementSibling||!cur.parentElement.classList.contains("actions"))){focusEl($(".here"));return;}
 }
 let options=$$(dialog?"#overlay button,#overlay input":"nav button,main button,footer button").filter(v=>v.tabIndex!==-1&&v.getBoundingClientRect().height);
 if(!options.includes(cur)){focusEl(options[0]);return;}
 let center=v=>{let r=v.getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2];};
 let [x,y]=center(cur),best=null,min=Infinity;
 for(let v of options){
   if(v===cur)continue;
   let [xx,yy]=center(v),h=xx-x,w=yy-y;
   let [dist,side]=key==="ArrowUp"?[-w,h]:key==="ArrowDown"?[w,h]:key==="ArrowLeft"?[-h,w]:[h,w];
   if(dist<3)continue;
   let score=dist+Math.abs(side)*2.4;
   if(score<min){min=score;best=v;}
 }
 if(best)focusEl(best);
 else if(dialog)$(".sheet").scrollBy(0,key==="ArrowUp"?-80:80);
}
document.addEventListener("pointerdown",()=>document.body.classList.remove("pad"));
document.addEventListener("click",e=>{if(e.target===$("#overlay"))closeModal();else action(e.target.closest("[data-action]")?.dataset.action);});
document.addEventListener("keydown",e=>{
 if(e.target.tagName==="INPUT"&&!["Enter","Escape","ArrowUp","ArrowDown"].includes(e.key))return;
 if(["Enter","Escape","ArrowUp","ArrowDown","ArrowLeft","ArrowRight","PageUp","PageDown","Options"].includes(e.key)){e.preventDefault();keys(e.key);}
});
window.addEventListener("resize",()=>{if(page==="home"&&$("#overlay").hidden&&$("#rail"))choose(index,true);});
backdrop();clock();setInterval(clock,12000);show("home");
