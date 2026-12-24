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
function send(cmd,id=""){
 if(window.Deck)window.Deck.send(cmd,id);
 else toast("Open PPSS44 on Android to use this option.");
}
const state={category:"play",games:[],still:matchMedia("(prefers-reduced-motion:reduce)").matches,clock24:false};
let page="home",index=0,returnFocus=null,toastTimer,scrollTarget=0;
// Use the Android view's proportions even if WebView reports a zero CSS height.
let viewRatio=0;
function layout(){
 if(page==="home"&&$("#overlay").hidden&&$("#rail"))choose(index,true);
}
function pref(name,value){
 try{
  if(value===undefined)return localStorage.getItem("ppss44.deck."+name);
  localStorage.setItem("ppss44.deck."+name,value);
 }catch(_){}
}
function summary(g){
 if(!g.installed)return "View details";
 return g.linked?"Play from folder":"Ready to play";
}
function toast(s){clearTimeout(toastTimer);$("#toast").textContent=s;$("#toast").classList.add("on");toastTimer=setTimeout(()=>$("#toast").classList.remove("on"),4100);}
function clock(){$("time").textContent=new Date().toLocaleTimeString("en-US",{hour:"numeric",minute:"2-digit",hour12:!state.clock24});}
function backdrop(){
 $("#bands").innerHTML=Array.from({length:20},(_,i)=>`<path opacity="${.33-i*.014}" stroke-width=".83" d="M-200 ${317-i*2} C400 ${-8-i*3} 689 ${1040+i*5} 1810 ${142-i*10}"/>`).join("");
 let seed=337;function rnd(){seed=seed*16807%2147483647;return seed/2147483647;}
 $("#dust").innerHTML=Array.from({length:55},()=>`<circle cx="${rnd()*1600}" cy="${rnd()*760}" r="${.5+rnd()*2.3}" opacity="${.12+rnd()*.42}"/>`).join("");
}
function updateBack(){window.Deck?.handleBack?.(page!=="home"||!$("#overlay").hidden);}
function modal(title,html){
 if($("#overlay").hidden)returnFocus=document.activeElement;
 $("#overlay").hidden=false;updateBack();
 $("#overlay").innerHTML=`<section class="sheet" role="dialog" aria-modal="true" aria-label="${esc(title)}"><div class="between"><h2>${esc(title)}</h2><button class="close" aria-label="Close" data-action="close">${icon("x")}</button></div>${html}</section>`;
 focusEl($("#overlay button.primary")||$("#overlay .listItem[data-action]")||$("#overlay .button")||$(".close"));
}
function closeModal(){
 $("#overlay").hidden=true;$("#overlay").innerHTML="";updateBack();
 if(returnFocus?.isConnected)focusEl(returnFocus);returnFocus=null;
 if(state.refreshOnClose){state.refreshOnClose=false;if(page==="home")homeScreen();else if(page==="collection")collection();}
}
function focusEl(el){if(el){el.focus({preventScroll:true});if(!el.classList.contains("tile"))el.scrollIntoView({block:"nearest",inline:"nearest"});}}
function titles(){
 return [...state.games.map(g=>({game:g,label:g.title,act:"play-"+g.id,sub:g.platform+"   ·   "+g.id+"   ·   "+summary(g),color:g.id==="CUSA15000"&&!g.art?"maxi":color(g.id),caption:"Start"})),
 {label:state.games.length?"Manage games":"Add a game",act:"sources",sub:"Play from an existing game folder or import a copy.",ic:state.games.length?"pad":"plus",color:"blue",caption:"Add"},

 {label:"Quick settings",act:"settings",sub:"Manage graphics drivers, performance and controls.",ic:"settings",color:"purple",caption:"Settings"},
 {label:"Game library",act:"collection",sub:"Browse your games and open game options.",ic:"library",color:"indigo",caption:"Library"},
 {label:"Getting started",act:"guide",sub:"Learn how to play and what each setting does.",ic:"help",color:"coral",caption:"Help"}];
}
const color=id=>["indigo","teal","coral","purple","ink","blue"][(Number(id.slice(-3))||0)%6];
const thumbnails=new Map();
const artFor=g=>renderArt(g,g.art||thumbnails.get(g.id));
const renderArt=(g,picture)=>picture&&/^data:image\/jpeg;base64,[a-zA-Z0-9+/=]+$/.test(picture)?`<img draggable="false" alt="" src="${picture}">`:g.id==="CUSA15000"?'<div class="mb"><em>MAXI</em><em>BOOST</em><i>ON</i></div>':`<strong>${esc(g.title.split(/\s+/).slice(0,2).map(t=>t[0]).join("").toUpperCase())}</strong>`;
const footerButton=(act,label,ic)=>`<button data-action="${act}">${icon(ic)}${label}</button>`;
function footer(){
 let home=page==="home",game=home&&titles()[index]?.game;
 $("footer").innerHTML=`<div class="row">${home?footerButton("activate","Select","dot"):footerButton("back","Back","back")}${game?footerButton("saves-"+game.id,"Save Data","save")+footerButton("game-"+game.id,"Options","menu"):footerButton(home?"sources":"guide",home?"Add game":"Help",home?"plus":"help")}</div>${page==="settings"?footerButton("reference","Settings guide","help"):'<button data-action="settings" class="tag">'+icon("chip")+(game?game.platform:"PPSS44")+' &nbsp;·&nbsp; Settings</button>'}`;
}
function homeScreen(){
 const list=titles();index=Math.max(0,Math.min(index,list.length-1));
 $("main").innerHTML=`<div id="rail">${list.map((t,i)=>`<button class="tile ${t.color}" data-game="${t.game?.id||''}" data-action="select-${i}" aria-label="${esc(t.label)}" tabindex="-1">${t.game?artFor(t.game):icon(t.ic)}<span class="caption"></span></button>`).join("")}</div><section class="detail"></section>`;
 let start=0;
 $("#rail").addEventListener("touchstart",e=>start=e.touches[0].clientX,{passive:true});
 $("#rail").addEventListener("touchend",e=>{let delta=e.changedTouches[0].clientX-start;if(Math.abs(delta)>30){if(e.cancelable)e.preventDefault();choose(index+(delta<0?1:-1));}},{passive:false});
 $("#rail").addEventListener("wheel",e=>{if(Date.now()<scrollTarget)return;scrollTarget=Date.now()+180;choose(index+(e.deltaY+e.deltaX>0?1:-1));});
 choose(index,true);
}
function choose(n,instant=false){
 const list=titles();index=Math.min(list.length-1,Math.max(0,n));
 const card=list[index];
 if(state.games.length)pref("selection",card.act);
 $$(".tile").forEach((x,i)=>{
   const yes=i===index;
   x.classList.toggle("chosen",yes);x.tabIndex=yes?0:-1;
   x.setAttribute("aria-pressed",String(yes));
   x.querySelector(".caption").innerHTML=yes?(icon("start")+(list[i].game?.installed?"Start":"Open")):(list[i].game?"":list[i].caption);
 });
 const rail=$("#rail"),current=$(".chosen");
 const height=viewRatio?innerWidth*viewRatio:innerHeight;
 const tile=Math.min(height*.285,innerWidth*.15),gap=parseFloat(getComputedStyle(rail).getPropertyValue("gap"))||0;
 const overflow=Math.max(0,(list.length+.3)*tile+(list.length-1)*gap-innerWidth*.854);
 const offset=Math.max(0,Math.min(overflow,(index-1)*(tile+gap)));
 rail.style.scrollBehavior=(instant||state.still)?"auto":"smooth";rail.scrollLeft=offset;
 focusEl(current);
 $(".detail").innerHTML=`<h1>${esc(card.label)}</h1><p>${esc(card.sub)}</p>`;
 footer();
}
function collection(){
 $("main").innerHTML=`<section class="pane collection"><div class="between"><h2>Game library</h2><div class="actions">${b("add","Add a game","plus","primary")}${b("library","Manage games","menu")}</div></div>
 ${state.games.length?`<div class="shelf">${state.games.map(g=>`<button data-action="game-${g.id}" class="game"><div data-game="${g.id}" class="cover ${g.id==="CUSA15000"&&!g.art?"maxi":color(g.id)}">${artFor(g)}</div><span>${esc(g.title)}</span><small>${g.id}</small></button>`).join("")}</div>`:`<div class="list">${row("sources","Add your first game","Pick a game folder or import a copy.","plus")}${row("guide","How to get started","Add games and adjust settings.","help")}</div>`}</section>`;
 focusEl($(".game")||$("main .primary"));footer();
}
function show(next){
 page=next;closeModal();document.body.classList.toggle("sub",page!=="home");document.body.classList.toggle("still",state.still);
 $("#nav").innerHTML=[["home","Home","home"],["collection","Library","library"],["settings","Settings","settings"]].map(([id,label,ic])=>`<button data-action="${id}" class="${id===page?"active":""}">${icon(ic)}${label}</button>`).join("");
 if(page==="home")homeScreen();else if(page==="collection")collection();else settings();
}
const groups={
 play:["Play","pad",[
 ["native","All settings","Adjust the picture, speed, sound and controls for all games.","tune"],
 ["drivers","Graphics drivers","Install a driver ZIP, then select it for the matching engine.","chip"],
 ["compatibility","Compatibility","Check game reports and suggested settings.","display"]]],
 games:["Games","library",[
 ["library","Manage games","Open the full library and manage installed games.","library"],
 ["downloads","Downloads","Check transfers and installation progress.","arrow"],
 ["allPatches","Patches","Find available changes for your games.","tune"],
 ["allTrophies","Trophies","See what you’ve earned across games.","check"]]],
 profile:["Profile","home",[
 ["profile","My profile","View your activity and progress.","home"],
 ["friends","Friends","See your friends list.","pad"],
 ["notifications","Notifications","Read recent updates.","menu"]]],
 help:["Help","help",[
 ["reference","Settings guide","Find a setting by name, technical term or symptom.","settings"],
 ["guide","Getting started","Add games and choose graphics drivers.","folder"],
 ["controls","Controller shortcuts","Move through the dashboard without touching the screen.","pad"]]]
};
function settings(keepSide=false){
 const [title,ic,items]=groups[state.category];
 $("main").innerHTML=`<section class="pane quick"><div class="split">
 <div class="side">${Object.entries(groups).map(([id,[label,image]])=>`<button class="navItem ${state.category===id?"here":""}" aria-pressed="${state.category===id}" data-action="group-${id}">${icon(image)}${label}</button>`).join("")}</div>
 <div class="right"><h2>${title}</h2><div class="list">${items.map(x=>row(...x)).join("")}</div></div></div></section>`;
 focusEl(keepSide?$(".side .here"):$("main .listItem"));footer();
}
function reference(){
 modal("Settings guide",`<div class="guide"><input id="lookup" type="search" autocomplete="off" placeholder="Search settings, e.g. sound, blurry, GPU" aria-label="Search settings">
 <div class="filters"></div><div id="results" tabindex="0"></div></div>`);
 $(".sheet").classList.add("manual");
 const topics=["All","Picture","Sound","Controls","System","Troubleshooting","PS5"];
 $(".filters").innerHTML=topics.map((t,i)=>`<button data-action="topic-${i}" aria-pressed="${i===0}">${t}</button>`).join("");
 $("#lookup").addEventListener("input",explain);
 explain();focusEl($(".filters button"));
}
function explain(){
 const topic=$(".filters [aria-pressed=true]").textContent;
 const words=$("#lookup").value.toLowerCase().trim().split(/\s+/);
 const entries=window.PPSS44Guide||[];
 const matches=entries.filter(([group,key,title,help])=>
  (topic==="All"||group===topic)&&words.every(w=>(group+" "+key+" "+title+" "+help).toLowerCase().includes(w)));
 const results=$("#results");
 const intro=topic==="All"&&!words[0]?`<article><b>One game or all games?</b><p>Use All settings for every game. To change one, highlight its tile and open Options → Game settings. Use main setting returns it to your usual choice.</p></article>
 <article><b>Android or Linux?</b><p>Choose Native Bionic for Android drivers or glibc for Linux drivers. Installing a ZIP adds it to your list. Select it to start using it.</p></article>`:"";
 results.innerHTML=intro+matches.map(([group,key,title,help])=>`<article><b>${esc(title)}</b><p>${esc(help)}</p><small>${esc(group)} · ${esc(key)}</small></article>`).join("")+(matches.length?"":"<p>No matches. Try a shorter word or choose All.</p>");
 results.scrollTop=0;
}
function gameOptions(g){
 let id=g.id;
 modal(g.title,`<p>${g.platform} · ${id} · ${summary(g)}</p><div class="actions">
 ${b("play-"+id,g.installed?"Start":"Open","start","primary")}
 ${b("details-"+id,"Game details","menu")}
 ${b("compat-"+id,"Compatibility","display")}
 ${b("gamesettings-"+id,"Game settings","settings")}
 ${b("saves-"+id,"Save Data","save")}
 ${b("patches-"+id,"Patches","tune")}
 ${b("trophies-"+id,"Trophies","dot")}</div>`);
 $(".sheet").classList.add("gameSheet");
}
function action(a){
 if(!a)return;
 const split=a.indexOf("-"),key=split<0?a:a.slice(0,split),arg=split<0?"":a.slice(split+1);
 const g=state.games.find(game=>game.id===arg);
 switch(key){
 case "home":case "collection":case "settings":show(key);break;
 case "select":if(index===+arg)action("activate");else choose(+arg);break;
 case "activate":action(titles()[index].act);break;
 case "sources":modal("Add a game",`<div class="list">
 ${row("add","Add a game","Pick a game folder or a PKG file.","folder")}
 ${row("library","Manage games","Open the full game library.","library")}
 ${row("downloads","Downloads","Check installation progress.","arrow")}</div>`);break;
 case "group":if(groups[arg]){state.category=arg;settings(true);}break;
 case "reference":reference();break;
 case "topic":for(const el of $$(".filters button"))el.setAttribute("aria-pressed",String(el.dataset.action===a));explain();break;
 case "game":if(g)gameOptions(g);break;
 case "play":
  if(!g)break;
  if(!g.installed){closeModal();send("details",arg);break;}
  closeModal();send("play",arg);break;
 case "compat":if(g){closeModal();send("gameCompat",arg);}break;
 case "gamesettings":case "saves":case "patches":case "details":case "trophies":
  if(g){closeModal();send(key,arg);}break;
 case "add":case "library":case "drivers":case "native":case "friends":case "allTrophies":case "allPatches":case "downloads":case "notifications":case "profile":case "compatibility":
  closeModal();send(key==="native"?"settings":key);break;
 case "guide":modal("Getting started",`<div class="list">
 ${row("add","Add a game","Choose your extracted game folder or PKG.","folder")}
 ${row("drivers","Select your driver","After installing a driver, select it to use it.","chip")}
 ${row("controls","Controls","Navigate with touch or a controller.","pad")}</div>`);break;
 case "controls":modal("Controls",`<div class="list">${info("Choose a tile","Swipe or tap a different tile.","D-pad")}${info("Open selection","Tap the highlighted tile.","A / Enter")}${info("Go back","Use Android Back.","B / Esc")}${info("Switch tabs","Tap Home, Library or Settings.","L1 / R1")}${info("Edit a game","Select a game, then tap Options.","Start")}</div>`);break;
 case "exit":send("exit");break;
 case "close":closeModal();break;
 case "back":if(!$("#overlay").hidden)closeModal();else if(page!=="home")show("home");else modal("Leave PPSS44?",`<div class="actions">${b("close","Stay","","primary")}${b("exit","Exit")}</div>`);break;
 }
}
window.receive=(type,data)=>{
 switch(type){
 case "viewport":{
  const ratio=Number(data);
  if(!Number.isFinite(ratio)||ratio<=0||ratio===viewRatio)break;
  viewRatio=ratio;
  document.documentElement.style.setProperty("--vh",ratio+"vw");
  layout();
  break;
 }
 case "synced":{
  const previous=titles()[index]?.game?.id;
  const games=JSON.parse(data).filter(g=>typeof g.id==="string"&&/^[A-Za-z0-9._-]+$/.test(g.id)&&g.id!=="."&&g.id!=="..");
  for(const game of games)game.title=game.title||game.id;
  if(JSON.stringify(state.games)===JSON.stringify(games))return;
  state.games=games;
  for(const id of thumbnails.keys())if(!games.some(g=>g.id===id))thumbnails.delete(id);
  const target=previous?"play-"+previous:pref("selection");
  index=Math.max(0,titles().findIndex(t=>t.act===target));
  if(page!=="settings"&&$("#overlay").hidden)show(page);
  else if(page!=="settings")state.refreshOnClose=true;
  break;
 }
 case "cover":{
  const {id,art}=JSON.parse(data),g=state.games.find(x=>x.id===id);
  if(!g||!/^data:image\/jpeg;base64,[a-zA-Z0-9+/=]+$/.test(art))break;
  thumbnails.set(id,art);
  const tile=$('[data-game="'+id+'"]');
  if(tile){
   const caption=tile.querySelector(".caption");
   tile.innerHTML=artFor(g);
   if(caption)tile.appendChild(caption);
  }
  break;
 }
 case "controller":$("#status").innerHTML=data==="connected"?icon("pad"):"";break;
 case "key":keys(data);break;
 case "error":toast(data);break;
 }
};
function keys(key){
 let dialog=!$("#overlay").hidden,cur=document.activeElement;
 if(key==="Escape"){action("back");return;}
 document.body.classList.add("pad");
 if(!dialog&&(key==="PageUp"||key==="PageDown")){
  const pages=["home","collection","settings"];
  action(pages[(pages.indexOf(page)+(key==="PageDown"?1:2))%3]);return;
 }
 if(key==="Options"&&!dialog&&page==="home"&&titles()[index].game){action("game-"+titles()[index].game.id);return;}
 if(key==="Enter"){if(cur?.tagName==="BUTTON")cur.click();else if(cur?.tagName==="INPUT")focusEl($(".filters [aria-pressed=true]"));else if(page==="home"&&!dialog)action("activate");return;}
 if(!key.startsWith("Arrow"))return;
 if(dialog&&$("#results")&&cur?.closest(".filters")&&(key==="ArrowDown"||(key==="ArrowUp"&&$("#results").scrollTop>0))){
  $("#results").scrollBy(0,(key==="ArrowDown"?1:-1)*$("#results").clientHeight*.72);return;
 }
 if(!dialog&&page==="settings"&&cur?.closest(".side")&&key==="ArrowRight"){focusEl($(".right button"));return;}
 if(!dialog&&page==="settings"&&cur?.closest(".right")&&key==="ArrowLeft"){focusEl($(".side .here"));return;}
 if(!dialog&&page==="home"&&(cur?.classList.contains("tile")||cur===document.body)){
   if(key==="ArrowLeft"||key==="ArrowRight")choose(index+(key==="ArrowRight"?1:-1));
   else focusEl(key==="ArrowUp"?$("nav .active"):$("footer button"));
   return;
 }
 if(!dialog&&page==="home"&&((key==="ArrowDown"&&cur.closest("nav"))||(key==="ArrowUp"&&cur.closest("footer")))){focusEl($(".chosen"));return;}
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
window.addEventListener("resize",layout);
document.addEventListener("focusin",e=>{
 if(e.target===document.querySelector("#lookup"))document.body.classList.remove("pad");
});
backdrop();clock();setInterval(clock,12000);show("home");
