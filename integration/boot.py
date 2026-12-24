"""Resolve the selected driver and validate only the boot files on normal starts."""
def apply(component, edit):
    provider = component("RuntimeLaunchProfileProvider")
    edit(provider, "suspend fun resolve(gameId: String): ResolvedRuntimeProfile",
         "suspend fun resolve(gameId: String, overrideBackend: RuntimeGuestBackend? = null): ResolvedRuntimeProfile")
    edit(provider, "val game = store.load(ProfileScope.Game(gameId))",
         """val savedGame = store.load(ProfileScope.Game(gameId))
        val game = if (overrideBackend == null) savedGame else savedGame.copy(guestBackend = overrideBackend)""")

    service = component("EmulationService")
    edit(service, '"Bachata S4 emulation"', '"PPSS44 emulation"')
    edit(service, "import android.app.Notification\n", """import android.app.Notification
import com.bachatas4.android.GameBoot
""")
    edit(service, "private fun stopSession() {\n        process?.destroy()", """private fun stopSession() {
        stopRequested = true
        process?.destroy()""")
    edit(service, "val gate = space.co.ppss44.HomeActivity.sessionLock",
         """stopRequested = false
                    val gate = space.co.ppss44.HomeActivity.sessionLock""")
    edit(service, "    private suspend fun runSession(gameId: String, relativePath: String, vulkanDriver: RuntimeVulkanDriver) {",
         """    @Volatile private var stopRequested = false

    private suspend fun runSession(gameId: String, relativePath: String, vulkanDriver: RuntimeVulkanDriver) {
        val boot = GameBoot(this, gameId)
        try {
            var result = runAttempt(gameId, relativePath, vulkanDriver, boot)
            // runAttempt has completed its finally block, including controller and socket teardown.
            if (result is ManagedSessionState.Failed &&
                boot.retryDirect(stopRequested, result.code == RuntimeErrorCode.CONTENT_INVALID)) {
                ManagedSession.update(ManagedSessionState.Preparing("gen8"))
                val fallback = GameBoot(this, gameId, recovery = true)
                if (!stopRequested) result = runAttempt(gameId, relativePath, vulkanDriver, fallback)
            }
            ManagedSession.update(if (stopRequested) ManagedSessionState.Stopped(0) else result)
        } catch (cancelled: CancellationException) {
            ManagedSession.update(ManagedSessionState.Stopped(0))
            throw cancelled
        } catch (error: Exception) {
            ManagedSession.update(ManagedSessionState.Failed(RuntimeErrorCode.BACKEND_CRASHED,
                "Couldn’t prepare the game. Check your storage and reopen it."))
        } finally {
            stopSelf()
        }
    }

    private suspend fun runAttempt(gameId: String, relativePath: String, vulkanDriver: RuntimeVulkanDriver,
                                   boot: GameBoot): ManagedSessionState {
        var failure: ManagedSessionState.Failed? = null""")
    for stage in ("runtime", "display"):
        edit(service, f'ManagedSessionState.Preparing("{stage}")',
             f'ManagedSessionState.Preparing(if (boot.recovery) "gen8" else "{stage}")')
    edit(service, '        val outputFile = sessionLog.backendLog.toFile()', '''        if (boot.recovery) sessionLog.info("Vulkan", "Android Turnip stopped at 133 before any frames. Retrying with bundled Gen8 v5.")
        val outputFile = sessionLog.backendLog.toFile()''')
    edit(service, 'var runtimeRoot: Path? = null', 'var logRoot: Path? = null')
    edit(service, 'runtimeRoot = installedRuntime\n', 'logRoot = filesDir.toPath().resolve("runtime-home/.local/share/shadPS4/log")\n')
    edit(service, 'val outputFile = sessionLog.backendLog.toFile()', '''val outputFile = sessionLog.backendLog.toFile()
        val startedAt = System.currentTimeMillis()''')
    edit(service, 'val launchProfile = launchProfileProvider.resolve(gameId)', 'val launchProfile = boot.resolve(launchProfileProvider)')
    # Use the public version-1 launcher, X server, input and audio transport as a unit.
    edit(service, 'val guestBackend = launchProfile.guestBackend', '''val guestBackend = launchProfile.guestBackend
            check(guestBackend == RuntimeGuestBackend.FEX &&
                driverConfiguration.box64Mode == com.bachatas4.android.runtime.process.Box64Mode.HOST_GLIBC)
            sessionLog.info("Runtime", "PPSS44 standalone ARM64/FEX protocol 1")''')
    edit(service, "val environment = runtimeEnvironment", "val baseEnvironment = runtimeEnvironment")
    edit(service, "            val shadPs4Executable = if", '''            val tuning = boot.power(launchProfile, baseEnvironment)
            val environment = baseEnvironment + tuning
            sessionLog.info("Power", "CPU=${tuning["PPSS44_CPU"]} GPU=${tuning["PPSS44_GPU_FAMILY"]} queue=${tuning["PPSS44_GPU_QUEUE"]}")
            val shadPs4Executable = if''')
    edit(service, "driverConfiguration.environment + backendEnvironment", '''driverConfiguration.environment + backendEnvironment +
                launchProfile.performance.environment(60f).filterKeys { it.startsWith("FEX_") }''')
    edit(component("RuntimeProcessLauncher"), '            "BACHATA_FEX_TRACE_SIGSYS",', '''            "BACHATA_FEX_TRACE_SIGSYS",
            "PPSS44_CPU", "PPSS44_GPU_FAMILY", "PPSS44_GPU_QUEUE", "MESA_SHADER_CACHE_MAX_SIZE",
            "FEX_MAXINST", "FEX_MULTIBLOCK", "FEX_SMCCHECKS", "FEX_DYNAMICL1CACHE",
            "FEX_TSOENABLED", "FEX_HALFBARRIERTSOENABLED", "FEX_VECTORTSOENABLED",
            "FEX_STRICTINPROCESSSPLITLOCKS",''')
    edit(service, 'val nowNanos = System.nanoTime()', 'boot.frames++\n                        val nowNanos = System.nanoTime()')
    edit(service, '''                        ManagedSession.update(
                            ManagedSessionState.Failed(RuntimeErrorCode.CONTENT_INVALID, frame.substringAfter("code=")),
                        )''',
         '''                        val reason = frame.substringAfter("code=").substringBefore(" ")
                        val invalid = reason == "CONTENT_INVALID"
                        failure = ManagedSessionState.Failed(RuntimeErrorCode.CONTENT_INVALID,
                            if (invalid) "The engine could not open this game. Check that your extracted files are complete."
                            else "The game stopped while starting ($reason).")''')
    edit(service, '''            ManagedSession.update(ManagedSessionState.Stopped(process?.exitCode))
        } catch (_: CancellationException) {
            sessionLog.info("Session", "cancelled exitCode=${process?.exitCode}")
            ManagedSession.update(ManagedSessionState.Stopped(process?.exitCode))
        } catch (error: Exception) {
            val childOutput = runCatching { outputFile.readLines().takeLast(MAX_ERROR_LOG_LINES).joinToString(" | ") }
                .getOrDefault("")
            val detail = listOfNotNull(error.message, childOutput.ifBlank { null }).joinToString(": ")
            sessionLog.error("Session", "${error.javaClass.simpleName}: ${error.message.orEmpty()}")
            ManagedSession.update(
                ManagedSessionState.Failed(RuntimeErrorCode.BACKEND_CRASHED, detail.ifBlank { error.javaClass.simpleName }),
            )
        } finally {
            runtimeRoot?.resolve(".local/share/shadPS4/log/shad_log.txt")?.let { internalLog ->''',
         '''            boot.exit = process?.exitCode
        } catch (cancelled: CancellationException) {
            throw cancelled
        } catch (error: Exception) {
            if (!stopRequested && process?.isAlive == true) {
                runCatching { process?.waitFor(PROCESS_EXIT_TIMEOUT_SECONDS, TimeUnit.SECONDS) }
            }
            boot.exit = process?.exitCode
            val message = error.message.orEmpty()
            sessionLog.error("Session", "${error.javaClass.simpleName}: $message")
            val friendly = when {
                message.startsWith("Gen8 recovery") -> "The built-in Gen8 v5 driver could not be verified."
                message.startsWith("Can’t read ") || message.startsWith("Android Turnip") -> message
                message.contains("Linux ARM64") -> message
                message.contains("vortek", ignoreCase = true) -> "Phone driver unavailable. Choose a compatible Linux ARM64 driver in Options."
                message.contains("handshake") -> "The game engine couldn’t connect to the controls."
                message.contains("display surface") -> "Android couldn’t open the game screen."
                boot.exit != null -> "The game stopped during startup (code ${boot.exit})."
                message.contains("not installed") -> "The selected graphics driver is not installed."
                message.contains("folder", ignoreCase = true) -> "The game folder is unavailable. Choose it again from Options."
                else -> "The emulator couldn’t start the game."
            }
            if (failure == null) failure = ManagedSessionState.Failed(RuntimeErrorCode.BACKEND_CRASHED, friendly)
        } finally {
            logRoot?.let { log ->
                listOf(log.resolve("$gameId.log"), log.resolve("shad_log.txt"), log.resolve("shadps4.log"))
                    .filter { it.toFile().isFile && it.toFile().lastModified() >= startedAt }
                    .maxByOrNull { it.toFile().lastModified() }
            }?.let { internalLog ->''')
    edit(service, 'if (internalLog.toFile().isFile) {',
         'if (internalLog.toFile().length() in 1L..8_388_608L && !java.nio.file.Files.isSymbolicLink(internalLog)) {')
    edit(service, '''            sessionLog.info("Session", "cleanup complete")
            stopSelf()
        }
    }''',
         '''            sessionLog.info("Session", "cleanup complete")
        }
        failure?.let { return it }
        val exit = boot.exit
        return if (exit == 0) ManagedSessionState.Stopped(0)
        else ManagedSessionState.Failed(RuntimeErrorCode.BACKEND_CRASHED, when {
            boot.frames == 0 && exit == 126 -> "Android couldn’t load the game engine (126)."
            boot.frames == 0 && exit == 128 -> "The Android game process closed before the first picture."
            boot.frames == 0 && exit == 133 -> boot.startupError(outputFile)
            boot.frames == 0 -> "The game stopped before it could draw a picture (code ${exit ?: "unknown"})."
            else -> "The game closed unexpectedly (code ${exit ?: "unknown"})."
        })
    }''')
    edit(service, '        const val MAX_ERROR_LOG_LINES = 20\n', '')
    screen = component('SessionScreen')
    edit(screen, 'if (state != ManagedSessionState.Idle) {',
         '''if (state is ManagedSessionState.Failed || state is ManagedSessionState.Stopped) {
            notificationVisible = false
            showStopOverlay = false
        } else if (state != ManagedSessionState.Idle) {''')
    edit(screen, 'is ManagedSessionState.Preparing -> "Preparing: $stage"',
         '''is ManagedSessionState.Preparing -> when (stage) {
        "gen8" -> "Android Turnip stopped. Trying the built-in Gen8 v5 driver…"
        "runtime" -> "Starting the emulator…"
        "display" -> "Preparing the screen…"
        else -> stage
    }''')
    edit(screen, 'is ManagedSessionState.Running -> "Running: $gameId"', 'is ManagedSessionState.Running -> "Starting game…"')
    edit(screen, '    BackHandler(enabled = state is ManagedSessionState.Running) {',
         '''    val finished = state is ManagedSessionState.Failed || state is ManagedSessionState.Stopped
    BackHandler(enabled = finished) { onExit() }
    BackHandler(enabled = state is ManagedSessionState.Preparing) {
        context.startService(Intent(ManagedSession.ACTION_STOP).setClassName(context.packageName, ManagedSession.SERVICE_CLASS))
        onExit()
    }
    BackHandler(enabled = state is ManagedSessionState.Running) {''')
    edit(screen, '        FixedControllerOverlay(', '''        if (!finished) FixedControllerOverlay(''')
    edit(screen, '        if (showFps) {', '        if (showFps && !finished) {')
    edit(screen, '''        if (
            showDriverActions &&
            (state as? ManagedSessionState.Failed)?.detail?.contains("not installed") == true
        ) {
            Column(
                modifier = Modifier.align(androidx.compose.ui.Alignment.BottomEnd).padding(12.dp),
                horizontalAlignment = androidx.compose.ui.Alignment.End,
            ) {
                Button(onClick = onOpenDrivers) { Text("Open Turnip drivers") }
            }
        }''',
         '''        if (finished) {
            val issue = (state as? ManagedSessionState.Failed)?.detail
            Column(
                modifier = Modifier.fillMaxSize().background(BachataPalette.Canvas).padding(24.dp),
                verticalArrangement = androidx.compose.foundation.layout.Arrangement.Center,
                horizontalAlignment = Alignment.CenterHorizontally,
            ) {
                Text(issue ?: "Game closed", color = BachataPalette.Primary,
                    style = androidx.compose.material3.MaterialTheme.typography.titleMedium,
                    modifier = Modifier.padding(bottom = 12.dp))
                Button(onClick = onExit) { Text("Back to library") }
                if (showDriverActions && (issue?.contains("not installed") == true || issue?.contains("Linux ARM64") == true || issue?.startsWith("Android Turnip") == true || issue?.contains("(133)") == true))
                    Button(onClick = onOpenDrivers) { Text("Graphics drivers") }
            }
        }''')
