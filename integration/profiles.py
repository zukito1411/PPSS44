"""Integrate 0.2.8 setting scopes, CPU and frame-generation controls."""
from pathlib import Path
from shutil import copyfile

HERE = Path(__file__).parent


def apply(component, edit):
    model = component("RuntimeProfile")
    copyfile(HERE/"Performance.kt", model.with_name("Performance.kt"))
    edit(component("RuntimeSettingSpec"), "    GLOBAL_ONLY,", "    GAME_ONLY,\n    GLOBAL_ONLY,")
    edit(model, "    val driverId: String? = null,", """    val driverId: String? = null,
    val driverIds: Map<String, String> = emptyMap(),
    val fexPreset: FexPreset? = null,
    val customFex: Map<String, String> = emptyMap(),
    val frameGenerationMode: FrameGenerationMode? = null,
    val maliGpuOptimizations: Boolean? = null,""")
    resolver = component("RuntimeProfileResolver")
    edit(resolver, "    val touchLayoutId: String?,", """    val touchLayoutId: String?,
    val performance: Performance = Performance.resolve(RuntimeProfile(), null),""")
    edit(resolver, 'driverId = game?.driverId ?: global.driverId ?: "system",',
         '''driverId = game?.driverId ?: global.driverId ?: "system",
            performance = Performance.resolve(global, game),''')
    edit(resolver, "game?.values?.containsKey(id) == true ->",
         "spec.scope != SettingScope.GLOBAL_ONLY && game?.values?.containsKey(id) == true ->")
    edit(resolver, "global.values.containsKey(id) ->",
         "spec.scope != SettingScope.GAME_ONLY && global.values.containsKey(id) ->")
    edit(resolver, "        profile.values.forEach", "        Performance.validate(profile.customFex)\n        profile.values.forEach")

    # Reset nullable native defaults, keeping unrelated fields written by the core.
    manager = component("ShadPs4ConfigManager")
    edit(manager, '        document = document.mergeUnknown(profile.unknownShadPs4)', '''        val root = document.root.toMutableMap()
        profile.settings.values.filter { it.spec.section != "Box64" && it.value == null }
            .groupBy { it.spec.section }.forEach { (section, settings) ->
                val group = root[section] as? JsonObject ?: return@forEach
                root[section] = JsonObject(group - settings.map { it.spec.nativeKey.substringAfter('.') }.toSet())
            }
        document = document.copy(root = JsonObject(root)).mergeUnknown(profile.unknownShadPs4)''')

    vm = component("SettingsViewModel")
    screen = component("SettingsScreen")
    for source in [vm, screen]:
        edit(source, 'import com.bachatas4.android.runtime.settings.ProfileScope', '''import com.bachatas4.android.runtime.settings.ProfileScope
import com.bachatas4.android.runtime.settings.FexPreset
import com.bachatas4.android.runtime.settings.FrameGenerationMode
import com.bachatas4.android.runtime.settings.Performance
import com.bachatas4.android.runtime.settings.SettingScope''')
    edit(vm, "    val profile: RuntimeProfile = RuntimeProfile(),", """    val global: RuntimeProfile = RuntimeProfile(),
    val profile: RuntimeProfile = RuntimeProfile(),""")
    edit(vm, 'mutableState.value = mutableState.value.copy(scope = scope, error = null)', '''mutableState.value = mutableState.value.copy(scope = scope, profile = RuntimeProfile(), error = null)
        search(mutableState.value.query)''')
    edit(vm, 'store.observe(scope).collectLatest { profile -> mutableState.value = mutableState.value.copy(profile = profile) }',
         '''val global = if (scope is ProfileScope.Game) store.load(ProfileScope.Global) else RuntimeProfile()
            store.observe(scope).collectLatest { profile ->
                mutableState.value = mutableState.value.copy(profile = profile, global = global, error = null)
            }''')
    edit(vm, '            (category == null || spec.category == category) &&', '''            (if (mutableState.value.scope is ProfileScope.Game) spec.scope != SettingScope.GLOBAL_ONLY
                else spec.scope != SettingScope.GAME_ONLY) &&
                (category == null || spec.category == category) &&''')
    edit(vm, '                store.update(scope) { profile }', '''                val specs = catalog.shadPs4 + catalog.box64
                com.bachatas4.android.runtime.settings.RuntimeProfileResolver(specs).resolve(profile, null)
                store.update(scope) { current ->
                    val localKeys = specs.filter { it.kind == SettingKind.PATH }.map { it.id }.toSet()
                    profile.copy(driverId = current.driverId, driverIds = current.driverIds, touchLayoutId = current.touchLayoutId,
                        controllerSlots = current.controllerSlots,
                        values = profile.values + current.values.filterKeys { it in localKeys })
                }''')
    edit(vm, '    fun setPreset(preset: Box64Preset)', '''    fun performance(key: String, value: String?) = mutate { profile ->
        when (key) {
            "fexPreset" -> profile.copy(fexPreset = value?.let { FexPreset.valueOf(it) })
            "frameGenerationMode" -> profile.copy(frameGenerationMode = value?.let { FrameGenerationMode.valueOf(it) })
            "mali" -> profile.copy(maliGpuOptimizations = value?.let { it == "1" })
            else -> profile.copy(customFex = (profile.customFex + (key to requireNotNull(value)))
                .also { Performance.validate(it) })
        }
    }

    fun setPreset(preset: Box64Preset)''')
    # Accept portable release fields. Machine-local drivers, storage and controller IDs stay local.
    transfer = component("ProfileTransfer")
    edit(transfer, '            driverId = null,', '            driverId = null, driverIds = emptyMap(),')
    edit(transfer, 'import kotlinx.serialization.json.Json\n', '''import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.JsonPrimitive
import kotlinx.serialization.json.jsonPrimitive
import kotlinx.serialization.json.jsonObject
''')
    edit(transfer, 'val profile = runCatching { json.decodeFromString<RuntimeProfile>(text) }', '''val profile = runCatching {
            val raw = json.parseToJsonElement(text).jsonObject
            val local = setOf("runtimeHost", "driverIds", "panvkV1BundleMigrationExamined",
                "panvkUniversalBundleMigrationExamined", "adrenoTurboMode", "controllerSlots",
                "touchLayoutId", "driverId")
            val portable = (raw - local).toMutableMap()
            raw["bigCoreAffinity"]?.takeIf { it != kotlinx.serialization.json.JsonNull }?.let { affinity ->
                val values = portable["values"]?.jsonObject.orEmpty()
                portable["values"] = JsonObject(values + ("general.big_core_affinity" to affinity))
            }
            portable.remove("bigCoreAffinity")
            portable["customFex"]?.takeIf { it != kotlinx.serialization.json.JsonNull }?.let { options ->
                portable["customFex"] = JsonObject(options.jsonObject.mapValues { (_, v) ->
                    JsonPrimitive(when (val rawValue = v.jsonPrimitive.content) {
                        "true" -> "1"
                        "false" -> "0"
                        else -> rawValue
                    })
                })
            }
            json.decodeFromJsonElement<RuntimeProfile>(JsonObject(portable))
        }''')
    edit(transfer, 'import kotlinx.serialization.json.jsonObject', '''import kotlinx.serialization.json.jsonObject
import kotlinx.serialization.json.decodeFromJsonElement''')
    edit(transfer, r'        json.encodeToString(sanitize(profile, specs)) + "\n"', '''        json.encodeToString(portable(sanitize(profile, specs))) + "\\n"

    private fun portable(profile: RuntimeProfile): JsonObject {
        val raw = json.parseToJsonElement(json.encodeToString(profile)).jsonObject.toMutableMap()
        val options = profile.customFex.mapValues { (key, value) ->
            when (key) {
                "SMCChecks" -> JsonPrimitive(value)
                "MaxInst" -> JsonPrimitive(value.toInt())
                else -> JsonPrimitive(value == "1")
            }
        }
        raw["customFex"] = JsonObject(options)
        raw.remove("driverIds")
        if (profile.guestBackend == null) raw.remove("guestBackend")
        if (profile.box64Preset == null) raw.remove("box64Preset")
        if (profile.unknownBox64.isEmpty()) raw.remove("unknownBox64")
        return JsonObject(raw)
    }''')
    edit(screen, '        if (initialGameId != null) viewModel.selectScope(ProfileScope.Game(initialGameId))\n    }',
         '''        if (initialGameId != null) viewModel.selectScope(ProfileScope.Game(initialGameId))
    }
    if (initialGameId != null && state.scope != ProfileScope.Game(initialGameId)) return''')
    edit(screen, '    initialGameId: String? = null,', '''    initialGameId: String? = null,
    openDrivers: Boolean = false,''')
    edit(screen, 'var activeTab by remember { mutableStateOf("Runtime") }',
         'var activeTab by remember { mutableStateOf(if (openDrivers) "Drivers" else "Runtime") }')
    edit(screen, '        onPreset = viewModel::setPreset,', '''        onPerformance = viewModel::performance,
        onPreset = viewModel::setPreset,''')
    edit(screen, '    onPreset: (Box64Preset) -> Unit,', '''    onPerformance: (String, String?) -> Unit,
    onPreset: (Box64Preset) -> Unit,''')
    edit(screen, 'add(Pair("Runtime", Icons.Default.PlayArrow))', '''add(Pair("Runtime", Icons.Default.PlayArrow))
                add(Pair("Performance", Icons.Default.Build))''')
    edit(screen, '                            "Drivers" -> {', '''                            "Performance" -> PerformancePanel(state, onPerformance)
                            "Drivers" -> {''')
    edit(screen, 'private fun plainLabel(key: String)', (HERE/"PerformancePanel.kt.inc").read_text() +
         '\nprivate fun plainLabel(key: String)')
    nav = component("BachataNavHost")
    edit(nav, '            SettingsScreen(\n                onBack', '''            SettingsScreen(
                openDrivers = openSettings && source?.getBooleanExtra("ppss44_drivers", false) == true,
                onBack''')
    edit(nav, '            SettingsScreen(\n                initialGameId', '''            SettingsScreen(
                openDrivers = openSettings && source?.getBooleanExtra("ppss44_drivers", false) == true,
                initialGameId''')
    runtime_tests = next(x for x in model.parents if x.name == "src") / "test/kotlin"
    tests, = runtime_tests.glob("**/RuntimeSettingCatalogTest.kt")
    copyfile(HERE.parent/'tests/ReleaseProfileTest.kt', tests.with_name('ReleaseProfileTest.kt'))

    # The expert editor uses the same ordinal representation as config.json.
    raw = component('RawConfigViewModel')
    edit(raw, 'profile.values[spec.id]?.let { document = document.set(spec.section, spec.nativeKey.substringAfter(\'.\'), it) }',
         '''profile.values[spec.id]?.let { value ->
                val native = if (spec.nativeEnumOrdinal) {
                    JsonPrimitive(spec.choices.indexOf((value as JsonPrimitive).content))
                } else value
                document = document.set(spec.section, spec.nativeKey.substringAfter('.'), native)
            }''')
    settings_tests = next(x for x in screen.parents if x.name == "src") / "test/kotlin"
    vm_test, = settings_tests.glob("**/SettingsViewModelTest.kt")
    edit(vm_test, 'assertEquals(86, viewModel.state.value.settings.size)', '''assertEquals(94, viewModel.state.value.settings.size)
        assertFalse(viewModel.state.value.settings.any { it.id == "gpu.fs_relaxed_precision" })
        viewModel.selectScope(ProfileScope.Game("CUSA15000"))
        assertEquals(90, viewModel.state.value.settings.size)
        assertTrue(viewModel.state.value.settings.any { it.id == "gpu.fs_relaxed_precision" })''')
    transfer_test, = settings_tests.glob("**/ProfileTransferTest.kt")
    edit(transfer_test, '    fun exportOmitsDriverAndPathValues() {', '''    fun portableReleaseOptionsRoundTrip() {
        val data = """{"schemaVersion":1,"runtimeHost":"NATIVE","driverId":"system",
            "driverIds":{"NATIVE":"system"},"fexPreset":"CUSTOM","customFex":{"VectorTSOEnabled":true,
            "MaxInst":3500},"frameGenerationMode":"ZEROFG_3X","bigCoreAffinity":true}"""
        val imported = ProfileTransfer.import(data, emptyList())
        assertEquals(null, imported.driverId)
        assertEquals("1", imported.customFex["VectorTSOEnabled"])
        assertEquals(JsonPrimitive(true), imported.values["general.big_core_affinity"])
        val copy = ProfileTransfer.import(ProfileTransfer.export(imported, emptyList()), emptyList())
        assertEquals(imported, copy)
    }

    @Test
    fun exportOmitsDriverAndPathValues() {''')
