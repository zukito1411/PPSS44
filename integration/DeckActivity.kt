// SPDX-License-Identifier: GPL-2.0-or-later
package com.bachatas4.android

import android.content.Intent
import android.os.Build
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

    // Only send small, re-encoded images from the app's own game library to the home screen.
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

    override fun refreshLibrary() {
        background.launch {
            runCatching {
                val initial = assets.open("ppss44-default.json").bufferedReader().use { it.readText() }
                updatePreset(initial, true)
            }.onFailure { deliver("error", "Couldn’t set defaults. Try Apply settings.") }
            val out = JSONArray()
            var remaining = 2_000_000
            filesDir.resolve("games").listFiles()?.sortedBy { it.name }?.forEach { dir ->
                val id = dir.name
                if (!id.matches(Regex("[A-Z]{4}[0-9]{5}"))) return@forEach
                if (DirectGameLaunchRequest.resolve(filesDir, id) !is DirectGameLaunchRequest.Resolution.Ready) return@forEach
                val title = runCatching {
                    val source = dir.resolve("sce_sys/param.sfo")
                    require(source.length() in 1L..1048576L)
                    TitleInfo.parse(source.readBytes()).title.take(64)
                }.getOrDefault(id)
                val game = JSONObject().put("title", title).put("id", id)
                if (remaining > 0) thumbnail(dir)?.let {
                    if (it.length <= remaining) {
                        game.put("thumb", it)
                        remaining -= it.length
                    }
                }
                out.put(game)
            }
            deliver("synced", out.toString())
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
        val target = Intent(this, MainActivity::class.java)
        when (action) {
            "play" -> {
                val result = DirectGameLaunchRequest.resolve(filesDir, value)
                if (result !is DirectGameLaunchRequest.Resolution.Ready) {
                    deliver("error", "Open the library and import this game first.")
                    return
                }
                target.putExtra("ppss44_game", result.gameId)
            }
            "advanced" -> target.putExtra("ppss44_settings", true)
            "library" -> Unit
            else -> return
        }
        startActivity(target)
    }

    override fun onDestroy() {
        background.cancel()
        super.onDestroy()
    }
}
