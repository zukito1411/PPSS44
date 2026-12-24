// SPDX-License-Identifier: GPL-2.0-or-later
package space.co.ppss44;

import android.app.ActivityManager;
import android.content.Context;
import android.content.SharedPreferences;
import android.os.Build;
import android.os.PowerManager;
import org.json.JSONException;
import org.json.JSONObject;

public final class PhoneTuning {
    private PhoneTuning() {}

    private static SharedPreferences store(Context c) {
        return c.getSharedPreferences("ppss44_power", Context.MODE_PRIVATE);
    }

    private static PowerPlan resolve(Context c, JSONObject obj) throws JSONException {
        ActivityManager.MemoryInfo info = new ActivityManager.MemoryInfo();
        c.getSystemService(ActivityManager.class).getMemoryInfo(info);
        int heat = c.getSystemService(PowerManager.class).getCurrentThermalStatus();
        return new PowerPlan(obj, info.totalMem >> 20, info.availMem >> 20, info.lowMemory,
            heat >= PowerManager.THERMAL_STATUS_SEVERE);
    }

    public static PowerPlan load(Context c) {
        try {
            return resolve(c, new JSONObject(store(c).getString("global", "{}")));
        } catch (JSONException | IllegalArgumentException invalid) {
            try {
                return resolve(c, new JSONObject());
            } catch (JSONException impossible) {
                throw new IllegalStateException(impossible);
            }
        }
    }

    public static String describe(Context c) throws JSONException {
        String model = Build.SOC_MODEL;
        if (model == null || model.isEmpty() || model.equalsIgnoreCase("unknown")) model = Build.MODEL;
        return load(c).status().put("model", model).toString();
    }

    public static void save(Context c, String text) throws JSONException {
        if (text.length() > 512) throw new IllegalArgumentException("Power profile too large");
        PowerPlan result = resolve(c, new JSONObject(text));
        store(c).edit().putString("global", result.preferences().toString()).apply();
    }
}
