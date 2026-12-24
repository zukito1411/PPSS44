// SPDX-License-Identifier: GPL-2.0-or-later
package space.co.ppss44;

/** Resolve the active PS4 driver for the standalone ARM64/FEX host. */
public final class BootPlan {
    private BootPlan() {}

    public static final String GEN8_NAME = "turnip-gen8-EMULATOR.zip";
    public static final String GEN8_SHA = "77f4435ceb1944c3bceacfbc9949f1c7b3d9b51cac3c6ef238bc8f8aa0bbf03e";
    public static final String GEN8_ID = "turnip-" + GEN8_SHA.substring(0, 16);

    /** A second attempt is safe only after the first process and its display have closed. */
    public static boolean retryDirect(boolean androidTurnip, Integer exit, int frames,
                                      boolean contentError, boolean stopped, boolean retried) {
        return androidTurnip && Integer.valueOf(133).equals(exit) && frames == 0
                && !contentError && !stopped && !retried;
    }

    public static String host(String mode, String id, Boolean linux, int sdk, long pageBytes) {
        boolean phone = "system".equals(id) || "system-vortek".equals(id);
        if (!phone && linux == null) return "missing";
        if ("glibc".equals(mode)) return "glibc";
        if (Boolean.TRUE.equals(linux)) return "native".equals(mode) ? "wrong-driver" : "glibc";
        if (sdk < 33 || pageBytes != 4096L) return "native".equals(mode) ? "unsupported" : "glibc";
        if ("native".equals(mode) || !phone) return "native";
        return "glibc";
    }

    // SDL adds argv[0]. The Gen4 host owns the native window and uses its own FEX profile.
    public static String[] androidArguments(String root, String user, int width, int height,
                                            String directory, String library) {
        if (!root.startsWith("/") || !user.startsWith("/") || root.equals(user) ||
            user.startsWith(root + "/") || directory.isEmpty() != library.isEmpty())
            throw new IllegalArgumentException("Invalid Android game paths");
        if (!directory.isEmpty() && (!directory.startsWith("/") ||
                !library.matches("(?:lib)?vulkan[._-][A-Za-z0-9._-]+[.]so")))
            throw new IllegalArgumentException("Invalid Android driver path");
        if (width < 320 || width > 7680 || height < 240 || height > 4320) {
            width = 1280;
            height = 720;
        }
        return new String[]{root, user, Integer.toString(width), Integer.toString(height),
                "0", "0", "known-system", directory, library,
                directory.isEmpty() ? "system" : "adrenotools"};
    }

    public static String lastStage(String output) {
        if (output.contains("BACHATA_SWAPCHAIN_READY")) return "after setting up the screen";
        if (output.contains("BACHATA_SWAPCHAIN_FORMAT_ENTER")) return "while preparing the picture";
        if (output.contains("BACHATA_SURFACE_ENTER")) return "while opening the game screen";
        if (output.contains("BACHATA_INSTANCE_DEVICE_READY")) return "after opening the graphics driver";
        return "during startup";
    }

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
