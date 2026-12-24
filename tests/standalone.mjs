import {readFileSync} from 'node:fs';
import assert from 'node:assert/strict';
import vm from 'node:vm';
const {parseHTML}=await import(process.env.DOM_LIB||'linkedom/worker');
const read=name=>readFileSync("app/assets/"+name,"utf8");
let store={},calls=[];
function setup(){
 const {document,window}=parseHTML(read("index.html"));
 window.HTMLElement.prototype.scrollIntoView=function(){};
 window.HTMLElement.prototype.focus=function(){Object.defineProperty(document,"activeElement",{configurable:true,value:this});};
 window.HTMLElement.prototype.getBoundingClientRect=function(){return {x:1,y:2,width:50,height:36}};
 const env={document,window:{Deck:{send:(cmd,data)=>calls.push([cmd,data])},addEventListener(){}},innerHeight:400,innerWidth:875,console,
  localStorage:{getItem:k=>store[k],setItem:(k,v)=>store[k]=v},matchMedia:()=>({matches:false}),getComputedStyle:()=>({fontSize:"14px",getPropertyValue:()=>"10px"}),setInterval(){},setTimeout(){},clearTimeout(){}};
 const ctx=vm.createContext(env);
 vm.runInContext(read("profile.js")+"\n"+readFileSync("integration/standalone.js","utf8"),ctx);
 const q=s=>document.querySelector(s);
 function tap(id){let el=q(`[data-action="${id}"]`);assert.ok(el,"expected button "+id);el.click();}
 return {q,tap,receive:env.window.receive,ctx};
}
let {q,tap,receive,ctx}=setup();
receive("status","built-in");
assert.equal(q("h1").textContent,"Add a game");
tap("activate");tap("library");assert.equal(calls.at(-1)[0],"library");
tap("activate");tap("link");assert.deepEqual(calls.at(-1),["link",'{"id":""}']);
receive("linked","CUSA15000");
receive("synced",'[{"id":"CUSA15000","title":"Gundam Maxiboost ON","linked":true,"thumb":"data:image/jpeg;base64,QQ=="}]');
assert.equal(q("h1").textContent,"Gundam Maxiboost ON");
assert.equal(q(".tile img").getAttribute("src"),"data:image/jpeg;base64,QQ==");
assert.ok(!store.ppss44.includes("base64"));
tap("activate");assert.deepEqual(calls.at(-1),["play",'{"id":"CUSA15000"}']);
assert.match(q(".detail").textContent,/Play from folder/);
receive("synced",'[{"id":"CUSA15000","linked":true,"missing":true,"local":true,"scan":"301 files · 7 folders · 30.0 MB"}]');
assert.match(q(".detail").textContent,/unavailable/);
tap("game-CUSA15000");assert.match(q(".sheet").textContent,/301 files/);tap("link-CUSA15000");assert.deepEqual(calls.at(-1),["link",'{"id":"CUSA15000"}']);
tap("game-CUSA15000");tap("detach-CUSA15000");assert.match(q(".sheet").textContent,/imported copy/);
tap("unlink-CUSA15000");assert.deepEqual(calls.at(-1),["unlink",'{"id":"CUSA15000"}']);
receive("synced",'[{"id":"CUSA15000","local":true}]');
assert.match(q(".detail").textContent,/Ready to play/);
tap("game-CUSA15000");tap("advanced-CUSA15000");assert.deepEqual(calls.at(-1),["advanced",'{"id":"CUSA15000"}']);
tap("saves-CUSA15000");assert.equal(calls.at(-1)[0],"zipList");
receive("backups",JSON.stringify({id:"CUSA15000",items:[{name:"1700000000000-id.zip",bytes:4096}]}));
tap("zipin");assert.equal(calls.at(-1)[0],"zipIn");
tap("capture");assert.equal(calls.at(-1)[0],"zipSnapshot");
tap("copy-0");tap("zipout");assert.equal(calls.at(-1)[0],"zipOut");
tap("askrestore");tap("restore");assert.equal(calls.at(-1)[0],"zipRestore");
tap("close");
tap("game-CUSA15000");tap("drivers-CUSA15000");
assert.deepEqual(calls.at(-1),["drivers",'{"id":"CUSA15000"}']);
tap("settings");
assert.equal(q('[data-action="plan-optimized"]').getAttribute("aria-pressed"),"true");
tap("plan-performance");
assert.equal(calls.at(-1)[0],"power");
assert.deepEqual(JSON.parse(calls.at(-1)[1]),{mode:"performance",family:"auto",cpu:true,gpu:true,ram:true});
for(const part of ["cpu","gpu","ram"])tap("switch-"+part);
tap("tab-graphics");tap("driverhelp");assert.match(q(".sheet").textContent,/Add driver ZIP/);assert.match(q(".sheet").textContent,/Native Bionic/);tap("close");
for(const family of ["adreno","mali","off","auto"]){
 tap("family-"+family);
 assert.deepEqual(JSON.parse(calls.at(-1)[1]),{mode:"performance",family,cpu:false,gpu:false,ram:false});
}
tap("tab-power");tap("plan-balanced");tap("plan-optimized");
receive("power",JSON.stringify({mode:"performance",family:"mali",hot:true,cpu:true,ram:true,gpu:true,model:"<example>"}));
tap("tab-power");assert.match(q(".warm").textContent,/hot/);assert.ok(!q(".right example"));tap("tab-graphics");
assert.equal(q('[data-action="family-mali"]').getAttribute("aria-pressed"),"true");
tap("drivers");assert.deepEqual(calls.at(-1),["drivers",'{"id":""}']);
tap("tab-presets");tap("mode-cool");assert.equal(calls.at(-1)[0],"apply");
assert.equal(JSON.parse(calls.at(-1)[1]).values["gpu.internal_screen_height"],540);
tap("mode-safe");assert.equal(JSON.parse(calls.at(-1)[1]).values["gpu.direct_memory_access_enabled"],false);
tap("defaults");tap("reset");assert.deepEqual(JSON.parse(calls.at(-1)[1]).values,{});
tap("tab-explain");
for(const act of ["black","heat","flicker","normal","stuck"]){tap("help-"+act);assert.ok(q(".sheet"));if(act==="black")assert.match(q(".sheet").textContent,/Gen8 V41/);tap("close");}
tap("tab-look");tap("motion");tap("time");tap("controls");tap("close");
tap("tab-engine");tap("advanced");assert.equal(calls.at(-1)[0],"advanced");
tap("home");
receive("synced",'[{"id":"TEST00001","title":"<img src=x> Test"}]');
assert.equal(q("h1").textContent,'<img src=x> Test');assert.ok(!q("h1 img"));
receive("key","ArrowRight");assert.equal(q("h1").textContent,"Manage games");
receive("synced","[]");assert.equal(q("h1").textContent,"Add a game");
console.log("PASS: library sync, launch, save actions, profiles, help, controller navigation.");
