// SPDX-License-Identifier: GPL-2.0-or-later
package com.bachatas4.android

import android.content.Context
import com.bachatas4.android.runtime.driver.DriverAbi
import com.bachatas4.android.runtime.driver.InstalledDriver
import com.bachatas4.android.runtime.vortek.AndroidTurnip
import com.bachatas4.android.runtime.vortek.VortekServerController
import com.bachatas4.android.runtime.driver.DriverRegistry
import com.bachatas4.android.runtime.settings.ResolvedRuntimeProfile
import com.bachatas4.android.runtime.settings.RuntimeGuestBackend
import space.co.ppss44.BootPlan
import space.co.ppss44.PhoneTuning
import com.bachatas4.android.runtime.settings.ValueSource

/** Resolve once per session. The profile store is the only selection authority. */
internal class GameBoot(context: Context, private val gameId: String) {
    private val registry = DriverRegistry(context.filesDir.toPath().resolve("vulkan-drivers/installed"))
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

    suspend fun resolve(provider: RuntimeLaunchProfileProvider): ResolvedRuntimeProfile {
        val profile = provider.resolve(gameId, RuntimeGuestBackend.FEX)
        val id = profile.driverId
        val driver = if (DriverRegistry.ID_PATTERN.matches(id)) registry.resolve(id) else null
        val abi = driver?.metadata?.abi
        val resolved = BootPlan.driver(id, abi?.let { it == DriverAbi.LINUX_GLIBC })
        androidDriver = driver?.takeIf { abi == DriverAbi.ANDROID_BIONIC }
        return profile.copy(driverId = resolved)
    }
}
