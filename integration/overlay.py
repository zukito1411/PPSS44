"""Apply PPSS44 to an unmodified checkout at the pinned revision. No network or signing."""
from pathlib import Path
import sys, shutil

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
    val source = (context as? android.app.Activity)?.intent
    val launchGame = source?.getStringExtra("ppss44_game")
    val openSettings = source?.getBooleanExtra("ppss44_settings", false) == true
    val deckLaunch = startDestination == BachataRoutes.Library && launchGame != null
    androidx.compose.runtime.LaunchedEffect(navController) {
        if (navController.currentDestination?.route == BachataRoutes.Library) {
            if (deckLaunch && launchGame != null && launchGame.matches(Regex("[A-Z]{4}[0-9]{5}"))) {
                navController.navigate("session/$launchGame")
            } else if (openSettings) {
                navController.navigate(BachataRoutes.Settings)
            }
        }
    }''')
edit(app/'BachataNavHost.kt','onExit = { navController.popBackStack() },','''onExit = {
                    if (deckLaunch && context is android.app.Activity) context.finish()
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
dest=src/'java/space/co/ppss44'
for p in [dest,src/'assets',src/'res/drawable-nodpi']:
    p.mkdir(exist_ok=True,parents=True)
for p in (root/'app/src/space/co/ppss44').glob('*.java'):shutil.copyfile(p,dest/p.name)
for p in (root/'app/assets').iterdir():
    if p.is_file():shutil.copyfile(p,src/'assets'/p.name)
shutil.copyfile(root/'PPSS44-Balanced.json',src/'assets/ppss44-default.json')
shutil.copyfile(root/'app/assets/logo.png',src/'res/drawable-nodpi/ppss44_mark.png')
shutil.copyfile(root/'integration/DeckActivity.kt',app/'DeckActivity.kt')
for p,s in changes.items():p.write_text(s)
print('Applied the PPSS44 integrated home, profile and launch changes.')
