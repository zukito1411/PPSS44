"""Landscape adjustments for the pinned Compose sources. Keep the original event handlers."""
from pathlib import Path
from textwrap import dedent, indent


def apply(component, edit):
    def lines(name):
        source = component(name).read_text().splitlines(keepends=True)
        return lambda first, last: ''.join(source[first-1:last])

    def replace(name, first, last, patch, marker):
        before = lines(name)(first, last)
        if marker not in before:
            raise ValueError(f"Unexpected {name} section at {first}")
        edit(component(name), before, patch)

    def mod(name, first, last, patches):
        before = after = lines(name)(first, last)
        for old, new in patches:
            if old not in after:
                raise ValueError(f"Missing {old} in {name} at {first}")
            after = after.replace(old, new)
        edit(component(name), before, after)

    main = component('MainActivity')
    edit(main, '    override fun onCreate(savedInstanceState: Bundle?) {', '''    override fun onWindowFocusChanged(hasFocus: Boolean) {
        super.onWindowFocusChanged(hasFocus)
        if (hasFocus) window.insetsController?.apply {
            systemBarsBehavior = android.view.WindowInsetsController.BEHAVIOR_SHOW_TRANSIENT_BARS_BY_SWIPE
            hide(android.view.WindowInsets.Type.systemBars())
        }
    }

    override fun onCreate(savedInstanceState: Bundle?) {''')
    mode = component('SessionWindowModeEffect')
    edit(mode, 'SessionWindowMode.Portrait.orientation', 'android.content.pm.ActivityInfo.SCREEN_ORIENTATION_LANDSCAPE')
    edit(mode, 'controller?.show(WindowInsetsCompat.Type.systemBars())', 'controller?.hide(WindowInsetsCompat.Type.systemBars())')

    name = 'SettingsScreen'
    settings = component(name)
    get = lines(name)
    edit(settings, 'import androidx.compose.foundation.layout.fillMaxSize',
         'import androidx.compose.foundation.layout.fillMaxSize\nimport androidx.compose.foundation.layout.fillMaxHeight')
    edit(settings, '"Settings (Game: ${scope.gameId})"', 'scope.gameId')
    edit(settings, 'onTabSelected = { activeTab = it },', '''onTabSelected = {
            if (activeTab != it) {
                viewModel.search("")
                isSearchActive = false
            }
            activeTab = it
        },''')
    edit(component('SettingsViewModel'), 'spec.help, spec.nativeKey, spec.category',
         '''spec.help, spec.nativeKey, spec.nativeKey.substringAfter('.').replace('_', ' '),
                    spec.nativeKey.removePrefix("BOX64_").replace('_', ' '), spec.category''')

    # Keep category navigation horizontal, but make the main tabs work vertically.
    nav = (get(224,266) + get(267,274).replace('dpad_left','dpad_up').replace('dpad_right','dpad_down')
           + get(275,305).replace('dpad_down','dpad_right') + get(306,360))
    nav = nav.replace('focusedCategoryIndex = (focusedCategoryIndex - 1).coerceAtLeast(0)',
                      'if (focusedCategoryIndex == 0) focusArea = "tabs" else focusedCategoryIndex--')
    nav = nav.replace('if (tabName == "Runtime" || tabName == "CPU") {', '''if (tabName != "Import" && tabName != "Export" && tabName != activeTab) {
                                            onTabSelected(tabName)
                                            if (tabName == "Runtime") onRuntime(SettingsRuntime.SHADPS4)
                                            if (tabName == "CPU") onRuntime(SettingsRuntime.BOX64)
                                        }
                                        if (tabName == "Runtime" || tabName == "CPU") {''')
    nav = nav.replace('if (focusArea == "categories") {\n                    focusedCategoryIndex = idx',
                      'if (focusedCategoryIndex != idx) {\n                    focusedCategoryIndex = idx')
    tabs = get(382,405).replace('label = label,','label = plainLabel(label),')
    tabs = tabs.replace('focusedTabIndex = index', 'focusArea = "tabs"\n                            focusedTabIndex = index')
    search = get(179,202).replace('horizontal = 16.dp, vertical = 12.dp', 'horizontal = 4.dp, vertical = 2.dp')
    search = search.replace('Search settings...', 'Search this section')
    body = get(407,444).replace('label = category,', 'label = plainLabel(category),')
    body = body.replace('LazyColumn(', '''androidx.compose.runtime.key(activeTab, state.selectedCategory) {
                    LazyColumn(''')
    body = body.replace('categoriesList.forEachIndexed', '''if (!isSearchActive) {
                                    TextButton(onClick = { onSearchActiveChange(true) }) { Text("Search") }
                                }
                                categoriesList.forEachIndexed''')
    body += '''                        if (state.query.isBlank()) {
                            item {
                                Text(guideText(state.selectedCategory, activeTab == "CPU"),
                                    modifier = Modifier.padding(horizontal = 10.dp),
                                    style = MaterialTheme.typography.bodyMedium, color = BachataPalette.Secondary)
                            }
                        }
'''
    body += get(445,451).replace('Emulation is active; changes apply next launch.', 'Restart the game to use these changes.')
    body += get(486,532).replace('if (state.runtime == SettingsRuntime.SHADPS4)',
        'if (state.runtime == SettingsRuntime.SHADPS4 && (state.selectedCategory == null || state.selectedCategory == "General") && (state.query.isBlank() || listOf("fex", "box64", "game engine", "cpu", "backend").any { it.contains(state.query, true) }))')
    body = body.replace('"Guest CPU backend"', '"How to run the game"')
    body = body.replace('option?.name?.lowercase() ?: "inherit"', 'option?.name ?: "Use main setting"')
    body = body.replace('"Uses the global backend."', '"Uses your main choice. FEX is the usual starting point."')
    body = body.replace('"FEX is the default; Box64 remains an explicit compatibility fallback."',
        '"Start with FEX. Try Box64 if a game won’t start. The Speed tab only affects Box64."')
    body += get(533,542).replace('Official Box64 preset', 'Box64 speed and stability')
    body += '''                                        Text(
                                            when (preset) {
                                                    Box64Preset.DEFAULT -> "Start here for a mix of speed and stability."
                                                    Box64Preset.SAFE -> "Try this if the game freezes. It may run slower."
                                                    Box64Preset.SAFEST -> "Uses extra checks. Try this if Safe still crashes."
                                                    Box64Preset.FAST -> "Tries to speed up slow games. Go back to Default if you see errors."
                                                    Box64Preset.FASTEST -> "Takes more shortcuts. The game may freeze or show errors."
                                                    Box64Preset.CUSTOM -> "Choose individual options below. Restore Default if the game stops working."
                                            },
                                            color = BachataPalette.Secondary,
                                        )
''' + get(549,572)
    body = body.replace('if (shown.isEmpty() && state.query.isNotEmpty())', 'if (state.settings.isEmpty() && state.query.isNotEmpty())')
    # Administrative actions belong at the bottom of the unfiltered settings list.
    body += '''                        if (activeTab == "Runtime" && state.selectedCategory == null && state.query.isBlank()) {
''' + indent(get(452,485), '    ').replace('Game import','Saved package passwords').replace(
        'Clears saved PKG passcodes used for package import.', 'Forgets passwords used to install packages. Games and saves stay in place.').replace(
        'Clear saved PKG keys', 'Forget passwords') + '''                        }
                    }
                    }
''' + get(574,605)
    body = body.replace('horizontal = 16.dp','horizontal = 4.dp').replace('Arrangement.spacedBy(12.dp)','Arrangement.spacedBy(7.dp)')
    layout = '''    Scaffold(containerColor = BachataPalette.Canvas) { contentPadding ->
''' + indent(dedent(nav), '        ') + '''
        val tabList = androidx.compose.foundation.lazy.rememberLazyListState()
        LaunchedEffect(focusedTabIndex) {
            if (tabList.layoutInfo.visibleItemsInfo.none { it.index == focusedTabIndex })
                tabList.animateScrollToItem(focusedTabIndex)
        }
        val categoryScrollState = rememberScrollState()
        val density = androidx.compose.ui.platform.LocalDensity.current
        LaunchedEffect(focusedCategoryIndex, activeTab) {
            val position = with(density) { (focusedCategoryIndex * 94).dp.roundToPx() }
            categoryScrollState.animateScrollTo(position.coerceAtLeast(0))
        }
        Row(Modifier.fillMaxSize().padding(contentPadding).padding(horizontal = 8.dp, vertical = 4.dp),
            horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            Column(Modifier.width(164.dp).fillMaxHeight()) {
                TextButton(onClick = onBack, modifier = Modifier.fillMaxWidth()) {
                    Text("‹  $title", style = MaterialTheme.typography.titleMedium,
                        color = BachataPalette.Accent, maxLines = 1)
                }
                LazyColumn(state = tabList, modifier = Modifier.fillMaxWidth().weight(1f),
                    verticalArrangement = Arrangement.spacedBy(3.dp)) {
                    items(tabs.size) { index ->
                        val pair = tabs[index]
''' + indent(tabs, '    ') + '''                Text("Swipe for more sections", style = MaterialTheme.typography.labelSmall,
                    color = BachataPalette.Secondary, modifier = Modifier.padding(4.dp))
            }
            Column(Modifier.weight(1f).fillMaxHeight()) {
                if (isSearchActive && (activeTab == "Runtime" || activeTab == "CPU")) {
''' + indent(search, '    ') + '''                }
''' + indent(body,'    ') + '''            }
        }
    }
}
'''
    replace(name, 168,608,layout,'BachataActionBar')
    replace(name,631,645,'''            .fillMaxWidth()
            .height(48.dp)
    ) {
        Row(
            modifier = Modifier.fillMaxSize().padding(horizontal = 9.dp),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(8.dp)
        ) {
''' + get(639,644).replace('24.dp','18.dp').replace('contentDescription = label', 'contentDescription = null'), '.height(76.dp)')
    mod(name,646,653,[('typography.labelSmall','typography.labelLarge')])
    replace(name,722,834,Path(__file__).with_name('SettingsGuide.kt.inc').read_text(), 'private fun SettingEditor')
    edit(settings, '    SettingsContent(\n        state = state,', '''    var transfer by remember { mutableStateOf("") }
    if (transfer.isNotBlank()) {
        val loading = transfer == "load"
        val target = (state.scope as? ProfileScope.Game)?.gameId ?: "all games"
        androidx.compose.material3.AlertDialog(
            onDismissRequest = { transfer = "" },
            title = { Text(if (loading) "Load settings for $target?" else "Save settings for $target?") },
            text = { Text(if (loading)
                "Choose a settings file you trust. It will replace these settings. Save a copy first if you want to undo this. Your game progress stays as it is."
                else "Keep a copy of these settings to load later. To back up game progress, use Save Data on Home.") },
            confirmButton = {
                TextButton(onClick = {
                    transfer = ""
                    if (loading) importer.launch(arrayOf("application/json"))
                    else exporter.launch("PPSS44-settings.json")
                }) { Text(if (loading) "Choose file" else "Save copy") }
            },
            dismissButton = { TextButton(onClick = { transfer = "" }) { Text("Cancel") } },
        )
    }
    SettingsContent(
        state = state,''')
    edit(settings, 'onImport = { importer.launch(arrayOf("application/json")) }', 'onImport = { transfer = "load" }')
    edit(settings, 'onExport = { exporter.launch("bachata-runtime-profile.json") }', 'onExport = { transfer = "save" }')

    name = "RawConfigScreen"
    edit(component(name), 'import androidx.compose.foundation.layout.Column', '''import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll''')
    mod(name,39,88,[
        ('.fillMaxSize()', '.fillMaxSize().verticalScroll(rememberScrollState())'),
        ('.padding(16.dp)', '.padding(8.dp)'), ('.weight(1f)', '.height(156.dp)'),
        ('Raw Runtime Configuration', 'Edit settings as text'),
        ('Edit raw JSON and environment variables. Drafts must pass validation before saving.',
         'Only use this for a specific fix. Save a copy of your settings first. Check for typing errors before saving. A valid file can still cause a crash.'),
        ('shadPS4 JSON','Game settings (JSON)'), ('Box64 Environment Variables','Box64 startup options')])
    edit(component(name), 'Text("Validate")', 'Text("Check for errors")')

    # Avoid a list of assignments squeezed between two fixed panels in landscape.
    name = 'ControllerMappingScreen'
    get = lines(name)
    controls = get(53,186).replace('Controller Mapping', 'Set up a gamepad').replace(
        'text = "Device: ${profile.device?.fallbackName ?: "Any connected controller"}"',
        'text = "${profile.device?.fallbackName ?: "Any connected controller"} · Choose a player. Try automatic setup first or press each button when asked. Swipe sideways for more actions."')
    controls = controls.replace('Auto-Map','Set up automatically').replace('Capture All','Set each button').replace(
        'Clear Mappings','Clear button choices').replace('Motion Controls','Tilt to move')
    replace(name,49,243,'''    val list = androidx.compose.foundation.lazy.rememberLazyListState()
    LaunchedEffect(state.captureQueue.firstOrNull(), state.conflict) {
        if (state.captureQueue.isNotEmpty() || state.conflict != null) list.scrollToItem(1)
    }
    LazyColumn(state = list, modifier = Modifier.fillMaxSize(),
        verticalArrangement = Arrangement.spacedBy(8.dp), contentPadding = PaddingValues(bottom = 16.dp)) {
        item {
            Column(Modifier.fillMaxWidth(), verticalArrangement = Arrangement.spacedBy(6.dp)) {
''' + indent(controls[:controls.index('        state.captureQueue')],'        ') + '''            }
        }
        item {
            Column(Modifier.fillMaxWidth()) {
''' + indent(controls[controls.index('        state.captureQueue'):], '        ') + '''            }
        }
''' + indent(dedent(get(192,232)), '        ').replace('Text("Remap")', 'Text("Change")') + '''        item { TextButton(onClick = onBack) { Text("Back to game settings") } }
    }
''','Button Assignments')

    name = "TouchLayoutEditorScreen"
    edit(component(name), 'import androidx.compose.foundation.layout.Column', '''import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.rememberScrollState''')
    mod(name,111,284,[
        ('Arrangement.spacedBy(12.dp)', 'Arrangement.spacedBy(6.dp)'),
        ('horizontal = 16.dp','horizontal = 6.dp'),
        ('text = "Position: X = %.2f, Y = %.2f".format(selected.centerX, selected.centerY)',
         'text = "Swipe across the buttons above to pick one. Use arrows to move it. Bring to front puts it above overlapping buttons. Tap Save when done."'),
        ('Row(\n                            horizontalArrangement = Arrangement.spacedBy(8.dp),',
         'Row(\n                            modifier = Modifier.horizontalScroll(rememberScrollState()),\n                            horizontalArrangement = Arrangement.spacedBy(8.dp),'),
        ('"Move: "', '"Move"'),
        ('"Size: "', '"Size"'),('"Visibility"', '"Show this button"'),
        ('Global Preferences', 'All touch buttons'),
        ('Vibration Feedback','Vibrate when tapped'),
        ('Auto-Center Analog Sticks','Center sticks when released'),
        ('"Opacity"', '"Visibility · higher is clearer"'),
        ('"Layout Scale"', '"Size of all buttons"'),
        ('Inherit Global','Use main layout'),('Configuration Saved Successfully','Touch layout saved')])

    name = "DriverManagerScreen"
    mod(name,98,108,[
        ('text = "Turnip Drivers"', 'text = "Graphics drivers"'),
        ('if (state.capabilities.remoteCatalogEnabled)', '''Text(
                            "A driver helps your phone draw the game. Keep the current one if it works. For missing graphics, try the phone driver or a compatible Turnip driver. Swipe for options. Only load a ZIP you trust.",
                            style = MaterialTheme.typography.bodyMedium, color = BachataPalette.Secondary)
                        if (state.capabilities.remoteCatalogEnabled)''')])
    mod(name,149,215,[
        ('Refresh Available', 'Check for drivers'), ('Import ZIP', 'Add driver ZIP'),
        ('Switch to System Driver','Use phone driver'),
        ('Uses the device’s Android Vulkan driver through the experimental ', 'Tries a different way to use your phone’s graphics driver. '),
        ('Vortek compatibility layer. Compatibility varies by device and game. ', 'Try this if other drivers fail. '),
        ('Opt-in only — never selected automatically.', 'Switch back if the picture gets worse.')])
