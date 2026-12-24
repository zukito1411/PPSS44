"""Pair the Android engine with its matching C++ runtime and AdrenoTools bridge."""
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import json,sys

prefix = "lib/arm64-v8a/"
libraries = {
    "libbachata_native_runtime.so", "libc++_shared.so", "libbachata_custom_vulkan.so",
    "libfile_redirect_hook.so", "libgsl_alloc_hook.so", "libhook_impl.so", "libmain_hook.so"
}
engine_sha = "9157283f252e98091a8223ac5e25b92a303db080b437c736842378f236d9ba7b"
apk_sha = "484c11d66e236a62b2e88e9c6013bd4eaa50dcf1793ad62594aad9bfadab3b9f"
def check_native(z):
    blob = z.read(prefix+"libbachata_native_runtime.so")
    if sha256(blob).hexdigest() != engine_sha:
        raise ValueError("Native runtime mismatch")
    for name in libraries:
        data = z.read(prefix+name)
        if data[:5]!=b"\x7fELF\x02" or data[18:20]!=b"\xb7\x00":
            raise ValueError("Invalid ARM64 component "+name)
    for key in [b'Java_com_bachatas4_android_runtime_process_NativeRuntimeBridge_run',
                b'Java_com_bachatas4_android_runtime_process_NativeRuntimeBridge_stop',
                b'--bachata-socket', b'--override-root', b'BACHATA_VULKAN_DRIVER_NAME']:
        if key not in blob:
            raise ValueError("Missing native method or launch option "+str(key))

if __name__=="__main__":
    src, android, out = map(Path,sys.argv[1:])
    if sha256(src.read_bytes()).hexdigest()!=apk_sha:
        raise ValueError("Unexpected Bachata package")
    with ZipFile(src) as z, ZipFile(android) as app, ZipFile(out,"w",compression=ZIP_DEFLATED) as result:
        check_native(z)
        info=json.loads(z.read("assets/runtime/native-runtime.json"))
        if info["abi"]!="android-bionic-arm64":
            raise ValueError("Wrong native runtime ABI")
        for f in info["files"]:
            if f["name"] not in libraries or sha256(z.read(prefix+f["name"])).hexdigest()!=f["sha256"]:
                raise ValueError("Native manifest mismatch")
        # Use only the Android native dependencies, never the upstream DEX or app resources.
        # APK alignment and signing happen after this step.
        for item in app.infolist():
            if item.filename not in {prefix+name for name in libraries}:
                result.writestr(item,app.read(item))
        for name in sorted(libraries):
            result.writestr(prefix+name,z.read(prefix+name))
    print("Integrated the verified Android ARM64 engine, C++ runtime and Vulkan bridge.")
