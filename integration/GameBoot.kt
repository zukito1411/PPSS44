// SPDX-License-Identifier: GPL-2.0-or-later
package com.bachatas4.android

import android.content.Context
import com.bachatas4.android.runtime.driver.DriverAbi
import com.bachatas4.android.runtime.driver.InstalledDriver
import com.bachatas4.android.runtime.vortek.AndroidTurnip
import com.bachatas4.android.runtime.vortek.VortekServerController
import com.bachatas4.android.runtime.driver.DriverRegistry
import com.bachatas4.android.runtime.driver.DriverPackageSource
import com.bachatas4.android.runtime.driver.TurnipPackageInstaller
import java.security.MessageDigest
import com.bachatas4.android.runtime.settings.ResolvedRuntimeProfile
import com.bachatas4.android.runtime.settings.RuntimeGuestBackend
import space.co.ppss44.BootPlan
import space.co.ppss44.PhoneTuning
import com.bachatas4.android.runtime.settings.ValueSource

/** Resolve once per session. The profile store is the only selection authority. */
internal class GameBoot(private val context: Context, private val gameId: String,
                        val recovery: Boolean = false) {
    private val driverRoot = context.filesDir.toPath().resolve("vulkan-drivers/installed")
    private val registry = DriverRegistry(driverRoot)
    private val plan = PhoneTuning.load(context)

    fun power(profile: ResolvedRuntimeProfile, base: Map<String, String>): Map<String, String> {
        val source = profile.settings["gpu.present_mode"]?.source
        return plan.environment(source != ValueSource.DEFAULT, base["GLIBC_TUNABLES"])
    }

    private var androidDriver: InstalledDriver? = null
    val hostLabel: String get() = androidDriver?.metadata?.id ?: "system"
    fun controller(nativeDir: String): VortekServerController =
        androidDriver?.let { VortekServerController(AndroidTurnip(nativeDir, it)) }
            ?: VortekServerController()

    var frames = 0
    var exit: Int? = null

    // Only show a fixed stage description. Logs can contain private paths and driver diagnostics.
    fun startupError(output: java.io.File): String {
        val last = runCatching {
            java.io.RandomAccessFile(output, "r").use { input ->
                val bytes = ByteArray(minOf(262144L, input.length()).toInt())
                input.seek(input.length() - bytes.size)
                input.readFully(bytes)
                BootPlan.lastStage(String(bytes, Charsets.UTF_8))
            }
        }.getOrDefault("during startup")
        val name = if (recovery) "The built-in Gen8 v5 retry" else "The game"
        return "$name stopped $last (133). Try a different graphics driver for this game."
    }

    fun retryDirect(stopped: Boolean, contentError: Boolean) =
        BootPlan.retryDirect(androidDriver != null, exit, frames, contentError, stopped, recovery)

    // Read only the signed app asset. The guest starts with a fresh process and a direct ICD.
    // Never rewrite the user's game or global driver choice on automatic recovery.
    private fun bundledGen8(): InstalledDriver {
        val bytes = context.assets.open("drivers/" + BootPlan.GEN8_NAME).use { it.readBytes() }
        val sha = MessageDigest.getInstance("SHA-256").digest(bytes).joinToString("") { "%02x".format(it) }
        check(sha == BootPlan.GEN8_SHA) { "Gen8 recovery package failed verification" }
        val driver = TurnipPackageInstaller(driverRoot).install(bytes.inputStream(),
            DriverPackageSource("JICA98/Bachata-S4", "Bachata S4 0.2.8", BootPlan.GEN8_NAME))
        check(driver.metadata.id == BootPlan.GEN8_ID && driver.metadata.sha256 == sha &&
            driver.metadata.abi == DriverAbi.LINUX_GLIBC && driver.icdManifest != null)
        return driver
    }

    suspend fun resolve(provider: RuntimeLaunchProfileProvider): ResolvedRuntimeProfile {
        val profile = provider.resolve(gameId, RuntimeGuestBackend.FEX)
        if (recovery) return profile.copy(driverId = bundledGen8().metadata.id)
        val id = profile.driverId
        val driver = if (DriverRegistry.ID_PATTERN.matches(id)) registry.resolve(id) else null
        val abi = driver?.metadata?.abi
        val resolved = BootPlan.driver(id, abi?.let { it == DriverAbi.LINUX_GLIBC })
        androidDriver = driver?.takeIf { abi == DriverAbi.ANDROID_BIONIC }
        return profile.copy(driverId = resolved)
    }
}
