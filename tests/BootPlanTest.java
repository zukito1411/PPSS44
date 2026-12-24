import space.co.ppss44.BootPlan;

public class BootPlanTest {
    private static void check(boolean ok) { if (!ok) throw new AssertionError(); }
    public static void main(String[] args) {
        check(BootPlan.useNative("system", null));
        check(!BootPlan.useNative("system-vortek", null));
        check(BootPlan.useNative("turnip-7de273e2f306beaa", true));
        check(!BootPlan.useNative("turnip-5144c05fc8f724cd", false));
        check(!BootPlan.useNative("turnip-77f4435ceb1944c3", false));
        check(!BootPlan.useNative("panvk-ee6e4804ce5c8d29", false));
        try {
            BootPlan.useNative("turnip-0000000000000000", null);
            throw new AssertionError("A missing selection must never silently switch driver");
        } catch (IllegalStateException expected) { check(expected.getMessage().contains("not installed")); }
        System.out.println("PASS: system, Vortek, Bionic, glibc, PanVK and missing drivers");
    }
}
