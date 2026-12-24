import space.co.ppss44.PowerPlan;
import org.json.JSONObject;
import java.util.Map;

public class PowerPlanTest {
    static void check(boolean ok) { if (!ok) throw new AssertionError(); }
    public static void main(String[] args) throws Exception {
        PowerPlan initial = new PowerPlan(new JSONObject(),11233,4994,false,false);
        check(initial.mode.equals("optimized") && initial.allCpu && !initial.moreRam && !initial.extraFrames);
        int total = 0;
        for(String mode : new String[]{"balanced","optimized","performance"})
        for(String gpu : new String[]{"auto","adreno","mali","off"})
        for(int bits = 0; bits < 64; ++bits) {
            boolean cpu = (bits&1)!=0, queue = (bits&2)!=0, ram = (bits&4)!=0;
            boolean hot = (bits&8)!=0, low = (bits&16)!=0, small=(bits&32)!=0;
            JSONObject choices = new JSONObject().put("mode",mode).put("family",gpu)
                .put("cpu",cpu).put("gpu",queue).put("ram",ram);
            PowerPlan plan = new PowerPlan(choices,small?4096:11233,4994,low,hot);
            Map<String,String> env = plan.environment(false, "glibc.pthread.rseq=0");
            check(env.get("PPSS44_CPU").equals(cpu&&!hot?"all":"balanced"));
            check(env.get("PPSS44_GPU_FAMILY").equals(gpu));
            check(plan.environment(true,null).get("PPSS44_GPU_FAMILY").equals("off"));
            check(env.get("PPSS44_GPU_QUEUE").equals(queue&&!hot&&!low?"1":"0"));
            check(env.get("GLIBC_TUNABLES").startsWith("glibc.pthread.rseq=0:"));
            check(env.get("GLIBC_TUNABLES").contains("arena_max=8") == (ram&&!hot&&!low&&!small));
            check(new PowerPlan(plan.preferences(),11233,4994,false,false).moreRam==ram);
            check(plan.status().getString("mode").equals(mode));
            ++total;
        }
        for(String input : new String[]{"{\"mode\":\"invalid\"}","{\"family\":\"turnip\"}","{\"cpu\":1}"}) {
            try { new PowerPlan(new JSONObject(input),8192,4096,false,false);throw new AssertionError(); }
            catch (IllegalArgumentException expected) {}
        }
        check(!new PowerPlan(new JSONObject(),8192,3000,false,false).boostAvailable);
        check(new PowerPlan(new JSONObject(),8192,1000,false,false).tight);
        System.out.println("PASS: " + total + " launch plans, memory and heat guards, timing overrides");
    }
}
