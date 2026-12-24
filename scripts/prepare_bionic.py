"""Stage the unmodified Android PS4 core, document helper, legal texts and pinned SDL Java glue."""
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile
import re
import subprocess
import tarfile
import sys

TAG = "v0.1.8-spike-fexlab"
LUMEN = "https://github.com/gs-soft-it/lumen-emu"
RELEASE = f"{LUMEN}/releases/download/{TAG}/lumenemu-0.1.8-spike-fexlab-v12-github.apk"
SDL = "d5af35e3fbb5bb6555ed00e69740d52af2a4e877"
SDL_URL = f"https://codeload.github.com/shadexternals/sdl3/tar.gz/{SDL}"
LIBS = {
    "liblumen_android_gen4.so": "a0b566789d0d39a4b191374200ec91fec05cd23f1f324b49c8e46b18e67fb243",
    "liblumen_android_documents.so": "b36d4b8bc96b4af48e3d29b1e847947fba834f628301da5af0ede9f48877d950",
}
def check(condition, message):
    if not condition:
        raise ValueError(message)

def download(path, url, digest):
    if not path.exists():
        subprocess.run(["curl", "--fail", "--location", "--retry", "4", "--silent", "--show-error",
                        "--proto", "=https", url, "-o", str(path)], check=True)
    check(sha256(path.read_bytes()).hexdigest() == digest, f"Unexpected package {path}")
    return path

def check_engine(name, blob):
    check(sha256(blob).hexdigest() == LIBS[name], name)
    check(blob[:6] == b"\x7fELF\x02\x01" and blob[18:20] == b"\xb7\0", "Expected ARM64")
    if name == "liblumen_android_gen4.so":
        for symbol in ("LumenAndroidGen4MainV1", "liblumen_android_documents.so", "libandroid.so",
                       "Java_org_libsdlgen4_app_SDLActivity_nativeRunMain",
                       "Java_it_gssoft_lumenemu_spike_RuntimeActivity_nativeVirtualButton",
                       "Java_it_gssoft_lumenemu_spike_RuntimeActivity_nativeAttachRuntimeUi",
                       "Java_it_gssoft_lumenemu_spike_RuntimeActivity_nativeGetPresentedFrameCount",
                       "libmain_hook.so", "libhook_impl.so"):
            check(symbol.encode() in blob, symbol)
        check(b"libc.so.6\x00" not in blob, "glibc library on Android path")

def write(path, blob):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(blob)

def stage(android, cache):
    main = android / "app/src/main"
    legal = main / "assets/licenses/gen4-runtime"
    cache.mkdir(parents=True, exist_ok=True)
    apk = download(cache/"app.apk", RELEASE, "0965bd56f85a2f657ab4bd2042fa15d5a437b19636d465dd8875de1dcdde824a")
    with ZipFile(apk) as archive:
        for name in LIBS:
            blob = archive.read("lib/arm64-v8a/" + name)
            check_engine(name, blob)
            write(main/"jniLibs/arm64-v8a"/name, blob)
        # No upstream UI, DEX, game/demo, PS5, driver or signing material enters PPSS44.
        for name in archive.namelist():
            if name.startswith("assets/Legal/") and not name.endswith("/") and "/ps5/" not in name:
                relative = Path(name).relative_to("assets/Legal")
                check(".." not in relative.parts and not relative.is_absolute(), "Notice path")
                write(legal/relative, archive.read(name))
    sdl = download(cache/"sdl.tar.gz", SDL_URL, "74cc0a5cc16cb2f5225a7f5a51367c2002754f3cd70f8a850484fb1c6055c0d3")
    with tarfile.open(sdl) as tar:
        base = tar.getmembers()[0].name.rstrip("/") + "/"
        prefix = base + "android-project/app/src/main/java/org/libsdl/app/"
        write(legal/"SDL-LICENSE.txt", tar.extractfile(base+"LICENSE.txt").read())
        names = []
        for member in tar.getmembers():
            if member.name.startswith(prefix) and member.name.endswith(".java") and member.isfile():
                name = Path(member.name).name
                source = tar.extractfile(member).read().decode().replace("org.libsdl.app", "org.libsdlgen4.app")
                if name == "SDLActivity.java":
                    source = source.replace("class SDLActivity extends Activity implements",
                                            "class SDLActivity extends androidx.activity.ComponentActivity implements")
                    check("extends androidx.activity.ComponentActivity" in source, "SDL Activity")
                write(main/"java/org/libsdlgen4/app"/name,
                      ("// PPSS44 adapts the SDL Java namespace and Activity base for Gen4 and Compose.\n" + source).encode())
                names.append(name)
        check(len(names) == 11 and "SDLActivity.java" in names, "Incomplete SDL source set")
    host = main/"java/it/gssoft/lumenemu/spike/RuntimeActivity.java"
    native = (main/"jniLibs/arm64-v8a/liblumen_android_gen4.so").read_bytes()
    exports = 0
    for file in [host, *sorted((main/"java/org/libsdlgen4/app").glob("*.java"))]:
        package = "it_gssoft_lumenemu_spike" if file == host else "org_libsdlgen4_app"
        for method in re.findall(r"\bnative\s+[\w\[\].]+\s+(\w+)\s*\(", file.read_text()):
            symbol = f"Java_{package}_{file.stem}_{method}"
            check(symbol.encode() + b"\0" in native, f"Missing native export {symbol}")
            exports += 1
    check(exports >= 76, "Unexpected SDL / runtime method count")
    print("Matched", exports, "Android JNI method names to the Gen4 library.")
    write(legal/"SOURCE.txt", (f"Lumen Gen4 PS4 runtime and documents library, GS-Soft and contributors.\n"
          f"Unmodified Android ARM64 binaries from {RELEASE}\nCore source {LUMEN}/tree/{TAG}\n"
          f"SDL Java source https://github.com/shadexternals/sdl3/tree/{SDL}\n"
          "PPSS44 build https://github.com/zukito1411/PPSS44/blob/main/scripts/prepare_bionic.py\n").encode())
    print("Verified ARM64 Android Gen4 entry point, Vulkan hooks, controller JNI, legal notices and SDL sources.")

if __name__ == "__main__":
    stage(Path(sys.argv[1]), Path(sys.argv[2]))
