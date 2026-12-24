"""Android-native runtime and version 2 launch protocol for Bachata S4."""
def apply(android, component, edit, manifest):
    edit(manifest, 'android:name=".service.EmulationService"', '''android:name=".runtime.process.GameService"
            android:exported="false"
            android:process=":ppss44_game" />
        <service
            android:name=".service.EmulationService"''')
    launcher = component('RuntimeProcessLauncher')
    edit(launcher, 'val linkedGameRoot: Path? = null,', '''val linkedGameRoot: Path? = null,
    val contract: String? = null,''')
    edit(launcher, '    fun command(request: RuntimeProcessRequest): List<String> {', '''    private fun sessionArguments(request: RuntimeProcessRequest): List<String> {
        val storage = request.storageRoot.toRealPath()
        val root = request.overrideRoot.toAbsolutePath().normalize()
        val boot = root.resolve("eboot.bin")
        val socket = Paths.get(request.socketPath)
        val nonce = requireNotNull(request.contract)
        require(nonce.matches(Regex("[0-9a-f]{32}")))
        require(root == root.toRealPath() && Files.isDirectory(root))
        if (request.linkedGameRoot == null) {
            require(root.startsWith(storage))
        } else {
            require(root == request.linkedGameRoot.toRealPath() && !root.startsWith(storage))
        }
        require(Files.isRegularFile(boot) && Files.isReadable(boot) && boot.toRealPath() == boot)
        require(request.arguments == listOf("-g", boot.toString()))
        require(socket.isAbsolute && socket.parent.toRealPath() == storage && socket.fileName.toString() == "runtime-control.sock")
        return listOf("--override-root", root.toString(), "--bachata-storage-root", storage.toString(),
            "--bachata-socket", socket.toString(), "--bachata-contract", nonce) + request.arguments
    }

    fun nativeArguments(request: RuntimeProcessRequest): List<String> {
        val directory = request.nativeLibraryDir.toRealPath()
        val lib = directory.resolve("libbachata_native_runtime.so")
        require(request.shadPs4Executable.toRealPath() == lib)
        validateNativeFile(directory, lib.toRealPath(), "Android engine")
        require(request.box64Mode == Box64Mode.APK_NATIVE)
        return listOf(lib.fileName.toString()) + sessionArguments(request)
    }

    fun command(request: RuntimeProcessRequest): List<String> {''')
    edit(launcher, '''                val loader = request.nativeLibraryDir.resolve(HOST_LOADER_LIBRARY).toRealPath()
                validateNativeFile(nativeLibraryDir, loader, "Host glibc loader")''', '''                val loader = request.nativeLibraryDir.resolve(if (request.contract == null) HOST_LOADER_LIBRARY
                    else "libppss44_modern_loader.so").toRealPath()
                validateNativeFile(nativeLibraryDir, loader, "Host glibc loader")''')
    edit(launcher, '        return launchCommand + listOf(', '''        if (request.contract != null) return launchCommand + shadPs4.toString() + sessionArguments(request)
        return launchCommand + listOf(''')
    edit(launcher, '            "BACHATA_FEX_TRACE_SIGSYS",', '''            "BACHATA_FEX_TRACE_SIGSYS",
            "BACHATA_DEV_DIR", "FEX_MAXINST", "FEX_MULTIBLOCK", "FEX_SMCCHECKS",
            "FEX_DYNAMICL1CACHE", "BACHATA_DISPLAY_REFRESH_MILLIHZ",
            "FEX_TSOENABLED", "FEX_HALFBARRIERTSOENABLED", "FEX_VECTORTSOENABLED",
            "FEX_STRICTINPROCESSSPLITLOCKS", "BACHATA_LSFG_MODE", "BACHATA_FG_ENGINE",
            "BACHATA_MALI_GPU_OPT", "PANVK_DEBUG",''')

    service = component("EmulationService")
    edit(service, '            xServer = WinlatorEmbeddedXServer(', '''            if (!boot.nativeAndroid) {
            xServer = WinlatorEmbeddedXServer(''')
    edit(service, 'sessionLog.info("Display", "embedded X server started display=${xServer.display}")',
         '''sessionLog.info("Display", "embedded X server started display=${xServer.display}")
            } else {
                check(target.surface.isValid) { "No Android display surface" }
                sessionLog.info("Display", "Android Vulkan surface")
            }''')
    edit(service, 'val xs = xServer.xServer', 'val xs = requireNotNull(xServer).xServer')
    edit(service, '''            val environment = runtimeEnvironment(installedRuntime, runtimeHome, socketRoot, xServer.display) +
                driverConfiguration.environment + backendEnvironment''',
         '''            val platform = if (boot.nativeAndroid) {
                check(driverConfiguration.box64Mode == com.bachatas4.android.runtime.process.Box64Mode.APK_NATIVE)
                installedRuntime.resolve("tmp").toFile().mkdirs()
                mapOf("HOME" to runtimeHome.toString(),
                    "TMPDIR" to cacheDir.path,
                    "XDG_CACHE_HOME" to File(cacheDir, "xdg").apply { mkdirs() }.path,
                    "BACHATA_ALSA_SOCKET" to File(socketRoot, UnixSocketConfig.ALSA_SERVER_PATH).path,
                    "BACHATA_FEX_TRACE_SIGSYS" to "1",
                    "MESA_SHADER_CACHE_DIR" to File(cacheDir, "shader-cache/mesa").apply { mkdirs() }.path)
            } else runtimeEnvironment(installedRuntime, runtimeHome, socketRoot, requireNotNull(xServer).display)
            val refresh = getSystemService(android.hardware.display.DisplayManager::class.java)
                ?.getDisplay(android.view.Display.DEFAULT_DISPLAY)?.refreshRate ?: 60f
            val tuning = launchProfile.performance.environment(refresh)
            sessionLog.info("Runtime", "FEX=${launchProfile.performance.preset} FG=${launchProfile.performance.frames}")
            val environment = platform + driverConfiguration.environment + backendEnvironment + tuning''')
    edit(service, 'val shadPs4Executable = if (guestBackend == RuntimeGuestBackend.FEX) {',
         '''val shadPs4Executable = if (boot.nativeAndroid) {
                nativeLibraryDir.resolve("libbachata_native_runtime.so")
            } else if (guestBackend == RuntimeGuestBackend.FEX) {''')
    edit(service, '''                RuntimeProcessLauncher().launch(
                    RuntimeProcessRequest(''', '''                val request = RuntimeProcessRequest(
                        contract = boot.contract,''')
    edit(service, '''                        guestBackend = guestBackend,
                    ),
                )''', '''                        guestBackend = guestBackend,
                    )
                if (boot.nativeAndroid) {
                    com.bachatas4.android.runtime.process.NativeSession.launch(this, target.surface, request)
                } else RuntimeProcessLauncher().launch(request)''')
    edit(service, 'clientSocket.inputStream.bufferedReader().forEachLine { frame ->',
         '''val events = clientSocket.inputStream.bufferedReader()
            run {
                clientSocket.soTimeout = 15_000
                val hello = events.readLine()
                check(hello == "BACHATA/1 HELLO version=2 contract=${boot.contract}") { "Incompatible engine handshake" }
                clientSocket.soTimeout = 0
            }
            events.forEachLine { frame ->''')
    (test,) = android.parent.glob('**/src/test/kotlin/**/RuntimeProcessLauncherTest.kt')
    edit(test, '    private fun validRequest(', '''    @Test
    fun androidEngineReceivesOriginalGamePrivateHomeAndContract() {
        val base = validRequest()
        val game = temporaryFolder.newFolder("CUSA15000").toPath().toRealPath()
        val boot = Files.write(game.resolve("eboot.bin"), byteArrayOf(1))
        val so = Files.write(base.nativeLibraryDir.resolve("libbachata_native_runtime.so"), byteArrayOf(1))
        val storage = base.storageRoot.toRealPath()
        val request = base.copy(overrideRoot = game, linkedGameRoot = game,
            socketPath = storage.resolve("runtime-control.sock").toString(),
            box64Mode = Box64Mode.APK_NATIVE, shadPs4Executable = so,
            arguments = listOf("-g", boot.toString()), contract = "a".repeat(32))
        val launcher = RuntimeProcessLauncher { FakeProcessHandle() }
        val args = launcher.nativeArguments(request)
        assertEquals(listOf("libbachata_native_runtime.so", "--override-root", game.toString(),
            "--bachata-storage-root", storage.toString(), "--bachata-socket", request.socketPath,
            "--bachata-contract", request.contract, "-g", boot.toString()), args)
        assertFalse(Files.exists(storage.resolve("games")))
        assertThrows(IllegalArgumentException::class.java) { launcher.nativeArguments(request.copy(contract = "bad")) }
        assertThrows(IllegalArgumentException::class.java) { launcher.nativeArguments(request.copy(linkedGameRoot = null)) }
        assertThrows(IllegalArgumentException::class.java) { launcher.nativeArguments(request.copy(arguments = listOf("-g", "other"))) }
        assertThrows(IllegalArgumentException::class.java) { launcher.nativeArguments(request.copy(socketPath = game.resolve("sock").toString())) }
        assertThrows(IllegalArgumentException::class.java) { launcher.nativeArguments(request.copy(box64Mode = Box64Mode.HOST_GLIBC)) }
    }

    private fun validRequest(''')
