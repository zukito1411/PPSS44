// SPDX-License-Identifier: GPL-2.0-or-later
package space.co.ppss44;

/** Resolve the active PS4 driver for the standalone ARM64/FEX host. */
public final class BootPlan {
    private BootPlan() {}

    public static String driver(String id, Boolean linux) {
        // The phone's Vulkan loader is an Android library. The glibc process
        // uses the shipped Vortek transport to reach it across the ABI boundary.
        if ("system".equals(id) || "system-vortek".equals(id)) return "system-vortek";
        if (linux == null) throw new IllegalStateException("Selected graphics driver is not installed");
        if (!linux) {
            if (!id.matches("turnip-[0-9a-f]{16}")) throw new IllegalArgumentException("Unsupported Android driver");
            return "system-vortek"; // Vulkan runs on Android with the selected library, never inside glibc.
        }
        return id;
    }
}
