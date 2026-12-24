"""Apply PPSS44 to an unmodified checkout at the pinned revision. No network or signing."""
from pathlib import Path
import sys, shutil, json

root = Path(__file__).resolve().parent.parent
android = Path(sys.argv[1]).resolve() / 'android/BachataS4/app'
src = android/'src/main'
app = src/'kotlin/com/bachatas4/android'
changes = {}
def edit(path, before, after):
    s = changes[path] if path in changes else path.read_text()
    if s.count(before) != 1:
        raise ValueError(f'Unexpected base file {path} for {before[:40]}')
    changes[path] = s.replace(before,after)

manifest=src/'AndroidManifest.xml'
edit(manifest, 'android:label="@string/app_name"', 'android:label="PPSS44"')
for a in ['icon','roundIcon']:
    edit(manifest, f'android:{a}="@mipmap/ic_launcher"', f'android:{a}="@drawable/ppss44_mark"')
edit(manifest,'''android:name=".MainActivity"
            android:exported="true"
            android:screenOrientation="sensorPortrait">''','''android:name=".MainActivity"
            android:exported="false"
            android:screenOrientation="landscape" />
        <activity
            android:name=".DeckActivity"
            android:exported="true"
            android:theme="@android:style/Theme.Black.NoTitleBar.Fullscreen"
            android:windowSoftInputMode="adjustResize"
            android:enableOnBackInvokedCallback="false"
            android:screenOrientation="landscape">''')
edit(android/'build.gradle.kts','applicationId = "com.bachatas4.android"','applicationId = "space.co.ppss44.integrated"')
edit(app/'BachataNavHost.kt','    val scope = rememberCoroutineScope()', '''    val scope = rememberCoroutineScope()
    val hostActivity = generateSequence(context) { (it as? android.content.ContextWrapper)?.baseContext }
        .filterIsInstance<android.app.Activity>().firstOrNull()
    val source = hostActivity?.intent
    val launchGame = source?.getStringExtra("ppss44_game")
    val openSettings = source?.getBooleanExtra("ppss44_settings", false) == true
    val settingsGame = source?.getStringExtra("ppss44_settings_for")?.takeIf { it.matches(Regex("[A-Z]{4}[0-9]{5}")) }
    val settingsRoute = if (settingsGame == null) BachataRoutes.Settings else BachataRoutes.gameSettings(settingsGame)
    val deckLaunch = launchGame?.matches(Regex("[A-Z]{4}[0-9]{5}")) == true
    val linkedLaunch = deckLaunch && source?.getBooleanExtra("ppss44_linked", false) == true
    androidx.compose.runtime.LaunchedEffect(navController) {
        if (navController.currentDestination?.route == BachataRoutes.Library) {
            if (deckLaunch) {
                navController.navigate("session/$launchGame")
            } else if (openSettings) {
                navController.navigate(settingsRoute)
            }
        }
    }''')
edit(app/'BachataNavHost.kt','onExit = { navController.popBackStack() },','''onExit = {
                    if (deckLaunch && hostActivity != null) hostActivity.finish()
                    else navController.popBackStack()
                },''')
edit(app/'service/EmulationService.kt',
     'sessionJob = scope.launch { runSession(gameId, gamePath, RuntimeVulkanDriver.valueOf(driverName)) }',
     """val gate = space.co.ppss44.HomeActivity.sessionLock
                    if (!gate.compareAndSet(false, true)) {
                        stopSelf()
                        return START_NOT_STICKY
                    }
                    sessionJob = scope.launch { runSession(gameId, gamePath, RuntimeVulkanDriver.valueOf(driverName)) }
                        .also { active -> active.invokeOnCompletion { gate.set(false) } }""")
# Keep the installer readable on narrow landscape screens.
def component(name):
    (target,)=android.parent.glob('**/src/main/kotlin/**/'+name+'.kt')
    return target
import direct, landscape, boot
landscape.apply(component, edit)

# Keep the pinned shadPS4 settings unchanged. Legacy Box64 profiles remain readable.
import profiles, drivers
direct.apply(android, component, edit)
drivers.apply(android, component, edit)
drivers.host_picker(component('DriverManagerScreen'), changes, edit)
guide = {}
for line in (root/'integration/help.txt').read_text().splitlines():
    key, title, help_text = line.split('|')
    if key in guide or not title.strip() or len(help_text.strip()) < 20:
        raise ValueError(f'Invalid explanation for {key}')
    guide[key] = (title, help_text)
count = len(guide)
for engine in ('box64',):
    catalog = android.parent/'core/runtime/src/main/resources/runtime-settings'/(engine+'.json')
    records = json.loads(catalog.read_text())
    for spec in records:
        spec['title'], spec['help'] = guide.pop(spec['id'])
    changes[catalog] = json.dumps(records, ensure_ascii=False, indent=2) + '\n'
if guide:
    raise ValueError(f'Unused help entries {guide.keys()}')
print(f'Checked plain-language help for all {count} settings.')
profiles.apply(component, edit)
boot.apply(component, edit)
import graphics
graphics.apply(android, component, edit)
# Keep the newer app's Room schema untouched when installing this source build.
edit(component("DataModule"), "RuntimeProfileStore(context.filesDir)", 'RuntimeProfileStore(context.filesDir.resolve("ppss44-fex"))')
edit(component("DataModule"), '"bachata.db"', '"ppss44-fex.db"')
edit(component("DataModule"), '        .fallbackToDestructiveMigration()\n', '')

session = changes[component("EmulationService")]
if any(symbol in session for symbol in ("GameScan", "walkFileTree", "Checking $label", "Neither engine")):
    raise ValueError("Play must never rescan linked archives or discard both exit codes")
print("Verified launch service has no archive walk.")
setup=component('SetupScreen')
edit(setup, 'import androidx.compose.foundation.layout.Column', '''import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll''')
edit(setup, 'Modifier.fillMaxSize().padding(contentPadding).padding(24.dp)',
     'Modifier.fillMaxSize().padding(contentPadding).verticalScroll(rememberScrollState()).padding(12.dp)')
edit(setup,'Modifier.size(96.dp)','Modifier.size(54.dp)')
edit(setup,'"BACHATA S4"','"PPSS44"')
edit(setup,'"Bachata S4 logo"','"PPSS44 logo"')
edit(setup,'"A focused, controller-first game library."','"When setup finishes, tap the arrow to add your games."')
edit(component('LibraryScreen'),'"Bachata S4 logo"','"PPSS44 logo"')
theme=component('Theme')
for old,new in [('0A0A0C','031D55'), ('1C1C20','083270'), ('26262B','13478A'),
                ('F5F4F1','F5FAFF'), ('8B8D94','BAD7FF'), ('E8A33D','61DCFF'), ('1A1206','02183B')]:
    edit(theme,'0xFF'+old,'0xFF'+new)

dest=src/'java/space/co/ppss44'
for p in [dest,src/'assets',src/'res/drawable-nodpi']:
    p.mkdir(exist_ok=True,parents=True)
for p in (root/'app/src/space/co/ppss44').glob('*.java'):shutil.copyfile(p,dest/p.name)
for p in (root/'app/assets').iterdir():
    if p.is_file():shutil.copyfile(p,src/'assets'/p.name)
shutil.copyfile(root/'PPSS44-Balanced.json',src/'assets/ppss44-default.json')
shutil.copyfile(root/'app/assets/logo.png',src/'res/drawable-nodpi/ppss44_mark.png')
shutil.copyfile(root/'integration/DeckActivity.kt',app/'DeckActivity.kt')
shutil.copyfile(root/'integration/GameBoot.kt',app/'GameBoot.kt')
for player in ('BionicSession.kt', 'NativePlayerActivity.kt'):
    shutil.copyfile(root/'integration'/player, app/player)
java_player = src/'java/it/gssoft/lumenemu/spike/RuntimeActivity.java'
java_player.parent.mkdir(parents=True, exist_ok=True)
shutil.copyfile(root/'integration/RuntimeActivity.java', java_player)
edit(manifest, '        <activity\n            android:name=".MainActivity"', '''        <activity
            android:name=".NativePlayerActivity"
            android:process=":native_ps4"
            android:exported="false"
            android:screenOrientation="sensorLandscape"
            android:configChanges="orientation|screenSize|screenLayout|smallestScreenSize|keyboard|keyboardHidden|navigation|uiMode|density|fontScale|layoutDirection|locale|colorMode|touchscreen"
            android:theme="@android:style/Theme.Black.NoTitleBar.Fullscreen"
            android:enableOnBackInvokedCallback="false"
            android:windowSoftInputMode="adjustResize" />
        <activity
            android:name=".MainActivity"''')
edit(app/'BachataNavHost.kt', '            SessionScreen(\n                gameId =', '''            PlayerSession(
                profiles = graph.profileStore(),
                gameId =''')
shutil.copyfile(root/'integration/standalone.js',src/'assets/home.js')
with (src/'assets/home.css').open("a") as css:
    css.write("\n" + (root/"integration/power.css").read_text())
index=src/'assets/index.html'
index.write_text(index.read_text().replace('<script src="guide.js"></script><script src="home.js">','<script src="profile.js"></script><script src="home.js">'))
shutil.copyfile(root/'integration/LinkedGames.kt',app/'LinkedGames.kt')
for p,s in changes.items():p.write_text(s)
print('Applied the PPSS44 integrated home, profile and launch changes.')
