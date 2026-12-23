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
let page="home",section="presets",index=0,editing="",art="",activeId="",returnFocus=null,toastTimer,scrollTarget=0;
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
 return [...state.games.map(g=>({game:g,label:g.title,act:"play-"+g.id,sub:g.id+"   ·   Ready to play",color:g.id==="CUSA15000"&&!g.art?"maxi":color(g.id),caption:"Start"})),
 {label:state.games.length?"Manage games":"Add a game",act:"library",sub:state.games.length?"Import more games or manage installed games.":"Finish device setup, then import a game you own.",ic:state.games.length?"pad":"plus",color:"blue",caption:"Import"},

 {label:"Quick settings",act:"settings",sub:"Choose a preset for your Snapdragon 8s Gen 4.",ic:"settings",color:"purple",caption:"Settings"},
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
 $("footer").innerHTML=`<div class="row">${home?footerButton("activate","Select","dot"):footerButton("back","Back","back")}${game?footerButton("saves-"+game.id,"Save Data","save")+footerButton("game-"+game.id,"Options","menu"):footerButton(home?"library":"guide",home?"Add game":"Help",home?"plus":"help")}</div><button data-action="settings" class="tag">${icon("chip")}8s Gen 4 &nbsp;·&nbsp; ${profiles[state.mode].label}</button>`;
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
 const tile=Math.min(innerHeight*.285,innerWidth*.15),gap=parseFloat(getComputedStyle(rail).getPropertyValue("gap"))||0;
 const overflow=Math.max(0,(list.length+.3)*tile+(list.length-1)*gap-innerWidth*.854);
 const offset=Math.max(0,Math.min(overflow,(index-1)*(tile+gap)));
 rail.style.scrollBehavior=(instant||state.still)?"auto":"smooth";rail.scrollLeft=offset;
 focusEl(current);
 $(".detail").innerHTML=`<h1>${esc(card.label)}</h1><p>${esc(card.sub)}</p>`;
 footer();
}
function collection(){
 $("main").innerHTML=`<section class="pane"><div class="between"><h2>Game library</h2><div class="actions">${b("library","Import games","pad")}${b("add","Pin shortcut","plus","primary")}</div></div>
 ${state.games.length?`<div class="shelf">${state.games.map(g=>`<button data-action="game-${g.id}" class="game"><div class="cover ${g.id==="CUSA15000"&&!g.art?"maxi":color(g.id)}">${artFor(g)}</div><span>${esc(g.title)}</span><small>${g.id}</small></button>`).join("")}</div>`:`<div class="list">${row("library","Import your first game","New games appear on Home automatically.","plus")}${row("guide","How to get started","Import games and adjust settings.","help")}</div>`}</section>`;
 focusEl($(".game")||$("main .primary"));footer();
}
function show(next){
 closeModal();page=next;document.body.classList.toggle("sub",page!=="home");document.body.classList.toggle("still",state.still);
 $("#nav").innerHTML=[["home","Home","home"],["collection","Library","library"],["settings","Settings","settings"]].map(([id,label,ic])=>`<button data-action="${id}" class="${id===page?"active":""}">${icon(ic)}${label}</button>`).join("");
 if(page==="home")homeScreen();else if(page==="collection")collection();else settings();
}
function settings(){
 $("main").innerHTML=`<section class="pane"><div class="split"><div class="side">${[["presets","Play style","tune"],["profile","Apply settings","save"],["explain","Game help","help"],["look","Home screen","display"],["engine","Emulator","pad"]].map(([act,title,ic])=>`<button class="navItem ${act===section?"here":""}" data-action="tab-${act}">${icon(ic)}${title}</button>`).join("")}</div><div class="right"></div></div></section>`;
 drawRight();focusEl($(".navItem.here"));footer();
}
function drawRight(){
 let p=profiles[state.mode],body="";
 if(section==="presets"){
  body=`<h2>Play style</h2><p>Choose your default. Game-specific settings take priority.</p><div class="list">${Object.entries(profiles).map(([id,v])=>row("mode-"+id,v.label,v.desc,state.mode===id?"check":"go",state.mode===id)).join("")}</div><div class="actions">${b("tab-profile","Apply settings","arrow","primary")}${b("details","What changes?")}</div>`;
 }else if(section==="profile"){
  body=`<h2>${p.label} · ${p.h}p target</h2><p>Choosing a play style changes the default. Individual game settings take priority.</p><div class="list">${row("apply","Reapply preset","Keep your driver, controls and other preferences.","check")}</div><div class="actions">${b("details","What changes?")}</div>`;
 }else if(section==="explain"){
  body=`<h2>Game help</h2><p>Look for these options under Advanced settings if available. “Inherited” means this game uses your main setting.</p><div class="list">${row("help-heat","My phone gets hot","Turbo, CPU and frame generation")}${row("help-flicker","The picture looks wrong","Driver, screen fit and color glitches")}${row("help-stuck","A game won’t start","CPU, memory and compatibility")}${row("help-normal","What can I leave alone?","Sound, shader files and frame timing")}</div>`;
 }else if(section==="look"){
  body=`<h2>Home screen</h2><p>These changes take effect here immediately.</p><div class="list">${row("motion","Moving background",state.still?"Off":"On",state.still?"go":"check",!state.still)}${row("time","24-hour clock",state.clock24?"On":"Off",state.clock24?"check":"go",state.clock24)}${row("controls","Touch and controller","Show controls","pad")}</div>`;
 }else{
  body=`<h2>Emulator</h2><p>Built in · Bachata S4 0.1.7</p><div class="list">${row("library","Manage games","Import and manage your games.","pad")}${row("advanced","Advanced settings","Drivers, controllers and more.","settings")}${row("about","About PPSS44","Version 0.2","help")}</div>`;
 }
 $(".right").innerHTML=body;
}

const help={
 heat:[["Adreno Turbo Mode","Keeps the graphics chip running hard. Can add heat.","Off"],["CPU preset","Try the default or balanced option before Performance.","Default"],["Big-Core Affinity","Forces work onto faster cores. Let Android choose first.","Off"],["Frame Generation","Extra frames can add lag and heat.","Off"]],
 flicker:[["FP16 Fragment Math","Experimental. May cause shimmering or odd colors.","Off"],["Mali optimizations","Your Snapdragon uses Adreno graphics.","Off"],["Graphics driver","On Snapdragon 8s Gen 4, start with the bundled Gen8 driver. Import a compatible version if needed.","Gen8"],["Display Mode","Keeps the picture in proportion. Black bars are normal.","Fit"],["Orientation","Keeps the phone sideways during play.","Landscape"]],
 stuck:[["CPU preset","Back off Performance if a game freezes.","Default"],["Copy GPU Buffers","Some games need this. Keep the emulator’s chosen value.","Inherit"],["Direct Memory Access","Use the game’s default unless a tested fix says otherwise.","Inherit"],["Driver packages","Use a driver made for this emulator’s Linux runtime. Android-only driver ZIPs may not work.","Check"],["Game compatibility","Check the exact title and update. Some games cannot run yet.","Check"]],
 normal:[["Audio Backend","This plays game sound. Change it only for sound issues.","SDL"],["Dump Shaders","Writes files for debugging. This is separate from the shader cache.","Off"],["Present Mode","Controls when pictures appear. Mailbox is a good first choice.","Mailbox"],["Full Screen","Use the whole display area.","On"]]
};
function linkDialog(g=null){
 editing=g?.id||"";art=g?.art||"";
 modal(g?"Edit shortcut":"Add a game",`<p>${g?"Only the home shortcut will change.":"For a hidden game, pick its folder or enter its ID. Use Import games to install a new game."}</p>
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
 modal("Getting started",`<div class="list">${row("library","1. Set up PPSS44","Install the included runtime once. Choose a compatible driver if prompted.","pad")}${row("library","2. Import your game","Add a game you own. Press Back after importing to see it on Home.","plus")}${row("settings","3. Choose a play style","Balanced is already selected. You can change it any time.","settings")}${row("controls","Controls","Touch, D-pad and buttons.","pad")}</div>`);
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

 case "mbtip":modal("Maxiboost ON",`<p>Start with Balanced. Change one setting at a time and compare the same fight.</p><div class="list">${info("Dump Shaders","Skip writing debug files.","Off")}${info("Driver","If a driver works well, keep it.","Keep")}${info("Phone getting warm?","Switch to the Cooler play style and restart the game.","540p")}</div><div class="actions">${b("settings","Play style","tune","primary")}${b("close","Done")}</div>`);break;

 case "home":case "collection":case "settings":if(key==="settings")section="presets";show(key);break;
 case "select":if(index===+arg)action("activate");else choose(+arg);break;
 case "activate":action(titles()[index].act);break;
 case "tab":section=arg;show("settings");break;
 case "mode":state.mode=arg;persist();drawRight();footer();focusEl($(".right .selected"));action("apply");break;
 case "apply":send("apply",makeProfile(state.mode));break;

 case "advanced":case "library":case "play":closeModal();send(key,{id:g?.id||""});break;
 case "guide":guide();break;
 case "add":linkDialog();break;
 case "game":if(g)modal(g.title,`<p>${g.id}</p><div class="actions">${b("play-"+arg,"Start","start","primary")}${b("saves-"+arg,"Save Data","save")}${b("edit-"+arg,"Edit shortcut","settings")}${arg==="CUSA15000"?b("mbtip","Game tips","help"):""}</div>`);break;
 case "edit":if(g)linkDialog(g);break;
 case "remove":activeId=editing;modal("Unpin this game?",`<p>Its game files and saves will stay in PPSS44.</p><div class="actions">${b("close","Keep shortcut","","primary")}${b("confirm","Unpin")}</div>`);break;
 case "confirm":state.hiddenIds.push(activeId);state.games=state.games.filter(g=>g.id!==activeId);persist();index=0;show(page);break;
 case "pin":pin();break;

 case "cover":case "folder":case "website":case "exit":send(key);break;

 case "details":{let p=profiles[state.mode];modal("Inside "+p.label,`<p>These are requested values. Some games set their own resolution or need a specific patch.</p><div class="list">${info("Picture","Target size, in full screen.",p.w+" × "+p.h)}${info("Frame timing",p.timing==="Mailbox"?"Shows the latest ready frame.":"Displays frames in order.",p.timing)}${info("Sound","Standard audio output.","SDL")}${info("Graphics cache","Keep reusable graphics data.","On")}${info("Dump Shaders","Skip writing debug files.","Off")}${state.mode==="safe"?info("Extra compatibility","Copy graphics buffers and turn off direct memory access.","On"):""}</div><p>CPU, Turbo, FP16 and the driver are separate. See Game help.</p><div class="actions">${b("tab-explain","Game help","help")}${b("close","Done","","primary")}</div>`);break;}
 case "controls":modal("Controls",`<div class="list">${info("Choose a tile","Swipe or tap a different tile.","D-pad")}${info("Open selection","Tap the highlighted tile.","A / Enter")}${info("Go back","Use Android Back.","B / Esc")}${info("Switch tabs","Tap Home, Library or Settings.","L1 / R1")}${info("Edit a game","Select a game, then tap Options.","Start")}</div>`);break;
 case "about":modal("PPSS44  ·  0.2",`<p>Independent build based on Bachata S4 0.1.7, shadPS4, FEX and Box64. No affiliation with Sony or PPSSPP. Use only games you have the right to play.</p><div class="actions">${b("website","PPSS44 on GitHub","arrow")}</div>`);break;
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
 case "status":

   $("#status").innerHTML=icon("pad")+(data?"<span></span>":"");
   $("#status").title=data?"Emulator available":"Game controller";
   if($("#overlay").hidden)show(page);
   break;
 case "synced":{
   const list=JSON.parse(data);
   thumbnails.clear();
   for(const game of list)if(game.thumb)thumbnails.set(game.id,game.thumb);
   const fresh=list.filter(g=>!state.hiddenIds.includes(g.id)&&!state.games.some(x=>x.id===g.id)).map(({id,title})=>({id,title}));
   const keep=state.games.filter(g=>list.some(x=>x.id===g.id));
   if(fresh.length||keep.length!==state.games.length){state.games=[...fresh,...keep];persist();index=0;}
   if($("#overlay").hidden&&page!=="settings")show(page);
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
  if(cur.closest(".right")&&key==="ArrowLeft"&&(!cur.previousElementSibling||!cur.parentElement.classList.contains("actions"))){focusEl($(".here"));return;}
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
