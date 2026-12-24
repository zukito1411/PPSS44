// SPDX-License-Identifier: GPL-2.0-or-later
#include <adrenotools/driver.h>
#include <dlfcn.h>
#include <vulkan/vulkan_core.h>
#include <cstring>

// The system and selected paths share one server-owned loader per session.
void* ppss44_open_loader(const char* native_dir, const char* directory, const char* library) {
    if (!*library && !*directory && !*native_dir)
        return dlopen("libvulkan.so", RTLD_NOW | RTLD_LOCAL);
    if (!*native_dir || !*directory || !*library || std::strchr(library, '/')) return nullptr;
    return adrenotools_open_libvulkan(RTLD_NOW | RTLD_LOCAL, ADRENOTOOLS_DRIVER_CUSTOM,
                                     nullptr, native_dir, directory, library, nullptr, nullptr);
}

// The Android loader may fall back to the phone driver. Confirm that it exposed Turnip.
bool ppss44_has_turnip(void* loader, void* raw_instance) {
    auto instance = static_cast<VkInstance>(raw_instance);
    if (!loader || !instance) return false;
    auto get = reinterpret_cast<PFN_vkGetInstanceProcAddr>(dlsym(loader, "vkGetInstanceProcAddr"));
    if (!get) return false;
    auto devices = reinterpret_cast<PFN_vkEnumeratePhysicalDevices>(get(instance, "vkEnumeratePhysicalDevices"));
    auto properties = reinterpret_cast<PFN_vkGetPhysicalDeviceProperties2>(get(instance, "vkGetPhysicalDeviceProperties2"));
    if (!devices || !properties) return false;
    VkPhysicalDevice device = VK_NULL_HANDLE;
    uint32_t count = 1;
    auto result = devices(instance, &count, &device);
    if ((result != VK_SUCCESS && result != VK_INCOMPLETE) || !count || !device) return false;
    VkPhysicalDeviceDriverProperties driver{};
    driver.sType = VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_DRIVER_PROPERTIES;
    VkPhysicalDeviceProperties2 info{};
    info.sType = VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_PROPERTIES_2;
    info.pNext = &driver;
    properties(device, &info);
    return driver.driverID == VK_DRIVER_ID_MESA_TURNIP;
}
