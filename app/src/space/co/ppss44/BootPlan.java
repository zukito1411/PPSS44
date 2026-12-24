// SPDX-License-Identifier: GPL-2.0-or-later
package space.co.ppss44;

/** The driver determines the host. No title or SoC may replace a saved selection. */
public final class BootPlan {
    private BootPlan() {}

    public static boolean useNative(String id, Boolean androidAbi) {
        if ("system".equals(id)) return true;
        if ("system-vortek".equals(id)) return false;
        if (androidAbi == null) throw new IllegalStateException("Selected graphics driver is not installed");
        if (id.startsWith("panvk-") && androidAbi)
            throw new IllegalArgumentException("PanVK V4 requires the glibc host");
        return androidAbi;
    }
}
