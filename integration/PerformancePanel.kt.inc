
@Composable
private fun PerformancePanel(state: SettingsUiState, update: (String, String?) -> Unit) {
    val p = state.profile
    val game = state.scope is ProfileScope.Game
    val global = state.global
    val cpu = p.fexPreset ?: global.fexPreset ?: FexPreset.DEFAULT
    val frames = p.frameGenerationMode ?: global.frameGenerationMode ?: FrameGenerationMode.OFF
    val inherit = if (game) "Use global" else "Default"
    @Composable
    fun options(label: String, key: String, value: String?, choices: Map<String, String>, reset: String? = null) {
        Text(label, style = MaterialTheme.typography.titleMedium)
        LazyRow(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
            if (reset != null) item { CategoryTab(reset, value == null, false) { update(key, null) } }
            items(choices.keys.toList()) { id ->
                CategoryTab(choices.getValue(id), id == value, false) { update(key, id) }
            }
        }
    }
    val booleans = linkedMapOf("1" to "On", "0" to "Off")
    LazyColumn(modifier = Modifier.fillMaxSize(), contentPadding = PaddingValues(10.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp)) {
        item {
            Text(if (game) "Game · " + (state.scope as ProfileScope.Game).gameId else "Global settings",
                color = BachataPalette.Accent)
            Text("Changes take effect next launch.", color = BachataPalette.Secondary)
            state.error?.let { Text(it, color = MaterialTheme.colorScheme.error) }
        }
        item {
            options("FEX CPU preset", "fexPreset", if (game) p.fexPreset?.name else cpu.name,
                linkedMapOf("DEFAULT" to "Default", "SAFE" to "Safe", "PERFORMANCE" to "Performance",
                    "CUSTOM" to "Custom"), if (game) "Use global" else null)
            Text(when (cpu) {
                FexPreset.DEFAULT -> "Default uses 5,000 instructions per block and tracks code changes."
                FexPreset.SAFE -> "Safe uses stricter memory ordering and smaller blocks. Try it for crashes."
                FexPreset.PERFORMANCE -> "Performance disables code change tracking. Some games may crash."
                FexPreset.CUSTOM -> if (game && p.fexPreset == null) "Using global custom options."
                    else "Custom options can affect stability."
            }, color = BachataPalette.Secondary)
        }
        if (p.fexPreset == FexPreset.CUSTOM) {
            val labels = mapOf("TSOEnabled" to "Total Store Order (TSO)", "VectorTSOEnabled" to "Vector TSO",
                "HalfBarrierTSOEnabled" to "Half-Barrier TSO", "StrictInProcessSplitLocks" to "Strict split locks",
                "Multiblock" to "Multiblock JIT", "DynamicL1Cache" to "Dynamic L1 cache")
            items(Performance.defaults.keys.toList()) { key ->
                val value = p.customFex[key] ?: Performance.defaults.getValue(key)
                when (key) {
                    "SMCChecks" -> options("SMC checks", key, value, mapOf("mtrack" to "mtrack", "none" to "none"))
                    "MaxInst" -> {
                        var draft by remember(value) { mutableStateOf(value) }
                        Row(verticalAlignment = Alignment.CenterVertically) {
                            OutlinedTextField(draft, { draft = it }, singleLine = true,
                                label = { Text("Max instructions per block (1–10000)") }, modifier = Modifier.weight(1f))
                            TextButton(onClick = { update(key, draft) },
                                enabled = draft.toIntOrNull()?.let { it in 1..10000 } == true) { Text("Apply") }
                        }
                    }
                    else -> options(labels.getValue(key), key, value, booleans)
                }
            }
        }
        item {
            options("Frame generation", "frameGenerationMode", if (game) p.frameGenerationMode?.name else frames.name,
                linkedMapOf("OFF" to "Off", "ZEROFG_2X" to "ZeroFG 2×", "ZEROFG_3X" to "ZeroFG 3×",
                    "ZEROFG_4X" to "ZeroFG 4×"), if (game) "Use global" else null)
            Text("ZeroFG needs spare GPU capacity. Turn it off if pacing gets worse.", color = BachataPalette.Secondary)
        }
        item {
            options("Mali GPU optimizations", "mali", p.maliGpuOptimizations?.let { if (it) "1" else "0" },
                booleans, inherit)
        }
    }
}
