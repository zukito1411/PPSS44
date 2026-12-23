"use strict";
const profiles = {
  balanced: {label:"Balanced", desc:"Start here. A 720p target with responsive controls.", w:1280,h:720, timing:"Mailbox"},
  cool: {label:"Cooler", desc:"Try a lighter 540p target when your phone heats up.", w:960,h:540, timing:"Fifo"},
  safe: {label:"Compatibility", desc:"Try this if the picture breaks up or a game freezes. It may run slower.", w:1280,h:720,timing:"Fifo"}
};
function makeProfile(mode, base) {
  const p=profiles[mode];
  if(!p||mode==="keep")throw Error("Invalid preset");
  if(base && (base.schemaVersion!==1||!base.values||typeof base.values!=="object"||Array.isArray(base.values)))throw Error("Choose a Bachata version 1 profile.");
  const result=base ? JSON.parse(JSON.stringify(base)) : {schemaVersion:1,values:{}};
  Object.assign(result.values,{
    "audio.audio_backend":"SDL",
    "gpu.full_screen":true,
    "gpu.full_screen_mode":"Fullscreen",
    "gpu.internal_screen_width":p.w,
    "gpu.internal_screen_height":p.h,
    "gpu.present_mode":p.timing,
    "gpu.dump_shaders":false,
    "vulkan.pipeline_cache_enabled":true
  });
  if(mode==="safe")Object.assign(result.values,{"gpu.direct_memory_access_enabled":false,"gpu.copy_gpu_buffers":true});
  return result;
}
if(typeof module!=="undefined")module.exports={profiles,makeProfile};
