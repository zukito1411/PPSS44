// SPDX-License-Identifier: GPL-2.0-or-later
package space.co.ppss44;

import android.graphics.Canvas;
import android.graphics.LinearGradient;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.RadialGradient;
import android.graphics.Shader;

/** PPSS44's 1600 x 760 home artwork, behind the dashboard's own tiles and particles. */
public final class Wave {
    private static final Shader.TileMode CLAMP = Shader.TileMode.CLAMP;
    private static final Paint paint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private static final Path crest = new Path();
    private static final Path ribbon = new Path();
    private static final Path lines = new Path();
    private static final Shader sky = new LinearGradient(0, 0, 105, 760,
        new int[]{0x8a033692, 0x9f0155c6, 0x99082a8e, 0xa0031a64},
        new float[]{0f, .46f, .75f, 1f}, CLAMP);
    private static final Shader light = new RadialGradient(1312, 342, 745, 0x70118cff, 0x00118cff, CLAMP);
    private static final Shader ice = new LinearGradient(0, 304, 1392, 684,
        new int[]{0x8540ecff, 0x3441abff, 0x6885eaff, 0x07559eff},
        new float[]{0f, .46f, .73f, 1f}, CLAMP);

    static {
        crest.moveTo(-200, 321);
        crest.cubicTo(400, -8, 689, 1040, 1810, 142);
        ribbon.set(crest);
        ribbon.cubicTo(665, 1146, 520, 0, -200, 306);
        ribbon.close();
        for (int i = 0; i < 20; i++) {
            lines.moveTo(-200, 317 - i * 2);
            lines.cubicTo(400, -8 - i * 3, 689, 1040 + i * 5, 1810, 142 - i * 10);
        }
    }

    // Called on the existing Compose draw pass. Reuse its size and time, with no
    // activity, frame timer, bitmap allocation, input handler or emulator state.
    public static void draw(Canvas canvas, long size, float seconds) {
        float width = Float.intBitsToFloat((int)(size >>> 32));
        float height = Float.intBitsToFloat((int)size);
        if (!(width > 0 && height > 0)) return;
        int layer = canvas.save();
        try {
            canvas.scale(width / 1600f, height / 760f);
            paint.setStyle(Paint.Style.FILL);
            paint.setColor(0xffffffff);
            paint.setShader(sky);
            canvas.drawRect(0, 0, 1600, 760, paint);
            paint.setShader(light);
            canvas.drawRect(0, 0, 1600, 760, paint);
            canvas.translate(0, 12f * (float)Math.sin(seconds * .34));
            paint.setShader(ice);
            canvas.drawPath(ribbon, paint);
            paint.setShader(null);
            paint.setStyle(Paint.Style.STROKE);
            paint.setColor(0x3591ecff);
            paint.setStrokeWidth(.83f);
            canvas.drawPath(lines, paint);
            paint.setColor(0xbd69e5ff);
            paint.setStrokeWidth(1.35f);
            canvas.drawPath(crest, paint);
        } finally {
            canvas.restoreToCount(layer);
        }
    }
}
