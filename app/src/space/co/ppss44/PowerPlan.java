// SPDX-License-Identifier: GPL-2.0-or-later
package space.co.ppss44;

import java.util.LinkedHashMap;
import java.util.Map;
import org.json.JSONException;
import org.json.JSONObject;

/** User choices are separate from this launch's heat and memory limits. */
public final class PowerPlan {
    public final String mode, family;
    public final boolean allCpu, extraFrames, moreRam;
    public final boolean hot, tight, boostAvailable;
    public final long availableMiB;

    public PowerPlan(JSONObject input, long total, long available, boolean low, boolean severe)
            throws JSONException {
        mode = input.has("mode") ? input.getString("mode") : "optimized";
        family = input.has("family") ? input.getString("family") : "auto";
        if (!mode.matches("balanced|optimized|performance") ||
            !family.matches("auto|adreno|mali|off")) throw new IllegalArgumentException("Unknown profile");
        boolean fast = mode.equals("performance");
        allCpu = option(input, "cpu", !mode.equals("balanced"));
        extraFrames = option(input, "gpu", fast);
        moreRam = option(input, "ram", fast);
        hot = severe;
        availableMiB = Math.max(0, available);
        tight = low || availableMiB < 2048;
        boostAvailable = !hot && !tight && total >= 7680 && availableMiB >= 3072;
    }

    private static boolean option(JSONObject obj, String name, boolean fallback) throws JSONException {
        if (!obj.has(name)) return fallback;
        Object value = obj.get(name);
        if (!(value instanceof Boolean)) throw new IllegalArgumentException("Expected a switch");
        return (Boolean)value;
    }

    public JSONObject preferences() throws JSONException {
        return new JSONObject().put("mode", mode).put("family", family)
            .put("cpu", allCpu).put("gpu", extraFrames).put("ram", moreRam);
    }

    public JSONObject status() throws JSONException {
        return preferences().put("hot", hot).put("tight", tight)
            .put("free", availableMiB).put("boostAvailable", boostAvailable);
    }

    public Map<String,String> environment(boolean timingOverride, String tunables) {
        Map<String,String> env = new LinkedHashMap<>();
        env.put("PPSS44_CPU", allCpu && !hot ? "all" : "balanced");
        env.put("PPSS44_GPU_QUEUE", extraFrames && !hot && !tight ? "1" : "0");
        env.put("PPSS44_GPU_FAMILY", timingOverride ? "off" : family);
        boolean roomy = moreRam && boostAvailable;
        boolean light = hot || tight || mode.equals("balanced");
        // Only the AArch64 host allocator is tuned. Leave the guest memory layout untouched.
        String base = tunables == null || tunables.isEmpty() ? "glibc.pthread.rseq=0" : tunables;
        env.put("GLIBC_TUNABLES", base + ":glibc.malloc.arena_max=" + (roomy ? 8 : light ? 2 : 4)
            + ":glibc.malloc.top_pad=" + (roomy ? 1048576 : 131072)
            + ":glibc.malloc.tcache_count=" + (roomy ? 16 : light ? 4 : 7));
        // On-disk cache, respected by Mesa drivers. This is separate from the RAM switch.
        env.put("MESA_SHADER_CACHE_MAX_SIZE", light ? "256M" : mode.equals("performance") ? "1G" : "512M");
        return env;
    }
}
