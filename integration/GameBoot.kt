// SPDX-License-Identifier: GPL-2.0-or-later
package com.bachatas4.android

import android.content.Context
import com.bachatas4.android.runtime.driver.DriverAbi
import com.bachatas4.android.runtime.driver.DriverRegistry
import com.bachatas4.android.runtime.settings.ResolvedRuntimeProfile
import com.bachatas4.android.runtime.settings.RuntimeGuestBackend
import space.co.ppss44.BootPlan

/** Resolve once per session. The profile store is the only selection authority. */
internal class GameBoot(context: Context, private val gameId: String) {
    private val registry = DriverRegistry(context.filesDir.toPath().resolve("vulkan-drivers/installed"))
    var frames = 0
    var exit: Int? = null

    suspend fun resolve(provider: RuntimeLaunchProfileProvider): ResolvedRuntimeProfile {
        val profile = provider.resolve(gameId, RuntimeGuestBackend.FEX)
        val id = profile.driverId
        val abi = if (DriverRegistry.ID_PATTERN.matches(id)) registry.resolve(id)?.metadata?.abi else null
        val resolved = BootPlan.driver(id, abi?.let { it == DriverAbi.LINUX_GLIBC })
        return profile.copy(driverId = resolved)
    }
}
