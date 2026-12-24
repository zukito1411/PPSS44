"""Check every upstream navigation destination and primary DEX change before assembly."""
from pathlib import Path
import sys

before, after = map(Path, sys.argv[1:])
expected = {
    "qe", "cp2", "bi4", "as2", "ms1", "r84", "hd1", "kc", "a10", "fy2",
    "com/bachatas4/android/service/ImportService", "kh", "my3", "ny3", "ff0", "q31",
    "rh", "zk1", "r4", "b5", "th", "com/bachatas4/android/MainActivity"
}
def inventory(root):
    return {p.relative_to(root).with_suffix('').as_posix():p for p in root.rglob("*.smali")}
old, new = inventory(before), inventory(after)
if len(old) != 5256 or old.keys() != new.keys():
    raise ValueError("Class inventory changed")
diff = {p for p in old if old[p].read_bytes() != new[p].read_bytes()}
if diff != expected:
    raise ValueError(f"Unexpected presentation changes {diff ^ expected}")

# The two navigation graphs, launch view model, controllers and game services stay upstream.
def require(name, *tokens):
    data = new[name].read_text()
    for t in tokens:
        if t not in data:
            raise ValueError(name + " missing " + t)

routes = ("home","library","details/{id}","compatibility","compatibility/{id}","gamesettings/{id}",
    "profile","notifications","downloads","friends","trophies/{gameId}","trophies",
    "trophies/{gameId}?npCommId={npCommId}&serviceLabel={serviceLabel}",
    "settings?pane={pane}","drivers","patches","patches/{id}","saves/{id}")
require("sh", *['"'+r+'"' for r in routes])
require("gc", *['"'+r+'"' for r in ("setup","setup/drivers","library","settings","drivers",
        "settings/game/{id}","settings/game/{id}/patches","settings/game/{id}/saves",
        "game/{id}","session/{id}?capture={capture}")])
require("th", "LPpsDeck;->show(", "Lf60;->c(", "launchPicker")
require("ut3", ".method public final g(Lid0;)V")
require("e82", ".method public static c(Le82;Ljava/lang/String;)V", " d:Landroid/app/Activity;")
require("b71", " b(Landroid/content/Context;Lid0;Ljava/util/List;)Ljava/io/File;")
require("fy2", " b(Ld61;Lb32;Ld61;Lv91;II)V")
require("lq2", " q(Ljp3;Lv91;)Lo52;")
require("a33", '"GLIBC"', '"NATIVE"')
require("c81", '"PS4"', '"PS5"')
require("b91", '"managed"', '"direct"')
require("tu0", '"libbachata_native_runtime.so"', '"libbachata_ps5_runtime.so"', '"host/shadps4-arm64-fex"')
print("Checked both native route tables and launch bindings.",len(diff),"presentation classes edited.")
