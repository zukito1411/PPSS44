import space.co.ppss44.BootPlan;

public class BootPlanTest {
    private static void check(boolean ok) { if (!ok) throw new AssertionError(); }
    public static void main(String[] args) {
        String game = "CUSA15000";
        check(BootPlan.useGen8(game,"SM8735-AB","system"));
        check(BootPlan.useGen8(game,"Snapdragon 8s Gen 4","system"));
        check(BootPlan.useGen8(game,"",BootPlan.OLD));
        check(!BootPlan.useGen8(game,"SM8735","turnip-custom"));
        check(!BootPlan.useGen8(game,"SM8735","system-vortek"));
        check(!BootPlan.useGen8(game,"Other","system"));
        check(!BootPlan.useGen8("CUSA18758","SM8735",BootPlan.OLD));
        check(BootPlan.choose(game,"SM8735",BootPlan.OLD,false,false).equals(BootPlan.V41));
        check(BootPlan.choose(game,"",BootPlan.V41,false,false).equals(BootPlan.V41));
        check(BootPlan.choose(game,"SM8735","turnip-custom",false,false).equals("turnip-custom"));
        check(BootPlan.choose(game,"SM8735",BootPlan.V41,true,true).equals(BootPlan.UPDATE));
        check(BootPlan.choose(game,"SM8735","turnip-custom",true,false).equals(BootPlan.V41));
        check(BootPlan.useNative(BootPlan.V41,true));
        check(BootPlan.useNative("turnip-custom",true));
        check(BootPlan.useNative("system",false));
        check(!BootPlan.useNative("system-vortek",false));
        check(!BootPlan.useNative(BootPlan.UPDATE,false));
        int retries = 0;
        for (String id : new String[]{game,"CUSA18758"})
            for (int status : new int[]{-1,0,1,133,137,139,143})
                for (int flags=0;flags<32;flags++) {
                    boolean retry = BootPlan.retry(id,status,(flags&1)!=0,(flags&2)!=0,
                        (flags&4)!=0,(flags&8)!=0,(flags&16)!=0);
                    if (retry) { check(game.equals(id) && (status==1 || status==133 || status==139) && flags==8); retries++; }
                }
        check(retries==3);
        System.out.println("PASS: driver ABI routing, selected imports, V41, GLIBC fallback, 448 recovery combinations");
    }
}
