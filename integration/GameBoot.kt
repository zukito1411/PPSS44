// SPDX-License-Identifier: GPL-2.0-or-later
package com.bachatas4.android

import android.content.Context
import android.os.Build
import com.bachatas4.android.runtime.driver.BundledTurnipInstaller
import com.bachatas4.android.runtime.driver.DriverAbi
import com.bachatas4.android.runtime.driver.DriverRegistry
import com.bachatas4.android.runtime.settings.ResolvedRuntimeProfile
import com.bachatas4.android.runtime.settings.RuntimeGuestBackend
import space.co.ppss44.BootPlan

/** Session-local routing. Never overwrite a selected driver or a game's saved profile. */
internal class GameBoot(private val context: Context, private val gameId: String) {
    private val root = context.filesDir.toPath().resolve("vulkan-drivers/installed")
    private val registry = DriverRegistry(root)
    var nativeAndroid = false
        private set
    val modern get() = nativeAndroid || gameId == "CUSA15000"
    val contract = java.util.UUID.randomUUID().toString().replace("-", "")
    var second = false
        private set
    var frames = 0
    var invalid = false
    var exit: Int? = null
    private var eligible = false

    private fun ensureBundled(id: String) {
        val bionic = id == BootPlan.V41
        val sha = if (bionic) BootPlan.V41_SHA else BootPlan.GEN8_SHA
        if (registry.resolve(id)?.metadata?.sha256 == sha) return
        val asset = if (bionic) "Turnip_Gen8_V41.zip" else "gen8-v5.zip"
        val driver = BundledTurnipInstaller(
            registryRoot = root,
            openAsset = { context.assets.open("drivers/$asset") },
            expectedSha256 = sha,
            assetName = asset,
            versionMarker = if (bionic) "gen8-v41" else "gen8-v5-9c7e022",
            sourceRepository = if (bionic) "StevenMXZ/Adreno-Tools-Drivers" else "JICA98/bachata-s4-drivers",
            releaseTag = if (bionic) "v27-r4" else "gen8-v5",
        ).ensureInstalled()
        check(driver.metadata.id == id)
    }

    suspend fun resolve(provider: RuntimeLaunchProfileProvider): ResolvedRuntimeProfile {
        val original = provider.resolve(gameId, RuntimeGuestBackend.FEX)
        val selected = BootPlan.choose(gameId, Build.SOC_MODEL.orEmpty(), original.driverId, second, nativeAndroid)
        if (selected == BootPlan.V41 || selected == BootPlan.UPDATE) ensureBundled(selected)
        val driver = if (DriverRegistry.ID_PATTERN.matches(selected)) registry.resolve(selected) else null
        nativeAndroid = BootPlan.useNative(selected, driver?.metadata?.abi == DriverAbi.ANDROID_BIONIC)
        eligible = driver != null && (selected == BootPlan.V41 || selected == BootPlan.UPDATE ||
            Build.SOC_MODEL.orEmpty().uppercase().let { "SM8735" in it || "8S GEN 4" in it })
        return original.copy(driverId = selected)
    }

    fun onFrame() { frames++ }

    fun switchAfterEarlyExit(stopped: Boolean): Boolean {
        if (!BootPlan.retry(gameId, exit ?: -1, frames > 0, stopped, second, eligible, invalid)) return false
        second = true
        exit = null
        return true
    }
}
