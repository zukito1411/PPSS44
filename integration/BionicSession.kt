// SPDX-License-Identifier: GPL-2.0-only
package com.bachatas4.android

import android.app.Activity
import android.content.Context
import android.content.Intent
import android.os.Build
import android.system.Os
import android.system.OsConstants
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.layout.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import com.bachatas4.android.data.RuntimeProfileStore
import com.bachatas4.android.feature.session.SessionScreen
import com.bachatas4.android.runtime.driver.DriverAbi
import com.bachatas4.android.runtime.driver.DriverRegistry
import com.bachatas4.android.runtime.settings.ProfileScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import kotlinx.serialization.json.*
import space.co.ppss44.BootPlan
import space.co.ppss44.HomeActivity
import java.nio.file.Files

private class GameSetupError(val reason: String) : Exception(reason)

private suspend fun androidLaunch(context: Context, profiles: RuntimeProfileStore, id: String,
                                  linked: Boolean): Intent? = withContext(Dispatchers.IO) {
    require(id.matches(Regex("[A-Z]{4}[0-9]{5}")) && !id.startsWith("PPSA"))
    val game = profiles.load(ProfileScope.Game(id))
    val global = profiles.load(ProfileScope.Global)
    val selected = game.driverId ?: global.driverId ?: "system"
    val prefs = context.getSharedPreferences("ppss44-host", Context.MODE_PRIVATE)
    val mode = prefs.getString(id, null) ?: prefs.getString("global", "auto") ?: "auto"
    val installed = context.filesDir.toPath().resolve("vulkan-drivers/installed")
    val driver = if (DriverRegistry.ID_PATTERN.matches(selected)) DriverRegistry(installed).resolve(selected) else null
    val linux = driver?.metadata?.abi?.let { it == DriverAbi.LINUX_GLIBC }
    val pages = Os.sysconf(OsConstants._SC_PAGESIZE)
    when (BootPlan.host(mode, selected, linux, Build.VERSION.SDK_INT, pages)) {
        "glibc" -> return@withContext null
        "wrong-driver" -> throw GameSetupError("Native Bionic needs the phone driver or Android Turnip. Select Auto for a Linux driver.")
        "missing" -> throw GameSetupError("Your saved driver is missing. Select another driver or add the ZIP again.")
        "unsupported" -> throw GameSetupError("Native Bionic needs Android 13 and 4 KB memory pages. Choose GLIBC on this phone.")
        "native" -> Unit
        else -> error("Unknown engine")
    }
    val root = if (linked) LinkedGames.open(context, id).root else {
        require(DirectGameLaunchRequest.resolve(context.filesDir, id) is DirectGameLaunchRequest.Resolution.Ready)
        context.filesDir.resolve("games/$id")
    }.canonicalFile
    val data = context.filesDir.resolve("runtime-home/.local/share/shadPS4")
    check(data.mkdirs() || data.isDirectory)
    check(data.canonicalFile.toPath().startsWith(context.filesDir.canonicalFile.toPath()))
    if (driver != null) {
        check(driver.metadata.abi == DriverAbi.ANDROID_BIONIC && driver.icdManifest == null)
        check(driver.root == installed.resolve(selected) && driver.library.parent == driver.root)
        check(!Files.isSymbolicLink(driver.root) && !Files.isSymbolicLink(driver.library))
        check(driver.library.toRealPath().parent == installed.toRealPath().resolve(selected))
    }
    fun number(key: String, fallback: Int) =
        (game.values[key] ?: global.values[key])?.jsonPrimitive?.intOrNull ?: fallback
    val arguments = BootPlan.androidArguments(root.path, data.canonicalPath,
        number("gpu.internal_screen_width", 1280), number("gpu.internal_screen_height", 720),
        driver?.root?.toString().orEmpty(), driver?.library?.fileName?.toString().orEmpty())
    val modules = root.resolve("sce_module")
    if (modules.canonicalFile != modules || listOf("libc.prx", "libSceFios2.prx").none { name ->
            val file = modules.resolve(name)
            file.isFile && file.canonicalFile == file
        }) arguments[6] = "eboot-only"
    Intent(context, NativePlayerActivity::class.java).putExtra("args", arguments)
        .putExtra("layout", game.touchLayoutId ?: global.touchLayoutId)
        .putExtra("driver", driver?.metadata?.displayName ?: "Phone driver")
}

/** Dispatch before the Linux service allocates a socket, starts X11 or installs a runtime. */
@Composable
internal fun PlayerSession(gameId: String, linkedGame: Boolean, profiles: RuntimeProfileStore,
                           showDriverActions: Boolean, onOpenDrivers: () -> Unit, onExit: () -> Unit) {
    val context = LocalContext.current
    var page by rememberSaveable(gameId) { mutableStateOf("choose") }
    var issue by rememberSaveable(gameId) { mutableStateOf("") }
    val player = rememberLauncherForActivityResult(ActivityResultContracts.StartActivityForResult()) { result ->
        HomeActivity.sessionLock.set(false)
        if (result.resultCode == Activity.RESULT_OK) {
            page = "done"
            onExit()
        } else {
            issue = "Native Bionic stopped. Try the phone driver with Native Bionic, or choose GLIBC and the built-in Gen8 v5."
            page = "failed"
        }
    }
    LaunchedEffect(gameId, page) {
        if (page != "choose") return@LaunchedEffect
        try {
            val intent = androidLaunch(context, profiles, gameId, linkedGame)
            if (intent == null) page = "glibc"
            else if (HomeActivity.sessionLock.compareAndSet(false, true)) {
                page = "playing"
                try { player.launch(intent) } catch (error: Exception) {
                    HomeActivity.sessionLock.set(false)
                    throw error
                }
            } else throw GameSetupError("Please close the current game first.")
        } catch (cancelled: kotlinx.coroutines.CancellationException) {
            throw cancelled
        } catch (error: Exception) {
            issue = (error as? GameSetupError)?.reason ?: "Couldn’t open this game. Check the game folder and driver."
            page = "failed"
        }
    }
    when (page) {
        "glibc" -> SessionScreen(gameId = gameId, linkedGame = linkedGame, showDriverActions = showDriverActions,
            onOpenDrivers = onOpenDrivers, onExit = onExit)
        "failed" -> Column(Modifier.fillMaxSize().padding(24.dp), verticalArrangement = Arrangement.Center,
                            horizontalAlignment = Alignment.CenterHorizontally) {
            Text(issue)
            Spacer(Modifier.height(16.dp))
            Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                if (showDriverActions) Button(onClick = onOpenDrivers) { Text("Graphics drivers") }
                Button(onClick = { page = "choose" }) { Text("Try again") }
                TextButton(onClick = onExit) { Text("Back to library") }
            }
        }
        else -> Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) { Text("Opening game…") }
    }
}
