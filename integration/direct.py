"""Connect the explicit folder choice to the native session without importing a game."""
def apply(android, component, edit):
    manifest = android/'src/main/AndroidManifest.xml'
    permission = '<uses-permission android:name="android.permission.POST_NOTIFICATIONS" />'
    edit(manifest, permission, permission + '\n    <uses-permission android:name="android.permission.MANAGE_EXTERNAL_STORAGE" />')
    nav = component("BachataNavHost")
    edit(nav, 'navController.navigate(BachataRoutes.Library) {', '''navController.navigate(
            if (deckLaunch) "session/$launchGame" else if (openSettings) settingsRoute else BachataRoutes.Library
        ) {''')
    edit(nav, 'showDriverActions = showDriverSelection,', '''showDriverActions = showDriverSelection,
                linkedGame = linkedLaunch && launchGame == entry.arguments?.getString("id"),''')
    for prefix in ('SettingsScreen(\n                ', 'initialGameId = requireNotNull(entry.arguments?.getString("id")),\n                '):
        before = prefix + 'onBack = { navController.popBackStack() },'
        edit(nav, before, prefix + '''onBack = {
                    if (openSettings && hostActivity != null) hostActivity.finish()
                    else navController.popBackStack()
                },''')
    screen = component("SessionScreen")
    edit(screen, 'viewModel: SessionViewModel = hiltViewModel(),', '''linkedGame: Boolean = false,
    viewModel: SessionViewModel = hiltViewModel(),''')
    edit(screen, 'viewModel.launch(gameId)', 'viewModel.launch(gameId, linkedGame)')
    vm = component("SessionViewModel")
    edit(vm, 'fun launch(gameId: String)', 'fun launch(gameId: String, linkedGame: Boolean = false)')
    edit(vm, 'val game = repository.getGame(gameId)', 'val game = if (linkedGame) null else repository.getGame(gameId)')
    # An upgrade may already have an imported game tree but a different Room schema.
    edit(vm, 'if (game == null)', '''val existing = if (!linkedGame && game == null &&
                gameId.matches(Regex("[A-Z]{4}[0-9]{5}")) && !gameId.startsWith("PPSA") &&
                java.io.File(context.filesDir, "games/$gameId/eboot.bin").isFile) "games/$gameId" else null
            if (!linkedGame && game == null && existing == null)''')
    edit(vm, 'ManagedSession.EXTRA_GAME_ID, game.id', 'ManagedSession.EXTRA_GAME_ID, gameId')
    edit(vm, 'ManagedSession.EXTRA_GAME_PATH, game.relativePath',
         'ManagedSession.EXTRA_GAME_PATH, if (linkedGame) "ppss44:linked" else (game?.relativePath ?: requireNotNull(existing))')

    service = component("EmulationService")
    edit(service, '''val gamesRoot = File(filesDir, "games").canonicalFile
            val gameRoot = File(filesDir, relativePath).canonicalFile
            require(gameRoot.toPath().startsWith(gamesRoot.toPath())) { "Game path escapes app storage" }''',
         '''val linked = relativePath == "ppss44:linked"
            val gameRoot = if (linked) {
                com.bachatas4.android.LinkedGames.open(this@EmulationService, gameId).root
            } else {
                val gamesRoot = File(filesDir, "games").canonicalFile
                val imported = File(filesDir, relativePath).canonicalFile
                require(imported.toPath().startsWith(gamesRoot.toPath())) { "Game path escapes app storage" }
                imported
            }''')
    edit(service, 'overrideRoot = gameRoot.toPath(),', '''overrideRoot = gameRoot.toPath(),
                        linkedGameRoot = if (linked) gameRoot.toPath() else null,''')
    launcher = component("RuntimeProcessLauncher")
    edit(launcher, 'val guestBackend: RuntimeGuestBackend,', '''val guestBackend: RuntimeGuestBackend,
    val linkedGameRoot: Path? = null,''')
    edit(launcher, 'require(overrideRoot.startsWith(storageRoot)) { "Game override escapes app storage" }',
         '''val linked = request.linkedGameRoot
        if (linked == null) {
            require(overrideRoot.startsWith(storageRoot)) { "Game override escapes app storage" }
        } else {
            require(overrideRootArgument == overrideRoot && overrideRoot == linked.toRealPath()
                && !overrideRoot.startsWith(storageRoot)) { "Invalid linked folder" }
            val boot = overrideRoot.resolve("eboot.bin")
            require(Files.isRegularFile(boot) && Files.isReadable(boot) && boot.toRealPath() == boot &&
                request.arguments == listOf("-g", boot.toString())) { "Invalid linked game executable" }
        }''')

    library = component("LibraryScreen")
    edit(library, 'title = { Text("Import game") }', 'title = { Text("Add a game") }')
    edit(library, 'text = { Text("Choose a game folder or a PS4 .pkg package.") },',
         '''text = {
                Column {
                    Text("Play from an extracted folder to save space. Choose Copy folder or Import PKG to store a separate copy in PPSS44.")
                    TextButton(onClick = {
                        showImportChooser = false
                        val host = generateSequence(context) { (it as? android.content.ContextWrapper)?.baseContext }
                            .filterIsInstance<android.app.Activity>().firstOrNull()
                        host?.setResult(android.app.Activity.RESULT_OK, android.content.Intent().putExtra("choose_folder", true))
                        host?.finish()
                    }) { Text("Play from folder") }
                }
            },''')
    edit(library, 'Text("Folder")', 'Text("Copy folder")')
    edit(library, 'Text("PKG")', 'Text("Import PKG")')
    edit(library, 'text = if (enabled) "Import Game"', 'text = if (enabled) "Add Game"')

    (test,) = android.parent.glob('**/src/test/kotlin/**/RuntimeProcessLauncherTest.kt')
    edit(test, '    private fun validRequest(', '''    @Test
    fun linkedGameUsesOriginalFilesAndPrivateStorage() {
        val base = validRequest()
        val game = temporaryFolder.newFolder().toPath().toRealPath()
        val boot = Files.write(game.resolve("eboot.bin"), byteArrayOf(1))
        val request = base.copy(overrideRoot = game, linkedGameRoot = game,
            arguments = listOf("-g", boot.toString()))
        val launcher = RuntimeProcessLauncher { FakeProcessHandle() }
        val cmd = launcher.command(request)
        assertEquals(game.toString(), cmd[cmd.indexOf("--override-root") + 1])
        assertEquals(base.storageRoot.toRealPath().toString(), cmd[cmd.indexOf("--bachata-storage-root") + 1])
        assertEquals(listOf("-g", boot.toString()), cmd.takeLast(2))
        assertFalse(Files.exists(base.storageRoot.resolve("games")))
        assertThrows(IllegalArgumentException::class.java) { launcher.command(request.copy(linkedGameRoot = null)) }
        assertThrows(IllegalArgumentException::class.java) { launcher.command(request.copy(linkedGameRoot = base.storageRoot)) }
        assertThrows(IllegalArgumentException::class.java) { launcher.command(request.copy(arguments = listOf("-g", "other"))) }
        assertThrows(IllegalArgumentException::class.java) { launcher.command(request.copy(socketPath = game.resolve("sock").toString())) }
        Files.delete(boot)
        assertThrows(IllegalArgumentException::class.java) { launcher.command(request) }
    }

    private fun validRequest(''')
