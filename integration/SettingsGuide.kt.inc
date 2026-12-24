// Short labels are for display only. Stable names still select the original settings.
private fun plainLabel(key: String): String = when (key) {
    "Runtime" -> "PS4 settings"
    "CPU" -> "Speed · CPU"
    "Drivers" -> "Graphics drivers"
    "RAW" -> "Expert editor"
    "Controllers" -> "Gamepads"
    "Touch Input" -> "Touch buttons"
    "Import" -> "Load settings"
    "Export" -> "Save settings"
    "GPU" -> "GPU"
    "Audio" -> "Audio"
    "Input" -> "Input"
    "Vulkan" -> "Vulkan"
    "Debug" -> "Debug"
    "Log" -> "Log"
    "Debugging" -> "Tests"
    "Libraries" -> "Extra software"
    "Fragile or Legacy" -> "Older options"
    "Environment" -> "Startup values"
    "Arguments" -> "Launch options"
    else -> key
}

private fun guideText(category: String?, cpu: Boolean): String = when (category) {
    "GPU" -> "Adjust picture quality and smoothness. Lower the picture size if fights slow down."
    "Audio" -> "Adjust sound devices here. For loudness, look for Game volume under General."
    "Input" -> "Change how the game reads buttons, motion and typing. Use Gamepads to change individual buttons."
    "Vulkan" -> "Reuse graphics work to reduce pauses. Leave the testing tools alone during normal play."
    "Debug", "Debugging", "Log" -> "These tools help find faults. Recording extra details can slow games and fill storage."
    "General" -> "Change language, volume and pop-ups. Keep the original folders so the game can find its files."
    "Performance" -> "These shortcuts can trade accuracy for speed. Undo the last change if a game freezes."
    "Arguments", "Environment" -> "Extra instructions for starting the game. Leave them blank unless a specific fix asks for them."
    "Libraries" -> "Choose which helper files to load. A wrong choice can stop the picture or sound."
    "Compatibility", "Fragile or Legacy" -> "Workarounds for particular programs. Many have no effect on PS4 games."
    else -> if (cpu) "Only used with Box64. Keep Default if your game already runs well."
        else "Start with the defaults. Change one thing at a time, then restart the game to compare."
}

@Composable
private fun SettingEditor(
    spec: RuntimeSettingSpec,
    state: SettingsUiState,
    onValue: (RuntimeSettingSpec, String) -> Unit,
    onBoolean: (RuntimeSettingSpec, JsonPrimitive) -> Unit,
    onReset: (RuntimeSettingSpec) -> Unit,
) {
    val saved = state.profile.values[spec.id]
    val reset = if (state.scope is ProfileScope.Game && spec.scope != SettingScope.GAME_ONLY) "Use main setting" else "Auto"
    val initial = when (saved) {
        is JsonArray -> saved.joinToString(",") { (it as JsonPrimitive).content }
        else -> (saved as? JsonPrimitive)?.content.orEmpty()
    }
    var text by remember(spec.id, initial) { mutableStateOf(initial) }
    val hint = when (spec.kind) {
        SettingKind.INTEGER, SettingKind.DECIMAL -> listOfNotNull(
            spec.minimum?.let { "Min $it" }, spec.maximum?.let { "Max $it" }
        ).joinToString("   ").ifBlank { "Enter a number" }
        SettingKind.LIST -> "Separate entries with commas"
        SettingKind.PATH -> "Folder or file path"
        else -> "Enter a value"
    }
    BachataPanel(modifier = Modifier.fillMaxWidth(), color = BachataPalette.Surface) {
        Column(Modifier.fillMaxWidth().padding(horizontal = 14.dp, vertical = 10.dp),
            verticalArrangement = Arrangement.spacedBy(4.dp)) {
            HighlightedText(text = spec.title, query = state.query, style = MaterialTheme.typography.titleMedium)
            HighlightedText(text = spec.help, query = state.query,
                style = MaterialTheme.typography.bodyMedium, color = BachataPalette.Secondary)
            val required = when (spec.id) {
                "gpu.copy_gpu_buffers", "vulkan.pipeline_cache_enabled" -> true
                "log.sync", "general.dev_kit_mode", "vulkan.pipeline_cache_archived",
                "vulkan.vkvalidation_core_enabled" -> false
                else -> null
            }
            val inherited = state.global.values[spec.id]?.takeIf { spec.scope != SettingScope.GAME_ONLY }
            val fallback = inherited ?: spec.defaultValue
            if (required != null) {
                Text("Required on Android · " + if (required) "On" else "Off", color = BachataPalette.Accent)
            } else if (saved == null) {
                val origin = if (inherited != null) "Global" else "Default"
                val label = (fallback as? JsonPrimitive)?.content ?: fallback?.toString()
                Text("$origin · " + (label?.takeIf { it.isNotBlank() } ?: "Automatic"),
                    color = BachataPalette.Accent, style = MaterialTheme.typography.bodySmall)
            }
            if (required != null) {
                if (saved != null) TextButton(onClick = { onReset(spec) }) { Text("Clear saved preference") }
            } else if (spec.readOnlyReason != null) {
                Text(spec.readOnlyReason.orEmpty(), color = BachataPalette.Secondary)
            } else if (spec.kind == SettingKind.BOOLEAN || spec.kind == SettingKind.ENUM) {
                LazyRow(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                    item { CategoryTab(reset, saved == null, false) { onReset(spec) } }
                    if (spec.kind == SettingKind.BOOLEAN) {
                        items(listOf(true, false)) { choice ->
                            CategoryTab(if (choice) "On" else "Off", initial == choice.toString(), false) {
                                onBoolean(spec, JsonPrimitive(choice))
                            }
                        }
                    } else {
                        items(spec.choices) { choice ->
                            CategoryTab(choice, saved != null && initial == choice, false) { onValue(spec, choice) }
                        }
                    }
                }
            } else {
                Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                    OutlinedTextField(value = text, onValueChange = { text = it },
                        modifier = Modifier.weight(1f), singleLine = true,
                        placeholder = { Text(if (saved == null) reset else hint) },
                        label = { Text(hint) })
                    TextButton(onClick = { onValue(spec, text) }, enabled = text.isNotBlank()) { Text("Apply") }
                    TextButton(onClick = { text = ""; onReset(spec) }) { Text(reset) }
                }
            }
            if (state.query.isNotBlank() && spec.nativeKey.contains(state.query, ignoreCase = true)) {
                Text(spec.nativeKey, style = MaterialTheme.typography.labelSmall, color = BachataPalette.Secondary)
            }
        }
    }
}
