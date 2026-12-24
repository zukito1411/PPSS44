// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include <algorithm>
#include <array>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <sched.h>
#include <string_view>

namespace PPSS44 {
inline std::string_view Env(const char* key) {
    const char* text = std::getenv(key);
    return text ? text : "";
}

// Query the actual device exposed by Vulkan, including when it uses the system bridge.
inline std::string_view Timing(unsigned vendor, std::string_view policy,
                               std::string_view requested) {
    if (vendor == 0x5143 && (policy == "auto" || policy == "adreno")) return "Mailbox";
    if (vendor == 0x13B5 && (policy == "auto" || policy == "mali")) return "Fifo";
    return requested;
}

inline unsigned ImageCount(unsigned minimum, unsigned maximum, bool extra) {
    const auto count = minimum + (extra ? 2u : 1u);
    return maximum ? std::min(count, maximum) : count;
}

inline unsigned ReadCapacity(int cpu, const char* property) {
    char path[128];
    std::snprintf(path, sizeof(path), "/sys/devices/system/cpu/cpu%d/%s", cpu, property);
    unsigned value = 0;
    if (auto* file = std::fopen(path, "r")) {
        if (std::fscanf(file, "%u", &value) != 1) value = 0;
        std::fclose(file);
    }
    return value;
}

struct Core { int id; unsigned rank; };

inline int Budget(int count) {
    return count <= 4 ? count : std::max(4, (count * 3 + 3) / 4);
}

// Called once in the child before the engine creates threads. Never expand Android's cpuset.
inline void Start() {
    const bool all = Env("PPSS44_CPU") != "balanced";
    cpu_set_t allowed;
    std::fprintf(stderr, "PPSS44/handheld-v1 cpu=%s gpu=%s\n",
        all ? "all" : "balanced", Env("PPSS44_GPU_QUEUE") == "1" ? "extra" : "standard");
    if (all || sched_getaffinity(0, sizeof(allowed), &allowed) != 0) return;
    std::array<Core, CPU_SETSIZE> cores{};
    int n = 0;
    for (int cpu = 0; cpu < CPU_SETSIZE; ++cpu) {
        if (CPU_ISSET(cpu, &allowed)) cores[n++] = {cpu, 0};
    }
    if (Budget(n) >= n) return;
    bool complete = false;
    for (const auto property : {"cpu_capacity", "cpufreq/cpuinfo_max_freq"}) {
        complete = true;
        for (int i = 0; i < n; ++i) {
            cores[i].rank = ReadCapacity(cores[i].id, property);
            complete &= cores[i].rank > 0;
        }
        if (complete) break;
    }
    if (!complete) {
        std::fprintf(stderr, "PPSS44 CPU capacities unavailable, keeping Android scheduling\n");
        return;
    }
    std::stable_sort(cores.begin(), cores.begin()+n,
                     [](Core a, Core b) { return a.rank > b.rank; });
    cpu_set_t limited;
    CPU_ZERO(&limited);
    for (int i = 0; i < Budget(n); ++i) CPU_SET(cores[i].id, &limited);
    if (sched_setaffinity(0, sizeof(limited), &limited) != 0)
        std::fprintf(stderr, "PPSS44 CPU limit unavailable, keeping Android scheduling\n");
    else
        std::fprintf(stderr, "PPSS44 using %d of %d allowed cores\n", Budget(n), n);
}
} // namespace PPSS44
