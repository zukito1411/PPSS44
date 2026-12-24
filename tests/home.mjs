import {readFileSync} from 'node:fs';
import assert from 'node:assert/strict';
import vm from 'node:vm';
const {parseHTML}=await import(process.env.DOM_LIB||'linkedom/worker');
const read=name=>readFileSync("app/assets/"+name,"utf8");
let store={},calls=[],back;
function setup(){
 const {document,window}=parseHTML(read("index.html"));
 window.HTMLElement.prototype.scrollIntoView=function(){};
 window.HTMLElement.prototype.focus=function(){Object.defineProperty(document,"activeElement",{configurable:true,value:this});};
 window.HTMLElement.prototype.getBoundingClientRect=function(){return {x:1,y:2,width:50,height:36}};
 const env={document,window:{Deck:{handleBack:value=>back=value,send:(cmd,data)=>calls.push([cmd,data])},addEventListener(){}},innerHeight:400,innerWidth:875,console,
  localStorage:{getItem:k=>store[k],setItem:(k,v)=>store[k]=v},matchMedia:()=>({matches:false}),getComputedStyle:()=>({fontSize:"14px",getPropertyValue:()=>"10px"}),setInterval(){},setTimeout(){},clearTimeout(){}};
 const ctx=vm.createContext(env);
 vm.runInContext(read("home.js"),ctx);
 const q=s=>document.querySelector(s);
 function tap(id){let el=q(`[data-action="${id}"]`);assert.ok(el,"expected button "+id);el.click();}
 return {q,tap,receive:env.window.receive,ctx};
}
let {q,tap,receive}=setup();
const last=(cmd,id="")=>assert.deepEqual(calls.at(-1),[cmd,id]);
const key=button=>receive("key",button);
const sync=games=>receive("synced",JSON.stringify(games));
const ps4={id:"CUSA15000",title:"Gundam Maxiboost ON",platform:"PS4",installed:true,linked:true};
const ps5={id:"PPSA12345",title:"Second game",platform:"PS5",installed:true};
const pending={id:"TEST00001",title:"<img src=x> Test",platform:"PS4",installed:false};
assert.equal(q("h1").textContent,"Add a game");
receive("viewport","0.46");
assert.equal(q("html").style.getPropertyValue("--vh"),"0.46vw");
for(const bad of ["0","NaN","-1","Infinity"])receive("viewport",bad);
assert.equal(q("html").style.getPropertyValue("--vh"),"0.46vw");
tap("activate");assert.ok(back);tap("library");last("library");assert.equal(back,false);
tap("activate");tap("add");last("add");

sync([ps4,ps5,pending,{id:'bad"id'}]);
assert.equal(q("h1").textContent,ps4.title);
assert.match(q(".detail").textContent,/Play from folder/);
assert.equal(q(".chosen .caption").textContent,"Start");
const jpeg="data:image/jpeg;base64,QQ==";
receive("cover",JSON.stringify({id:ps4.id,art:jpeg}));
assert.equal(q(".chosen img").getAttribute("src"),jpeg);
assert.equal(q(".chosen .caption").textContent,"Start");
assert.ok(!JSON.stringify(store).includes("base64"));
key("Options");assert.ok(q(".sheet"));key("Escape");
assert.equal(q(".sheet"),null);assert.equal(back,false);
tap("activate");tap("local-"+ps4.id);last("play",ps4.id);
key("Enter");last("play",ps4.id);
for(const route of ["gamesettings","details","saves","patches","trophies"]){
 tap("game-"+ps4.id);q(".sheet [data-action="+route+"-"+ps4.id+"]").click();last(route,ps4.id);
}
tap("game-"+ps4.id);tap("engine-"+ps4.id);tap("prepare-"+ps4.id);
tap("officialHome");last("officialHome");
tap("official-"+ps4.id);last("official",ps4.id);
receive("unavailable",ps4.id);
assert.match(q(".sheet").textContent,/Install the official/);
tap("close");tap("activate");last("play",ps4.id);
key("Options");tap("engine-"+ps4.id);tap("prepare-"+ps4.id);tap("official-"+ps4.id);
receive("opened",ps4.id);tap("activate");last("official",ps4.id);
assert.match(q(".detail").textContent,/Bachata S4/);

key("ArrowRight");assert.equal(q("h1").textContent,ps5.title);
key("Enter");last("play",ps5.id);
key("Options");assert.equal(q("[data-action=engine-"+ps5.id+"]"),null);key("Escape");
key("ArrowRight");assert.equal(q("h1").textContent,pending.title);assert.ok(!q("h1 img"));
assert.equal(q(".chosen .caption").textContent,"Open");key("Enter");last("details",pending.id);
key("ArrowRight");assert.equal(q("h1").textContent,"Manage games");
key("ArrowLeft");key("ArrowLeft");
sync([ps5,ps4]);assert.equal(q(".chosen").dataset.game,ps5.id);
key("PageDown");assert.ok(q(".shelf"));assert.ok(back);
tap("game-"+ps4.id);key("Escape");assert.ok(back);assert.ok(q(".shelf img"));
key("PageDown");tap("native");last("settings");
for (const option of ["drivers","downloads","compatibility","friends","profile","notifications","allPatches","allTrophies"]){
 tap(option);last(option);
}
key("Escape");assert.equal(back,false);assert.equal(q(".chosen").dataset.game,ps5.id);
({q,tap,receive}=setup());
sync([ps4,ps5]);assert.equal(q(".chosen").dataset.game,ps5.id);
key("ArrowLeft");tap("activate");last("official",ps4.id);
sync([]);assert.equal(q("h1").textContent,"Add a game");
const imported={...ps4,id:"GAME-b7f91ae1-a8a5-435c-bbb3-678235f1aac3",title:"Folder import"};
sync([{id:".."}, {id:"../bad"},imported]);
assert.equal(q(".chosen").dataset.game,imported.id);
key("Options");assert.equal(q("[data-action=engine-"+imported.id+"]"),null);
tap("gamesettings-"+imported.id);last("gamesettings",imported.id);
tap("activate");last("play",imported.id);
console.log("PASS: original tile rail, covers, library sync, navigation, per-game launches and native commands.");
