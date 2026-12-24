import space.co.ppss44.BootPlan;

public class BootPlanTest {
    private static void check(boolean ok) { if (!ok) throw new AssertionError(); }
    public static void main(String[] args) {
        for (String id : new String[]{"system", "system-vortek"})
            check("system-vortek".equals(BootPlan.driver(id, null)));
        for (String id : new String[]{"turnip-5144c05fc8f724cd", "panvk-ee6e4804ce5c8d29"})
            check(id.equals(BootPlan.driver(id, true)));
        try {
            BootPlan.driver("turnip-0000000000000000", null);
            throw new AssertionError("Missing driver selection must be reported");
        } catch (IllegalStateException expected) { check(expected.getMessage().contains("not installed")); }
        check("system-vortek".equals(BootPlan.driver("turnip-7de273e2f306beaa", false)));
        try {
            BootPlan.driver("panvk-0000000000000000", false);
            throw new AssertionError("Unexpected Android PanVK");
        } catch (IllegalArgumentException expected) { check(expected.getMessage().contains("Unsupported")); }
        check(BootPlan.lastStage("unknown private path").equals("during startup"));
        check(BootPlan.lastStage("BACHATA_INSTANCE_DEVICE_READY BACHATA_SURFACE_ENTER").contains("opening the game screen"));
        check(BootPlan.lastStage("BACHATA_SWAPCHAIN_FORMAT_ENTER BACHATA_SWAPCHAIN_READY").contains("after setting up"));
        String v41 = "turnip-7de273e2f306beaa";
        check(BootPlan.host("auto", v41, false, 37, 4096).equals("native"));
        check(BootPlan.host("glibc", v41, false, 37, 4096).equals("glibc"));
        check(BootPlan.host("auto", v41, false, 32, 4096).equals("glibc"));
        check(BootPlan.host("auto", v41, false, 37, 16384).equals("glibc"));
        check(BootPlan.host("native", v41, false, 37, 16384).equals("unsupported"));
        check(BootPlan.host("native", BootPlan.GEN8_ID, true, 37, 4096).equals("wrong-driver"));
        check(BootPlan.host("auto", BootPlan.GEN8_ID, true, 37, 4096).equals("glibc"));
        check(BootPlan.host("native", "system", null, 33, 4096).equals("native"));
        check(BootPlan.host("native", v41, null, 37, 4096).equals("missing"));
        var argsNative = BootPlan.androidArguments("/storage/PS4/CUSA15000", "/files/data", 960, 540,
                "/files/driver", "libvulkan_freedreno.so");
        check(argsNative.length == 10 && argsNative[9].equals("adrenotools") && argsNative[2].equals("960"));
        check(BootPlan.androidArguments("/game","/files",0,0,"","")[9].equals("system"));
        System.out.println("PASS: native Bionic FEX routing, SDL launch arguments and 16 KB guard");
        check(BootPlan.GEN8_ID.equals("turnip-77f4435ceb1944c3"));
        for (int bits = 0; bits < 32; bits++) {
            for (Integer code : new Integer[]{null, 0, 126, 128, 133, 139}) {
                boolean retry = BootPlan.retryDirect((bits & 1) != 0, code, bits & 2,
                        (bits & 4) != 0, (bits & 8) != 0, (bits & 16) != 0);
                check(retry == (bits == 1 && Integer.valueOf(133).equals(code)));
            }
        }
        System.out.println("PASS: 192 startup retry conditions including stop, content errors and later crashes");
        System.out.println("PASS: V41 bridge when GLIBC is selected, Linux direct, system and missing-driver routing");
    }
}
