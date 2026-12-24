// SPDX-License-Identifier: GPL-2.0-only
// PPSS44's Android host. This Java package is the JNI contract exported by Gen4.
package it.gssoft.lumenemu.spike;

import android.app.AlertDialog;
import android.app.Application;
import android.os.Bundle;
import android.os.Process;
import android.text.InputFilter;
import android.view.WindowManager;
import android.widget.EditText;
import org.libsdlgen4.app.SDLActivity;

public abstract class RuntimeActivity extends SDLActivity {
    private native void nativeAttachRuntimeUi();
    private native void nativeDetachRuntimeUi();
    private native boolean nativeRequestExit();
    private native void nativeVirtualButton(int button, boolean down);
    private native void nativeVirtualAxis(int axis, int value);
    private native void nativeResetVirtualController();
    private native long nativeGetPresentedFrameCount();
    private native boolean nativeImeDialogAccept(long generation, String value, int cursor);
    private native void nativeImeDialogCancel(long generation);

    protected abstract void installPad();
    protected abstract void updatePad(boolean ready, boolean attached);
    private boolean ready, attached, listening;
    private volatile boolean closing;
    private AlertDialog keyboard, menu;
    private long buttons;
    private final int[] axes = {128,128,128,128,0,0};
    // D-pad, shoulders, triangle/circle/cross/square, L3/R3, Options, touchpad.
    private static final int[] MASK = {16,32,64,128,1024,2048,4096,8192,16384,32768,2,4,8,1048576};

    @Override protected String[] getLibraries() { return new String[]{"lumen_android_documents","lumen_android_gen4"}; }
    @Override protected String getMainFunction() { return "LumenAndroidGen4MainV1"; }
    @Override protected String[] getArguments() { return getIntent().getStringArrayExtra("args"); }

    @Override protected void onCreate(Bundle saved) {
        super.onCreate(saved);
        if (mBrokenLibraries || isFinishing()) return;
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        installPad();
        listening = true;
        nativeAttachRuntimeUi();
    }

    @Override protected void main() {
        String[] arguments = getArguments();
        if (arguments == null || arguments.length != 10) return;
        int code = nativeRunMain(getMainSharedObject(), getMainFunction(), arguments);
        setResult(closing || (code == 0 && nativeGetPresentedFrameCount() > 0) ? RESULT_OK : RESULT_CANCELED);
    }

    public final void onNativeRuntimeInputReady(boolean value) {
        runOnUiThread(() -> { if (listening) { ready = value; updatePad(ready, attached); } });
    }
    public final void onNativeControllerState(boolean connected, boolean notify) {
        runOnUiThread(() -> {
            if (!listening) return;
            attached = connected;
            resetPad();
            updatePad(ready, attached);
        });
    }
    public final void onNativeRuntimeProgress(int permille, String message) {
        if (permille >= 0 && permille <= 1000) android.util.Log.d("PPSS44", "Gen4 startup " + permille);
    }

    private void resetPad() {
        buttons = 0;
        for (int i=0; i<6; i++) axes[i] = i < 4 ? 128 : 0;
        if (listening) nativeResetVirtualController();
    }
    protected final void input(long mask, int[] values) {
        if (!listening || !ready || attached || closing || values.length != 6) return;
        long changed = buttons ^ mask;
        buttons = mask;
        if ((changed & mask & 65536) != 0) { showGameMenu(); return; }
        for (int i=0; i<MASK.length; i++)
            if ((changed & MASK[i]) != 0) nativeVirtualButton(i, (mask & MASK[i]) != 0);
        for (int i=0; i<6; i++) if (values[i] != axes[i]) {
            axes[i] = values[i];
            nativeVirtualAxis(i, values[i]);
        }
    }
    protected final void showGameMenu() {
        if (closing || !listening || isFinishing() || (menu != null && menu.isShowing())) return;
        resetPad();
        menu = new AlertDialog.Builder(this).setTitle("PPSS44")
            .setMessage("Native Bionic  ·  " + getIntent().getStringExtra("driver") +
                "\nSave in the game before you close it.")
            .setNegativeButton("Continue", null).setPositiveButton("Close game", (d,w) -> {
                closing = true;
                setResult(RESULT_OK);
                nativeRequestExit();
                getWindow().getDecorView().postDelayed(() -> { if (!isFinishing()) finish(); }, 4000);
            }).show();
    }
    @Override public void onBackPressed() { showGameMenu(); }

    public final void onNativeImeDialog(long token, String text, String title, String hint,
                                        int cursor, int limit, int type, int options, int enter) {
        runOnUiThread(() -> {
            if (!listening || isFinishing()) return;
            if (keyboard != null) keyboard.dismiss();
            if (token == 0 || limit <= 0) return;
            EditText field = new EditText(this);
            field.setSingleLine();
            field.setHint(hint);
            field.setFilters(new InputFilter[]{new InputFilter.LengthFilter(limit)});
            field.setText(text);
            field.setSelection(Math.max(0, Math.min(cursor, field.length())));
            keyboard = new AlertDialog.Builder(this).setTitle(title).setView(field)
                .setPositiveButton("OK", (d,w) -> nativeImeDialogAccept(token, field.getText().toString(),
                    Math.max(0,field.getSelectionStart())))
                .setNegativeButton("Cancel", (d,w) -> nativeImeDialogCancel(token))
                .setOnCancelListener(d -> nativeImeDialogCancel(token)).show();
            field.requestFocus();
        });
    }

    @Override protected void onPause() { resetPad(); super.onPause(); }
    @Override protected void onDestroy() {
        if (keyboard != null) keyboard.dismiss();
        if (menu != null) menu.dismiss();
        if (listening) {
            listening = false;
            nativeDetachRuntimeUi();
        }
        super.onDestroy();
        // FEX and the GPU loader have process lifetime. Only retire the separate game process.
        if (isFinishing() && Application.getProcessName().equals(getPackageName()+":native_ps4"))
            Process.killProcess(Process.myPid());
    }
}
