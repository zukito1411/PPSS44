// SPDX-License-Identifier: GPL-2.0-or-later
package com.bachatas4.android.feature.drivers

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.bachatas4.android.data.RuntimeProfileStore
import com.bachatas4.android.runtime.driver.InstalledDriver
import com.bachatas4.android.runtime.driver.TurnipReleaseAsset
import com.bachatas4.android.runtime.process.RuntimeVulkanDriverIds
import com.bachatas4.android.runtime.settings.ProfileScope
import dagger.hilt.android.lifecycle.HiltViewModel
import javax.inject.Inject
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock
import kotlinx.coroutines.withContext

data class DriverManagerUiState(
    val installed: List<InstalledDriver> = emptyList(),
    val available: List<TurnipReleaseAsset> = emptyList(),
    val scope: ProfileScope = ProfileScope.Global,
    val selectedDriverId: String = RuntimeVulkanDriverIds.SYSTEM,
    val inherited: Boolean = false,
    val host: String = "NATIVE",
    val savedDrivers: Map<String, String> = emptyMap(),
    val capabilities: DriverManagerCapabilities,
    val loading: Boolean = false,
    val downloadAsset: String? = null,
    val downloaded: Long = 0,
    val downloadTotal: Long = 0,
    val pendingDeleteId: String? = null,
    val error: String? = null,
)

@HiltViewModel
class DriverManagerViewModel @Inject constructor(
    private val backend: DriverManagerBackend,
    private val profiles: RuntimeProfileStore,
) : ViewModel() {
    private val ui = MutableStateFlow(DriverManagerUiState(capabilities = backend.capabilities()))
    val state: StateFlow<DriverManagerUiState> = ui
    private val guard = Mutex()

    init { refresh(false) }

    private fun host(id: String, installed: List<InstalledDriver>): String? = when (id) {
        RuntimeVulkanDriverIds.SYSTEM -> "NATIVE"
        RuntimeVulkanDriverIds.SYSTEM_VORTEK -> "GLIBC"
        else -> installed.firstOrNull { it.metadata.id == id }?.let {
            if (it.metadata.abi == com.bachatas4.android.runtime.driver.DriverAbi.LINUX_GLIBC) "GLIBC" else "NATIVE"
        }
    }

    // Only explicit user actions write to a profile. In particular, simply opening this
    // screen must never replace a missing driver or turn inheritance into an override.
    fun selectScope(scope: ProfileScope) {
        if (scope == ui.value.scope && ui.value.loading) return
        ui.update { it.copy(scope = scope, pendingDeleteId = null, loading = true) }
        refresh(false)
    }

    private suspend fun reload(scope: ProfileScope, force: Boolean) {
        val installed = backend.installed()
        val available = if (backend.capabilities().remoteCatalogEnabled) backend.releases(force) else emptyList()
        val profile = profiles.load(scope)
        val local = profile.driverId
        val inherited = scope is ProfileScope.Game && local == null
        val global = if (scope is ProfileScope.Game) profiles.load(ProfileScope.Global) else profile
        val selected = local ?: global.driverId ?: RuntimeVulkanDriverIds.SYSTEM
        val saved = (global.driverIds + profile.driverIds).filter { (slot, id) -> host(id, installed) == slot }
        val active = host(selected, installed) ?: "Unavailable"
        val missing = !RuntimeVulkanDriverIds.isSynthetic(selected) && installed.none { it.metadata.id == selected }
        ui.update {
            if (it.scope != scope) it else it.copy(installed = installed, available = available,
                selectedDriverId = selected, inherited = inherited, pendingDeleteId = null,
                host = active, savedDrivers = saved,
                error = if (missing) "Selected driver is not installed. Install it or choose another driver." else null)
        }
    }

    fun refresh(force: Boolean = true) = work(force = force) { }

    fun download(asset: TurnipReleaseAsset) = work(asset = asset.name) {
        require(backend.capabilities().remoteCatalogEnabled) { "Remote downloads are not available" }
        backend.download(asset) { done, total -> ui.update { it.copy(downloaded = done, downloadTotal = total) } }
    }

    fun importZip(bytes: ByteArray, assetName: String) = work {
        require(backend.capabilities().importEnabled)
        backend.importZip(bytes, assetName)
    }

    fun select(id: String?) = work { scope ->
        val installed = backend.installed()
        val slot = id?.let { requireNotNull(host(it, installed)) { "Driver is not installed" } }
        require(id != null || scope is ProfileScope.Game)
        profiles.update(scope) { current ->
            val saved = if (slot != null && id != null) current.driverIds + (slot to id) else current.driverIds
            current.copy(driverId = id, driverIds = saved)
        }
    }

    fun error(message: String) { ui.update { it.copy(error = message) } }
    fun requestDelete(id: String) { ui.update { it.copy(pendingDeleteId = id) } }
    fun cancelDelete() { ui.update { it.copy(pendingDeleteId = null) } }
    fun confirmDelete() {
        val id = ui.value.pendingDeleteId ?: return
        work { scope ->
            require(backend.capabilities().deleteEnabled)
            check(profiles.load(ProfileScope.Global).driverId != id) {
                "Choose another global driver before removing this one."
            }
            if (scope is ProfileScope.Game && profiles.load(scope).driverId == id)
                profiles.update(scope) { it.copy(driverId = null) }
            backend.remove(id)
        }
    }

    private fun work(force: Boolean = false, asset: String? = null, action: suspend (ProfileScope) -> Unit) =
        viewModelScope.launch {
            val scope = ui.value.scope
            guard.withLock {
                ui.update { it.copy(loading = true, downloadAsset = asset, downloaded = 0, downloadTotal = 0, error = null) }
                try {
                    withContext(Dispatchers.IO) {
                        action(scope)
                        reload(scope, force)
                    }
                } catch (cancelled: CancellationException) {
                    throw cancelled
                } catch (error: Exception) {
                    this@DriverManagerViewModel.error(error.message ?: "Driver operation failed.")
                } finally {
                    ui.update { it.copy(loading = false, downloadAsset = null, pendingDeleteId = null) }
                }
            }
        }
}
