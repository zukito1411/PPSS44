// SPDX-License-Identifier: GPL-2.0-or-later
package com.bachatas4.android

import android.content.Intent
import android.os.Build
import android.os.Bundle
import android.provider.Settings
import android.os.Environment
import android.net.Uri
import android.app.AlertDialog
import java.io.IOException
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.util.Base64
import java.io.ByteArrayOutputStream
import java.io.File
import com.bachatas4.android.runtime.driver.BundledTurnipSpec
import com.bachatas4.android.runtime.driver.BundledTurnipInstaller
import com.bachatas4.android.runtime.settings.ProfileScope
import com.bachatas4.android.runtime.settings.RuntimeProfileResolver
import com.bachatas4.android.runtime.settings.RuntimeSettingCatalog
import dagger.hilt.android.EntryPointAccessors
import kotlinx.coroutines.*
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.jsonObject
import org.json.JSONArray
import org.json.JSONObject
import space.co.ppss44.HomeActivity
import space.co.ppss44.TitleInfo

/** Standalone home screen. Settings go to the same store used by emulation sessions. */
class DeckActivity : HomeActivity() {
    private val background = CoroutineScope(SupervisorJob() + Dispatchers.IO)
    private val guard = Mutex()
    private val profiles by lazy {
        EntryPointAccessors.fromApplication(applicationContext, BachataNavEntryPoint::class.java)
            .profileStore()
    }
    private val allowed = setOf(
        "audio.audio_backend", "gpu.full_screen", "gpu.full_screen_mode",
        "gpu.internal_screen_width", "gpu.internal_screen_height", "gpu.present_mode",
        "gpu.dump_shaders", "vulkan.pipeline_cache_enabled",
        "gpu.copy_gpu_buffers", "gpu.direct_memory_access_enabled"
    )


    private fun defaultDriver(): String? {
        val chip = Build.SOC_MODEL.orEmpty().uppercase()
        if (!chip.contains("SM8735") && !chip.contains("8S GEN 4")) return null
        return runCatching {
            val pkg = BundledTurnipSpec.GEN8
            BundledTurnipInstaller(
                registryRoot = filesDir.toPath().resolve("vulkan-drivers/installed"),
                openAsset = { assets.open(pkg.assetPath) },
                packageSpec = pkg,
            ).ensureInstalled().metadata.id
        }.onFailure {
            deliver("error", "Using the phone driver. You can try another in Advanced settings.")
        }.getOrNull()
    }

    private suspend fun updatePreset(text: String, initial: Boolean) = guard.withLock {
        val prefs = getSharedPreferences("ppss44", MODE_PRIVATE)
        if (initial && prefs.getBoolean("initialized", false)) return@withLock
        val values = Json.parseToJsonElement(text).jsonObject.getValue("values").jsonObject
        require(values.keys.all { it in allowed })
        val catalog = RuntimeSettingCatalog.loadFromResources()
        val resolver = RuntimeProfileResolver(catalog.shadPs4 + catalog.box64)
        val scope = ProfileScope.Global
        val bundled = if (initial) defaultDriver() else null
        profiles.update(scope) { current ->
            val next = current.copy(
                values = if (initial) values + current.values else current.values + values,
                driverId = current.driverId ?: bundled,
            )
            resolver.resolve(next, null)
            next
        }
        prefs.edit().putBoolean("initialized", true).apply()
        if (bundled != null) prefs.edit().putBoolean("autoDriver", true).apply()
    }

    // Send only small, re-encoded game icons to the home screen.
    private fun thumbnail(game: File): String? = runCatching {
        val icon = game.resolve("sce_sys/icon0.png")
        require(icon.canonicalFile == icon.absoluteFile && icon.length() in 1L..4194304L)
        val bounds = BitmapFactory.Options().apply { inJustDecodeBounds = true }
        BitmapFactory.decodeFile(icon.path, bounds)
        require(bounds.outWidth in 1..4096 && bounds.outHeight in 1..4096)
        val sample = BitmapFactory.Options().apply {
            inSampleSize = 1
            while (maxOf(bounds.outWidth, bounds.outHeight) / inSampleSize > 384) inSampleSize *= 2
        }
        val bitmap = BitmapFactory.decodeFile(icon.path, sample) ?: return@runCatching null
        try {
            val bytes = ByteArrayOutputStream()
            require(bitmap.compress(Bitmap.CompressFormat.JPEG, 84, bytes))
            "data:image/jpeg;base64," + Base64.encodeToString(bytes.toByteArray(), Base64.NO_WRAP)
        } finally {
            bitmap.recycle()
        }
    }.getOrNull()

    private var refreshJob: Job? = null
    private var expected: String? = null
    private var pendingDocument: String? = null

    override fun onCreate(state: Bundle?) {
        expected = state?.getString("expectedFolderId")
        pendingDocument = state?.getString("pendingFolder")
        super.onCreate(state)
    }

    override fun onSaveInstanceState(state: Bundle) {
        state.putString("expectedFolderId", expected)
        state.putString("pendingFolder", pendingDocument)
        super.onSaveInstanceState(state)
    }

    private fun busy(): Boolean {
        if (!HomeActivity.sessionLock.get()) return false
        deliver("error", "Stop the running game before changing folders.")
        return true
    }

    private fun chooseGame(id: String?) {
        if (busy()) return
        expected = id
        pendingDocument = null
        startActivityForResult(Intent(Intent.ACTION_OPEN_DOCUMENT_TREE).apply {
            flags = Intent.FLAG_GRANT_READ_URI_PERMISSION
        }, PICK_GAME)
    }

    private fun requestAccess() {
        if (isFinishing || isDestroyed) return
        AlertDialog.Builder(this)
            .setTitle("Allow direct game access?")
            .setMessage("The emulator needs a local file path to play without copying. Android’s All files access allows reading and writing shared storage. PPSS44 links only the folder you choose. You can cancel and import a copy instead.")
            .setPositiveButton("Open settings") { _, _ ->
                try {
                    startActivityForResult(Intent(Settings.ACTION_MANAGE_APP_ALL_FILES_ACCESS_PERMISSION,
                        Uri.parse("package:" + packageName)), ACCESS)
                } catch (_: android.content.ActivityNotFoundException) {
                    try {
                        startActivityForResult(Intent(Settings.ACTION_MANAGE_ALL_FILES_ACCESS_PERMISSION), ACCESS)
                    } catch (_: android.content.ActivityNotFoundException) {
                        deliver("error", "Enable All files access for PPSS44 in Android settings, then choose the folder again.")
                    }
                }
            }
            .setNegativeButton("Cancel") { _, _ -> pendingDocument = null }
            .setOnCancelListener { pendingDocument = null }
            .show()
    }

    override fun onActivityResult(request: Int, result: Int, data: Intent?) {
        super.onActivityResult(request, result, data)
        when (request) {
            LIBRARY -> if (result == RESULT_OK && data?.getBooleanExtra("choose_folder", false) == true) {
                chooseGame(null)
            }
            PICK_GAME -> {
                if (result != RESULT_OK) return
                val uri = data?.data ?: return
                val doc = runCatching { LinkedGames.document(uri) }.getOrElse {
                    deliver("error", "Select a local game folder in phone storage or on an SD card.")
                    return
                }
                checkFolder(doc, expected, true)
            }
            ACCESS -> {
                if (!Environment.isExternalStorageManager()) {
                    deliver("error", "Access is off. No files were copied.")
                    pendingDocument = null
                    return
                }
                val doc = pendingDocument
                pendingDocument = null
                if (doc != null) checkFolder(doc, expected, false) else refreshLibrary()
            }
        }
    }

    private fun checkFolder(document: String, expectedId: String?, mayAsk: Boolean) {
        if (busy()) return
        background.launch {
            val job = coroutineContext[Job]
            val result = runCatching {
                LinkedGames.link(this@DeckActivity, document, expectedId) { count, section ->
                    if (job?.isActive != true) throw CancellationException()
                    deliver("scanning", "Checking " + section.ifBlank { "game folder" } + " · $count files")
                }
            }
            withContext(Dispatchers.Main) {
                result.onSuccess { (id, summary) ->
                    deliver("linked", id)
                    deliver("notice", "Folder checked · $summary")
                    refreshLibrary()
                }.onFailure { error ->
                    if (mayAsk && !Environment.isExternalStorageManager() &&
                        (error is IOException || error is SecurityException)) {
                        expected = expectedId
                        pendingDocument = document
                        requestAccess()
                    } else {
                        deliver("error", if (error is IOException && error.message?.startsWith("/") == false)
                            error.message else "Choose the folder containing eboot.bin and sce_sys.")
                    }
                }
            }
        }
    }

    override fun refreshLibrary() {
        refreshJob?.cancel()
        refreshJob = background.launch {
            val context = this@DeckActivity
            runCatching {
                val initial = assets.open("ppss44-default.json").bufferedReader().use { it.readText() }
                updatePreset(initial, true)
            }.onFailure { if (it !is CancellationException) deliver("error", "Couldn’t set defaults. Try Apply settings.") }
            val out = JSONArray()
            var remaining = 2_000_000
            val linked = LinkedGames.ids(context)
            val local = filesDir.resolve("games").listFiles().orEmpty().filter {
                it.name.matches(Regex("[A-Z]{4}[0-9]{5}")) &&
                    DirectGameLaunchRequest.resolve(filesDir, it.name) is DirectGameLaunchRequest.Resolution.Ready
            }.associateBy { it.name }
            for (id in (linked + local.keys.sorted()).distinct()) {
                ensureActive()
                val isLink = id in linked
                val folder = if (isLink) runCatching { LinkedGames.open(context, id) }.getOrNull() else null
                val dir = if (isLink) folder?.root else local[id]
                val title = folder?.info?.title?.take(64) ?: runCatching {
                    val source = requireNotNull(dir).resolve("sce_sys/param.sfo")
                    require(source.length() in 1L..1048576L && source.canonicalFile == source.absoluteFile)
                    TitleInfo.parse(source.readBytes()).title.take(64)
                }.getOrDefault(id)
                val game = JSONObject().put("title", title).put("id", id)
                    .put("linked", isLink).put("missing", dir == null).put("local", id in local)
                if (isLink) game.put("scan", LinkedGames.scanSummary(context, id).orEmpty())
                if (dir != null && remaining > 0) thumbnail(dir)?.let {
                    if (it.length <= remaining) {
                        game.put("thumb", it)
                        remaining -= it.length
                    }
                }
                out.put(game)
            }
            ensureActive()
            deliver("synced", out.toString())
        }
    }

    private fun startLinked(id: String) {
        background.launch {
            val result = runCatching { LinkedGames.open(this@DeckActivity, id) }
            withContext(Dispatchers.Main) {
                if (result.isSuccess) {
                    startActivity(Intent(this@DeckActivity, MainActivity::class.java)
                        .putExtra("ppss44_game", id).putExtra("ppss44_linked", true))
                } else if (!Environment.isExternalStorageManager()) {
                    pendingDocument = null
                    requestAccess()
                } else deliver("error", "Can’t read this game. Open Options and choose its folder again.")
            }
        }
    }

    override fun `internal`(action: String, value: String) {
        if (action == "apply") {
            background.launch {
                runCatching { updatePreset(value, false) }
                    .onSuccess { deliver("notice", "Preset applied. Restart the game to use it.") }
                    .onFailure { deliver("error", "Couldn’t update the emulator profile.") }
            }
            return
        }
        if (action == "link") {
            chooseGame(value.takeIf { it.isNotEmpty() })
            return
        }
        if (action == "unlink") {
            if (busy()) return
            background.launch {
                runCatching { LinkedGames.unlink(this@DeckActivity, value) }
                    .onSuccess {
                        deliver("notice", "Link removed. Game files and saves kept.")
                        withContext(Dispatchers.Main) { refreshLibrary() }
                    }
                    .onFailure { deliver("error", "Couldn’t remove the link.") }
            }
            return
        }
        val target = Intent(this, MainActivity::class.java)
        when (action) {
            "play" -> {
                if (LinkedGames.contains(this, value)) {
                    startLinked(value)
                    return
                }
                val result = DirectGameLaunchRequest.resolve(filesDir, value)
                if (result !is DirectGameLaunchRequest.Resolution.Ready) {
                    deliver("error", "Open the library and import this game first.")
                    return
                }
                target.putExtra("ppss44_game", result.gameId)
            }
            "advanced" -> target.putExtra("ppss44_settings", true).putExtra("ppss44_settings_for", value)
            "library" -> Unit
            else -> return
        }
        startActivityForResult(target, LIBRARY)
    }

    private companion object {
        const val PICK_GAME = 510
        const val ACCESS = 511
        const val LIBRARY = 512
    }

    override fun onDestroy() {
        background.cancel()
        super.onDestroy()
    }
}
