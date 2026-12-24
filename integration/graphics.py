"""Connect an installed Android Turnip driver to the Android half of Vortek."""
from pathlib import Path
from shutil import copyfile

HERE = Path(__file__).parent


def apply(android, component, edit):
    core = android.parent / "core/runtime/src/main"
    cpp = core / "cpp/vortek"
    jni = cpp / "bachata_vortek_jni.cpp"
    server = cpp / "bachata_vortek_server.cpp"
    context = cpp / "bachata_vk_context.c"
    bridge = component("VortekNativeBridge")
    copyfile(HERE / "AndroidTurnip.kt", bridge.with_name("AndroidTurnip.kt"))
    copyfile(HERE / "turnip_host.cpp", cpp / "turnip_host.cpp")
    edit(cpp / "CMakeLists.txt", "    bachata_vortek_jni.cpp", "    bachata_vortek_jni.cpp\n    turnip_host.cpp")
    edit(cpp / "CMakeLists.txt", "    PRIVATE\n    android", "    PRIVATE\n    adrenotools\n    android")
    edit(bridge, "        serverBuild: String,", '''        serverBuild: String,
        nativeDir: String = "",
        driverDir: String = "",
        library: String = "",''')
    edit(jni, "    jstring serverBuild) {", """    jstring serverBuild, jstring nativeDir,
    jstring driverDir, jstring library) {""")
    edit(jni, "    const int code = bachata_vortek_server_start(path.c_str(), client.c_str(), server.c_str());", """
    const auto native_dir = jstring_to_std(env, nativeDir);
    const auto driver_dir = jstring_to_std(env, driverDir);
    const auto name = jstring_to_std(env, library);
    if (env->ExceptionCheck()) return nullptr;
    const int code = bachata_vortek_server_start(path.c_str(), client.c_str(), server.c_str(),
        native_dir.c_str(), driver_dir.c_str(), name.c_str());""")
    for file in [server, cpp / "bachata_vortek_server.h"]:
        edit(file, "    const char* server_build)", """    const char* server_build,
    const char* native_dir, const char* driver_dir, const char* library)""")
    edit(server, "namespace {", """void* ppss44_open_loader(const char*, const char*, const char*);
bool ppss44_has_turnip(void*, void*);
namespace {""")
    edit(server, "int load_vulkan_loader() {", """int load_vulkan_loader(const char* native_dir, const char* directory, const char* library) {""")
    edit(server, "const int lr = load_vulkan_loader();",
         "const int lr = load_vulkan_loader(native_dir, driver_dir, library);")
    edit(server, 'void* lib = dlopen("libvulkan.so", RTLD_NOW | RTLD_LOCAL);',
         'void* lib = ppss44_open_loader(native_dir, directory, library);')
    edit(server, 'BACHATA_VORTEK_LOG("host_loader=libvulkan.so");',
         'BACHATA_VORTEK_LOG("host_loader=%s", *library ? library : "libvulkan.so");')
    edit(server, '            g_server.vk_instance = instance;', '''            g_server.vk_instance = instance;
            g_server.vkDestroyInstance = reinterpret_cast<ServerContext::DestroyInstanceFn>(
                gipa(instance, "vkDestroyInstance"));''')
    edit(server, "    set_state(BACHATA_VORTEK_STATE_LOADER_READY);", """
    if (*library && !ppss44_has_turnip(lib, g_server.vk_instance)) {
        BACHATA_VORTEK_ERR("stage=loader error=turnip_unavailable");
        return BACHATA_VORTEK_ERR_LOADER;
    }
    bachata_vk_bind_loader(lib);
    set_state(BACHATA_VORTEK_STATE_LOADER_READY);""")
    edit(server, "        dlclose(g_server.vulkan_lib);", """        bachata_vk_bind_loader(nullptr);
        dlclose(g_server.vulkan_lib);""")
    edit(server, "        g_server.vulkan_lib = nullptr;", "        g_server.vulkan_lib = nullptr;\n        g_server.vk_instance = nullptr;")
    # Probing and rendering must use the same loader. Dispose the dispatch table after joining workers.
    edit(cpp / "bachata_vk_context.h", "/** Open system libvulkan.so and resolve global entry points. Idempotent. */",
         "void bachata_vk_bind_loader(void* loader);")
    edit(context, '''    if (g_libvulkan) return 0;
    g_libvulkan = dlopen("libvulkan.so", RTLD_NOW | RTLD_LOCAL);
    if (!g_libvulkan) {
        g_libvulkan = dlopen(LIBVULKAN_PATH, RTLD_NOW | RTLD_LOCAL);
    }''', '    if (vulkanWrapper.vkGetInstanceProcAddr && vulkanWrapper.vkCreateInstance) return 0;')
    edit(context, "int bachata_vk_init_loader(void) {", '''void bachata_vk_bind_loader(void* loader) {
    memset(&vulkanWrapper, 0, sizeof(vulkanWrapper));
    g_libvulkan = loader; // borrowed from the session
}

int bachata_vk_init_loader(void) {''')
    edit(context, 'host_loader=libvulkan.so dispatch=ready', 'host_loader=session dispatch=ready')
    service = component("EmulationService")
    edit(service, "                    sessionShortId = shortId,", """                    sessionShortId = shortId,
                    controller = boot.controller(applicationInfo.nativeLibraryDir),""")
    edit(service, "                if (!start.ok) {", '''                if (!start.ok && boot.hostLabel != "system") {
                    throw IllegalStateException("Android Turnip could not start. Select Phone driver in this game’s Graphics driver settings.")
                }
                if (!start.ok) {''')
    edit(service, "driver=system-vortek box64Mode=HOST_GLIBC", "driver=${boot.hostLabel} via=Vortek")
    edit(component("VortekSessionSupport"), 'log(LOG_TAG, "host_loader=libvulkan.so")',
         'log(LOG_TAG, "host_loader=Android")')
    edit(component("WinlatorEmbeddedXServer"), '        val renderer = SurfaceWindowRenderer(scope, surface, xServer)',
         '        val renderer = SurfaceWindowRenderer(scope, surface, xServer, activeSurface)')
    edit(component("WinlatorEmbeddedXServer"), '    private val scope: CoroutineScope = CoroutineScope(SupervisorJob() + Dispatchers.Default),',
         '''    private val scope: CoroutineScope = CoroutineScope(SupervisorJob() + Dispatchers.Default),
    private val activeSurface: (() -> Surface?)? = null,''')
    edit(service, '                useSharedMemoryAudio = false,', '''                useSharedMemoryAudio = false,
                activeSurface = { ManagedSession.surface.value?.surface },''')
    from display import apply as display
    display(core, component, edit)
