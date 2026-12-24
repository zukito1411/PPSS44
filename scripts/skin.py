"""Apply the PPSS44 presentation to the pinned GitHub edition of Bachata S4."""
import re
import sys
from pathlib import Path


def replace(text, old, new, count=1):
    if text.count(old) != count:
        raise ValueError(f"Unexpected v0.2.8 layout for {old!r}")
    return text.replace(old, new)


def identity(root, number):
    if not 1 <= number < 2**31 - 20000:
        raise ValueError("Invalid build number")
    meta = root / "apktool.yml"
    spec = replace(meta.read_text(), "versionCode: 26121411", f"versionCode: {20000 + number}")
    meta.write_text(replace(spec, "versionName: 0.2.8", f"versionName: 0.2.{number}"))
    manifest = root / "AndroidManifest.xml"
    # Only the app ID, permission namespace and provider authorities are app-specific.
    # Java class names, actions and JNI symbols stay in their original namespaces.
    manifest.write_text(replace(manifest.read_text(), "com.bachatas4.android.github",
                                "space.co.ppss44.integrated", 6))
    manifest.write_text(replace(manifest.read_text(), "    <application ", """    <queries>
        <package android:name="com.bachatas4.android.github"/>
    </queries>
    <application """))
    strings = root / "res/values/strings.xml"
    strings.write_text(replace(strings.read_text(), '>BachataS4</string>', '>PPSS44</string>'))
    style = root / "res/values/styles.xml"
    style.write_text(replace(style.read_text(), 'Theme.Material.Light.NoActionBar" />',
        '''Theme.Material.Light.NoActionBar">
        <item name="android:windowBackground">#031a64</item>
        <item name="android:statusBarColor">#031a64</item>
        <item name="android:navigationBarColor">#031a64</item>
    </style>'''))


def text_labels(smali):
    # UI strings only. Keep the project's credits, upstream links, format names,
    # service messages about official builds, driver names and release checks.
    for name in ("qe", "cp2", "bi4", "as2", "ms1", "r84", "hd1", "kc", "a10",
                 "com/bachatas4/android/service/ImportService"):
        path = smali / (name + ".smali")
        original = path.read_text()
        updated = re.sub(r'(?m)^(    const-string [vp]\d+, ".*")$',
                         lambda m: re.sub(r'Bachata S4|BACHATA S4', "PPSS44", m[0]), original)
        if original == updated:
            raise ValueError(f"Missing title in {path}")
        path.write_text(updated)

    for name in ("qe", "fy2"):
        path = smali / (name + ".smali")
        text = path.read_text()
        for line in Path("presentation", name + ".txt").read_text().splitlines():
            old, new = line.split("|")
            if not new or '"' in new or "\\" in new:
                raise ValueError(line)
            text = replace(text, '"' + old + '"', '"' + new + '"')
        path.write_text(text)


def dashboard(smali):
    # Keep the theme slot numbers and all user-selected alternate accents intact.
    colors = {
        "04060b": "031a64", "0b0e15": "052775", "141826": "083582",
        "eceef4": "f5faff", "b9bfce": "c3e1ff", "e8a33d": "73e8ff",
        "f2c483": "b7f6ff", "0a0a0c": "041d57", "1c1c20": "082d72",
        "26262b": "0d4189", "f5f4f1": "f5faff", "8b8d94": "c3e1ff",
        "1a1206": "02183b", "101824": "082b72",
    }
    seen = set()

    def tint(match):
        old = match[2]
        seen.add(old)
        return match[1] + colors[old] + 'L'

    for name in ("kh", "my3", "ny3", "ff0", "q31", "rh", "zk1", "r4", "r84"):
        path = smali / (name + ".smali")
        current = path.read_text()
        updated = re.sub(r"(?m)^(    const-wide v\d+, 0xff)(" + "|".join(colors) + r")L$", tint, current)
        if updated == current:
            raise ValueError(f"Missing palette in {path}")
        if name in ("my3", "ny3"):
            updated = replace(updated, '"Golden"', '"PPSS44"')
        if name == "ff0":
            # Match the selected/unselected tile ratio from app/assets/home.css.
            updated = replace(updated, "const v4, 0x3f88f5c3    # 1.07f", "const v4, 0x3f8ccccd    # 1.10f")
            updated = replace(updated, "const v4, 0x3f7851ec    # 0.97f", "const v4, 0x3f59999a    # 0.85f")
        path.write_text(updated)
    if seen != colors.keys():
        raise ValueError("Theme palette changed")

    # b5 is the dashboard particle painter. At this point v1 is its DrawScope
    # and v9 is the animation time. v2-v4 are scratch before the particle loop.
    path = smali / "b5.smali"
    marker = "    iget-object v2, v0, Lb5;->e:Ljava/util/List;"
    draw = """    invoke-interface {v1}, Llq0;->L()Lme;
    move-result-object v2
    invoke-virtual {v2}, Lme;->u()Lsn;
    move-result-object v2
    invoke-static {v2}, Lt5;->a(Lsn;)Landroid/graphics/Canvas;
    move-result-object v2
    invoke-interface {v1}, Llq0;->d()J
    move-result-wide v3
    invoke-static {v2, v3, v4, v9}, Lspace/co/ppss44/Wave;->draw(Landroid/graphics/Canvas;JF)V

"""
    path.write_text(replace(path.read_text(), marker, draw + marker))


def home(smali):
    # th is the content lambda registered for the single "home" destination.
    # Its locals already hold the real nav controller, view models and import picker.
    route = smali / "th.smali"
    route.write_text(replace(route.read_text(),
        "invoke-static/range {v0 .. v10}, Lf60;->c(Le82;Lzv1;Lut3;Ls51;Lt54;ZZLze4;Lkr0;Lv91;I)V",
        "invoke-static {v0, v1, v2, v3, v9}, LPpsDeck;->show(Le82;Lzv1;Lut3;Ls51;Lv91;)V"))
    # Only consume keys if the new home view is actually focused.
    main = smali / "com/bachatas4/android/MainActivity.smali"
    original = "    invoke-static {p1}, Lc91;->e(Landroid/view/KeyEvent;)Z"
    main.write_text(replace(main.read_text(), original, """    invoke-static {p0, p1}, LPpsDeck;->key(Landroid/app/Activity;Landroid/view/KeyEvent;)Z
    move-result v0
    if-nez v0, :cond_1

""" + original))


if __name__ == "__main__":
    root = Path(sys.argv[1])
    identity(root, int(sys.argv[2]))
    text_labels(root / "smali")
    dashboard(root / "smali")
    home(root / "smali")
