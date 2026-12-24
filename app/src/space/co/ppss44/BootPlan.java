// SPDX-License-Identifier: GPL-2.0-or-later
package space.co.ppss44;

import java.util.Locale;

/** Narrow recovery policy. No engine switch during gameplay or after a user stop. */
public final class BootPlan {
    private BootPlan() {}
    public static final String OLD = "turnip-5144c05fc8f724cd";
    public static final String GEN8_SHA = "77f4435ceb1944c3bceacfbc9949f1c7b3d9b51cac3c6ef238bc8f8aa0bbf03e";
    public static final String UPDATE = "turnip-" + GEN8_SHA.substring(0,16);

    public static boolean useGen8(String game, String chip, String driver) {
        if (!"CUSA15000".equals(game)) return false;
        String model = chip.toUpperCase(Locale.ROOT).replace(" ","");
        boolean supported = model.contains("SM8735") || model.contains("8SGEN4");
        return OLD.equals(driver) || UPDATE.equals(driver) || (supported && "system".equals(driver));
    }

    public static final String V41_SHA = "7de273e2f306beaa3134d64e922f15ddd0a4a841a062e81b1d8a4877b4ae6906";
    public static final String V41 = "turnip-" + V41_SHA.substring(0,16);

    public static String choose(String game, String chip, String selected, boolean second, boolean wasNative) {
        if (second) return wasNative ? UPDATE : V41;
        return useGen8(game,chip,selected) ? V41 : selected;
    }

    public static boolean useNative(String id, boolean androidDriver) {
        return "system".equals(id) || (id.startsWith("turnip-") && androidDriver);
    }

    public static boolean retry(String game, int exit, boolean displayed, boolean stopped,
                                boolean second, boolean eligible, boolean invalidContent) {
        if (!"CUSA15000".equals(game) || displayed || stopped || second || !eligible || invalidContent)
            return false;
        // Don't fight an OS low-memory kill, a normal exit, or a user stop.
        return exit > 0 && exit != 137 && exit != 143;
    }
}
