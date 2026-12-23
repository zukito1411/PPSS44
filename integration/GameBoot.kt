// SPDX-License-Identifier: GPL-2.0-or-later
package com.bachatas4.android

import android.content.Context
import android.os.Build
import com.bachatas4.android.runtime.driver.BundledTurnipInstaller
import com.bachatas4.android.runtime.driver.BundledTurnipPackage
import com.bachatas4.android.runtime.settings.ResolvedRuntimeProfile
import com.bachatas4.android.runtime.settings.RuntimeGuestBackend
import space.co.ppss44.BootPlan

/** Per-session selection. Neither path rewrites the user's driver or processor preferences. */
internal class GameBoot(private val context: Context, private val gameId: String) {
    private val preferences = context.getSharedPreferences("ppss44-boot", Context.MODE_PRIVATE)
    private var cacheKey: String? = null
    var next: RuntimeGuestBackend? = null
    var second = false
    var frames = 0
    var glibc = false
    var invalid = false
    var exit: Int? = null
    var current: RuntimeGuestBackend? = null
    var driver: String? = null

    private fun ensureGraphics(): String {
        val pkg = BundledTurnipPackage(
            assetPath = "drivers/gen8-v5.zip",
            assetName = "Turnip-gen8-v5-9c7e022-EMULATOR.zip",
            displayLabel = "Turnip Gen8 v5",
            versionMarker = "gen8-v5-9c7e022",
            releaseTag = "gen8-v5",
            sha256 = BootPlan.GEN8_SHA,
        )
        return BundledTurnipInstaller(
            registryRoot = context.filesDir.toPath().resolve("vulkan-drivers/installed"),
            openAsset = { context.assets.open(pkg.assetPath) },
            packageSpec = pkg,
        ).ensureInstalled().metadata.id
    }

    suspend fun resolve(provider: RuntimeLaunchProfileProvider): ResolvedRuntimeProfile {
        val original = provider.resolve(gameId)
        if (!second) {
            driver = if (BootPlan.useGen8(gameId, Build.SOC_MODEL.orEmpty(), original.driverId)) {
                runCatching { ensureGraphics() }.getOrDefault(original.driverId)
            } else original.driverId
            if (gameId == "CUSA15000") {
                val key = "$gameId-$driver-${original.guestBackend.name}-${original.settings.mapValues { it.value.value?.toString() }.hashCode()}-${original.box64Preset}"
                cacheKey = key
                val last = preferences.getString(key, null)
                next = RuntimeGuestBackend.entries.firstOrNull { it.name == last }
            }
        }
        val selected = next ?: original.guestBackend
        current = selected
        val resolved = if (selected == original.guestBackend) original else provider.resolve(gameId, selected)
        return resolved.copy(driverId = driver ?: original.driverId)
    }

    fun onFrame() {
        // A process reaching the launcher or showing a splash is not proof of sustained rendering.
        if (++frames == 120 && second) {
            val key = cacheKey ?: return
            preferences.edit().putString(key, current?.name).apply()
        }
    }

    fun switchAfterEarlyExit(stopped: Boolean): Boolean {
        if (!BootPlan.retry(gameId, exit ?: -1, frames > 0, stopped, second, glibc, invalid)) return false
        next = if (current == RuntimeGuestBackend.FEX) RuntimeGuestBackend.BOX64 else RuntimeGuestBackend.FEX
        cacheKey?.let { preferences.edit().remove(it).apply() }
        second = true
        exit = null
        return true
    }
}
