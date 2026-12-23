const {makeProfile}=require("../app/assets/profile.js"),assert=require("node:assert/strict");
assert.throws(()=>makeProfile('keep'));
for(const specs of Object.values(require("./settings.json"))){
 for(const mode of ["balanced","cool","safe"]){
  const obj=makeProfile(mode);
  if(mode==="balanced")assert.deepEqual(obj,require("../PPSS44-Balanced.json"));
  for(const [key,value] of Object.entries(obj.values)){
    const def=specs[key];assert.ok(def,key);
    if(def.kind==="ENUM")assert.ok(def.choices.includes(value));
    if(def.kind==="BOOLEAN")assert.equal(typeof value,"boolean");
    if(def.kind==="INTEGER")assert.ok(Number.isInteger(value));
  }
 }
}
console.log("PASS: all presets match the two source catalogs.");
