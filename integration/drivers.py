"""Keep the full driver manager. Offer the pinned packages offline before remote releases."""
from pathlib import Path

HERE = Path(__file__).parent


def apply(android, component, edit):
    module = android/'src/fdroid/kotlin/com/bachatas4/android/di/FdroidDriverModule.kt'
    edit(module, '    private val registry = DriverRegistry(root)', '''    private val registry = DriverRegistry(root)
    private val assets = context.assets
    private val bundled by lazy {
        val index = org.json.JSONArray(assets.open("drivers/catalog.json").bufferedReader().use { it.readText() })
        (0 until index.length()).associate { i ->
            val row = index.getJSONObject(i)
            val name = row.getString("name")
            val origin = "Bachata S4 0.2.8"
            val host = "Linux ARM64"
            val label = row.getString("title") + " · " + row.getString("gpu") + " · " + host
            val digest = row.getString("sha256")
            val prefix = if (row.getString("gpu") == "Mali") "panvk-" else "turnip-"
            val asset = TurnipReleaseAsset(label, origin, name, row.getLong("size"), "asset://drivers/$name")
            asset to (prefix + digest.take(16) to digest)
        }
    }
    private var remote: List<TurnipReleaseAsset> = emptyList()''')
    edit(module, '''    override fun releases(force: Boolean): List<TurnipReleaseAsset> = releaseClient.listReleases(force)
    override fun download(asset: TurnipReleaseAsset, progress: (Long, Long) -> Unit): InstalledDriver =
        downloader.download(asset, progress)''', '''    override fun releases(force: Boolean): List<TurnipReleaseAsset> {
        if (force) remote = releaseClient.listReleases(true)
        val installed = registry.listInstalled().map { it.metadata.sha256 }.toSet()
        val local = bundled.filterValues { it.second !in installed }.keys
        return local.toList() + remote
    }

    override fun download(asset: TurnipReleaseAsset, progress: (Long, Long) -> Unit): InstalledDriver {
        val verified = bundled[asset] ?: run {
            require(asset in remote)
            return downloader.download(asset, progress)
        }
        progress(0, asset.size)
        val bytes = assets.open("drivers/" + asset.name).use { it.readBytes() }
        val hash = java.security.MessageDigest.getInstance("SHA-256").digest(bytes)
            .joinToString("") { "%02x".format(it) }
        require(hash == verified.second && bytes.size.toLong() == asset.size) { "Bundled driver checksum mismatch" }
        val installed = installer.install(ByteArrayInputStream(bytes),
            DriverPackageSource("JICA98/Bachata-S4", asset.publishedAt, asset.name))
        check(installed.metadata.id == verified.first && installed.metadata.sha256 == hash)
        progress(asset.size, asset.size)
        return installed
    }''')
    # Give the release's Mali package its own identity. Only the verified universal V4
    # may use this backend. It must never enter the Bionic/AdrenoTools path.
    installer = component('TurnipPackageInstaller')
    edit(installer, '        val id = "turnip-${hash.take(16)}"', '''        val panvk = hash == "ee6e4804ce5c8d293cadc59f2847803b42f1c0f87090c9cfb72ae2ed71561c5c"
        val id = (if (panvk) "panvk-" else "turnip-") + hash.take(16)''')
    edit(installer, '        val abi = validateArm64Elf(libraryBytes)', '''        val abi = validateArm64Elf(libraryBytes)
        if (abi == DriverAbi.ANDROID_BIONIC) {
            require(metadata.libraryName.matches(Regex("(?:lib)?vulkan[._-][A-Za-z0-9._-]+[.]so")) &&
                libraryBytes.containsSequence(byteArrayOf(0, 72, 77, 73, 0))) {
                "This ZIP needs a 64-bit Android Vulkan driver. Choose a Turnip package with its original meta.json."
            }
        }
        require(panvk == (metadata.libraryName == "libvulkan_panfrost.so" || metadata.backend == "panvk-kbase")) {
            "Only the verified PanVK V4 package is supported"
        }
        require(!panvk || abi == DriverAbi.LINUX_GLIBC)''')
    edit(installer, '        val packageVersion: String? = null,', '''        val packageVersion: String? = null,
        val backend: String? = null,''')
    edit(installer, 'val icdName = if (abi == DriverAbi.LINUX_GLIBC) ICD_FILE else null',
         '''val icdName = when {
            panvk -> "panfrost_icd.aarch64.json"
            abi == DriverAbi.LINUX_GLIBC -> ICD_FILE
            else -> null
        }''')
    edit(installer, 'icdJson(finalLibrary)', 'icdJson(finalLibrary, panvk)')
    edit(installer, 'fun icdJson(library: Path)', 'fun icdJson(library: Path, panvk: Boolean)')
    edit(installer, '"api_version" to JsonPrimitive("1.4.0")', '"api_version" to JsonPrimitive(if (panvk) "1.4.363" else "1.4.0")')
    edit(component('DriverRegistry'), 'Regex("turnip-[0-9a-f]{16}")', 'Regex("(?:turnip|panvk)-[0-9a-f]{16}")')
    fixtures, = android.parent.glob("core/runtime/src/test/kotlin/**/TurnipPackageFixtures.kt")
    edit(fixtures, '    marker.toByteArray().copyInto(bytes, 64)', '''    marker.toByteArray().copyInto(bytes, 64)
    if (abi == DriverAbi.ANDROID_BIONIC) "HMI".toByteArray().copyInto(bytes, 80)''')
    vm = component('DriverManagerViewModel')
    edit(vm, vm.read_text(), (HERE/vm.name).read_text())
    screen = component('DriverManagerScreen')
    edit(screen, '"application/zip", "application/x-zip-compressed"',
         '"application/zip", "application/x-zip-compressed", "application/octet-stream"')
    edit(screen, '${driver.metadata.abi}',
         '${if (driver.metadata.abi == com.bachatas4.android.runtime.driver.DriverAbi.ANDROID_BIONIC) "Android · Vortek" else "Linux · Direct"}')
    edit(screen, '    val importer = rememberLauncherForActivityResult', '''    if (scope != state.scope) return
    val importer = rememberLauncherForActivityResult''')
    edit(screen, 'title = if (onContinue != null) "Select Turnip Driver" else "Turnip Drivers",',
         'title = if (onContinue != null) "Select graphics driver" else "Graphics drivers",')
    edit(screen, 'if (bytes != null) viewModel.importZip(bytes, uri.lastPathSegment ?: "imported.zip")\n            }',
         '''if (bytes != null) viewModel.importZip(bytes, uri.lastPathSegment ?: "imported.zip")
                else viewModel.error("Could not open the selected ZIP.")
            }.onFailure { viewModel.error(it.message ?: "Could not read the selected ZIP.") }''')
    edit(screen, 'text = "Trusted source: ${TurnipReleaseClient.REPOSITORY}",',
         'text = "Bundled drivers work offline. Check for drivers to see additional downloads.",')
    edit(screen, '                        when (state.selectedDriverId) {', '''                        if (state.inherited) Text("Using global driver", color = BachataPalette.Accent)
                        Text("Linux drivers run directly. Android Turnip uses the phone’s graphics bridge.", color = BachataPalette.Primary)
                        when (state.selectedDriverId) {''')
    edit(screen, '                    if (state.selectedDriverId != RuntimeVulkanDriverIds.SYSTEM) {',
         '''                    if (scope is ProfileScope.Game && !state.inherited) {
                        item { TextButton(onClick = { viewModel.select(null) }) { Text("Use global driver") } }
                    }
                    if (state.inherited || state.selectedDriverId != RuntimeVulkanDriverIds.SYSTEM) {''')
    edit(screen, '''                    if (state.selectedDriverId != RuntimeVulkanDriverIds.SYSTEM_VORTEK) {
                        item {
                            TextButton(
                                onClick = { viewModel.select(RuntimeVulkanDriverIds.SYSTEM_VORTEK) }
                            ) {
                                Text("Use Vortek (Experimental)")
                            }
                        }
                    }
''', "")
    edit(screen, 'if (state.selectedDriverId == RuntimeVulkanDriverIds.SYSTEM_VORTEK)',
         'if (!state.inherited && RuntimeVulkanDriverIds.isSynthetic(state.selectedDriverId))')
    edit(screen, 'text = "Selected",', 'text = if (state.inherited) "Global" else "Selected",')
    edit(screen, 'if (!isSelected) {', 'if (!isSelected || state.inherited) {')
    edit(screen, 'This driver is selected for the current scope. Switch to system and delete?',
         'Remove this driver? Other games that use it will need a different selection. Switch the global driver first if needed.')
    edit(screen, 'text = "Published: ${asset.publishedAt}",',
         '''text = if (asset.downloadUrl.startsWith("asset://")) "Bundled · ${asset.publishedAt}" else "Published: ${asset.publishedAt}",''')
    edit(screen, 'Text("Download & Install")', '''Text(if (asset.downloadUrl.startsWith("asset://")) "Install" else "Download & Install")''')
    edit(screen, '"Downloading Driver"', '"Installing driver"')
    edit(screen, 'enabled = state.downloadAsset == null', 'enabled = !state.loading')
    edit(screen, 'ForwardFab(onClick = continueAction)', 'if (!state.loading) ForwardFab(onClick = continueAction)')

    edit(screen, 'Selected Driver: System driver', 'Selected driver: Phone via Vortek')
    edit(screen, 'Use phone driver', 'Use phone driver via Vortek')
    # When a session is missing its override, repair that title, not the global profile.
    nav = component("BachataNavHost")
    edit(nav, 'onOpenDrivers = { navController.navigate(BachataRoutes.Drivers) },\n                showDriverActions',
         '''onOpenDrivers = { navController.navigate("drivers/game/" + requireNotNull(entry.arguments?.getString("id"))) },
                showDriverActions''')
    edit(nav, '        composable(BachataRoutes.GameSettings) { entry ->', '''        composable("drivers/game/{id}") { entry ->
            DriverManagerScreen(scope = ProfileScope.Game(requireNotNull(entry.arguments?.getString("id"))),
                onBack = { navController.popBackStack() })
        }
        composable(BachataRoutes.GameSettings) { entry ->''')

    test, = android.parent.glob("feature/drivers/src/test/kotlin/**/DriverManagerViewModelTest.kt")
    edit(test, "abi = DriverAbi.ANDROID_BIONIC", "abi = DriverAbi.LINUX_GLIBC")
    edit(test, "    fun playBackendRemapsStaleDriverSelection() = runBlocking {", '''    fun systemOverrideAndInheritanceRemainDistinctAcrossHosts() = runBlocking {
        val backend = FakeBackend(remote = true)
        val store = RuntimeProfileStore(temporaryFolder.root)
        val game = ProfileScope.Game("CUSA15000")
        store.update(ProfileScope.Global) { it.copy(driverId = backend.driver.metadata.id) }
        val vm = DriverManagerViewModel(backend, store)
        vm.selectScope(game)
        vm.refresh(false).join()
        assertTrue(vm.state.value.inherited)
        vm.select("system").join()
        assertEquals("system", store.load(game).driverId)
        vm.select("system-vortek").join()
        assertEquals("GLIBC", vm.state.value.host)
        assertEquals("system-vortek", vm.state.value.savedDrivers["GLIBC"])
        vm.select(null).join()
        assertEquals(null, store.load(game).driverId)
        assertEquals(backend.driver.metadata.id, vm.state.value.selectedDriverId)
        assertEquals(backend.driver.metadata.id, store.load(ProfileScope.Global).driverId)
    }

    @Test
    fun missingDriverIsReportedWithoutReplacingSelection() = runBlocking {''')
    edit(test, '''                it.selectedDriverId == backend.driver.metadata.id
            }
        }
        assertEquals(backend.driver.metadata.id, store.load(ProfileScope.Global).driverId)''',
         '''                it.error?.contains("not installed") == true
            }
        }
        assertEquals("turnip-deadbeefdeadbeef", store.load(ProfileScope.Global).driverId)''')
