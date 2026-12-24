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
        System.out.println("PASS: V41 via Android, Linux direct, system and missing-driver routing");
    }
}
