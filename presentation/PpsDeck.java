// SPDX-License-Identifier: GPL-2.0-or-later
// In the same package as the release's Compose navigation bindings.
import static android.view.ViewGroup.LayoutParams.MATCH_PARENT;

import android.app.Activity;
import android.content.Context;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.os.Build;
import android.util.Base64;
import android.view.KeyEvent;
import android.view.ViewGroup;
import android.webkit.JavascriptInterface;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.window.OnBackInvokedCallback;
import android.window.OnBackInvokedDispatcher;
import java.io.ByteArrayOutputStream;
import java.io.File;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

/** Replaces only the home destination. Setup, native dialogs, settings and sessions stay in Compose. */
public final class PpsDeck extends WebView {
    private static final String HOME = "file:///android_asset/ppss44/index.html";
    private static final ExecutorService COVERS = Executors.newSingleThreadExecutor();
    private final Map<String, id0> games = new LinkedHashMap<>();
    private e82 nav;
    private ut3 session;
    private s51 addGame;
    private Object previous;
    private boolean started;
    private boolean ready;
    private volatile int revision;
    private Object back;
    private boolean handlingBack;
    private String axisKey;
    private long repeatAt;

    public static boolean available() {
        // A disabled WebView must never block access to the upstream dashboard.
        return WebView.getCurrentWebViewPackage() != null;
    }

    @Override public boolean onGenericMotionEvent(android.view.MotionEvent event) {
        if (!ready || !isFocused() || !hasWindowFocus() ||
            !event.isFromSource(android.view.InputDevice.SOURCE_JOYSTICK)) {
            return super.onGenericMotionEvent(event);
        }
        float x = event.getAxisValue(android.view.MotionEvent.AXIS_X);
        float y = event.getAxisValue(android.view.MotionEvent.AXIS_Y);
        if (Math.max(Math.abs(x), Math.abs(y)) < .5f) {
            axisKey = null;
            return super.onGenericMotionEvent(event);
        }
        String key = Math.abs(x) > Math.abs(y) ? (x > 0 ? "ArrowRight" : "ArrowLeft")
                                               : (y > 0 ? "ArrowDown" : "ArrowUp");
        long now = event.getEventTime();
        boolean first = !key.equals(axisKey);
        if (first || now >= repeatAt) {
            send("key", key);
            axisKey = key;
            repeatAt = now + (first ? 365 : 155);
        }
        return true;
    }

    // The v0.2.8 importer also issues GAME-<uuid> IDs. Keep each ID a single
    // safe navigation segment and resolve actions against the live library.
    private static boolean libraryId(String id) {
        return id != null && !id.equals(".") && !id.equals("..") && id.matches("[A-Za-z0-9._-]+");
    }

    // Same state subscription as the pinned dashboard. Compose owns the view.
    public static void show(e82 nav, zv1 library, ut3 session, s51 picker, v91 composer) {
        ip3 state = lq2.q(library.c, composer);
        List<?> titles = (List<?>) state.getValue();
        d61 create = context -> new PpsDeck((Context) context);
        d61 update = value -> {
            PpsDeck view = (PpsDeck) value;
            view.nav = nav;
            view.session = session;
            view.addGame = picker;
            if (titles != view.previous) {
                view.previous = titles;
                view.games.clear();
                for (Object item : titles) {
                    if (!(item instanceof id0)) continue;
                    id0 game = (id0) item;
                    if (libraryId(game.a)) {
                        view.games.put(game.a, game);
                    }
                }
                view.refresh();
            }
            return ka4.a;
        };
        fy2.b(create, vl3.c, update, composer, 0x30, 0);
    }

    private PpsDeck(Context context) {
        super(context);
        // The Compose holder fills the screen, but the WebView also needs
        // explicit bounds. Its absolutely positioned tiles have no intrinsic height.
        setLayoutParams(new ViewGroup.LayoutParams(MATCH_PARENT, MATCH_PARENT));
        setBackgroundColor(0xff052775);
        setFocusableInTouchMode(true);
        WebSettings settings = getSettings();
        settings.setAllowContentAccess(false);
        settings.setAllowFileAccess(false);
        settings.setBlockNetworkLoads(true);
        settings.setDomStorageEnabled(true);
        settings.setJavaScriptEnabled(true);
        setWebViewClient(new WebViewClient() {
            @Override public boolean shouldOverrideUrlLoading(WebView view, String url) { return true; }
            @Override public void onPageFinished(WebView view, String url) {
                if (!HOME.equals(url)) return;
                ready = true;
                syncViewport();
                refresh();
                requestFocus();
            }
        });
        addJavascriptInterface(new Bridge(), "Deck");
    }

    // Wait for Android to lay out the view before starting the page. Send the
    // measured ratio so CSS can size the deck in vw regardless of pixel density.
    private void syncViewport() {
        int width = getWidth(), height = getHeight();
        if (!isAttachedToWindow() || width <= 0 || height <= 0) return;
        if (!started) {
            started = true;
            loadUrl(HOME);
        } else if (ready) {
            send("viewport", Double.toString((double) height / width));
        }
    }

    @Override protected void onSizeChanged(int width, int height, int oldWidth, int oldHeight) {
        super.onSizeChanged(width, height, oldWidth, oldHeight);
        if (width > 0 && height > 0) post(this::syncViewport);
    }

    private void send(String type, String value) {
        if (ready && isAttachedToWindow()) {
            evaluateJavascript("window.receive(" + JSONObject.quote(type) + "," + JSONObject.quote(value) + ")", null);
        }
    }

    private void controllerStatus() {
        boolean connected = false;
        for (int id : android.view.InputDevice.getDeviceIds()) {
            android.view.InputDevice d = android.view.InputDevice.getDevice(id);
            if (d != null && !d.isVirtual() && d.supportsSource(android.view.InputDevice.SOURCE_GAMEPAD)) {
                connected = true;
                break;
            }
        }
        send("controller", connected ? "connected" : "");
    }

    private void refresh() {
        if (!ready || nav == null || !isAttachedToWindow()) return;
        controllerStatus();
        int batch = ++revision;
        JSONArray list = new JSONArray();
        try {
            for (id0 game : games.values()) {
                list.put(new JSONObject().put("id", game.a).put("title", game.b)
                    .put("installed", game.i).put("linked", game.z == b91.g)
                    .put("platform", game.B == c81.g ? "PS5" : "PS4"));
            }
        } catch (JSONException ex) {
            send("error", "Could not read the game list.");
            return;
        }
        send("synced", list.toString());
        Context app = getContext().getApplicationContext();
        id0[] queue = games.values().toArray(new id0[0]);
        COVERS.execute(() -> {
            for (id0 game : queue) {
                if (revision != batch) return;
                try {
                    // Bachata resolves both imported and SAF-backed covers.
                    File file = b71.b(app, game, Collections.singletonList("sce_sys/icon0.png"));
                    String picture = thumbnail(file);
                    if (picture != null && batch == revision) {
                        String payload = new JSONObject().put("id", game.a).put("art", picture).toString();
                        post(() -> { if (revision == batch) send("cover", payload); });
                    }
                } catch (Exception ignored) {
                    // Missing or inaccessible artwork keeps the initials tile.
                }
            }
        });
    }

    private static String thumbnail(File file) {
        if (file == null || !file.isFile() || file.length() > 32L * 1024 * 1024) return null;
        BitmapFactory.Options opts = new BitmapFactory.Options();
        opts.inJustDecodeBounds = true;
        BitmapFactory.decodeFile(file.getPath(), opts);
        int side = Math.max(opts.outWidth, opts.outHeight);
        if (side < 1 || side > 16384) return null;
        opts.inSampleSize = 1;
        while (side / opts.inSampleSize > 512) opts.inSampleSize *= 2;
        opts.inJustDecodeBounds = false;
        Bitmap bitmap = BitmapFactory.decodeFile(file.getPath(), opts);
        if (bitmap == null) return null;
        try {
            ByteArrayOutputStream bytes = new ByteArrayOutputStream();
            if (!bitmap.compress(Bitmap.CompressFormat.JPEG, 86, bytes)) return null;
            return "data:image/jpeg;base64," + Base64.encodeToString(bytes.toByteArray(), Base64.NO_WRAP);
        } finally {
            bitmap.recycle();
        }
    }

    public final class Bridge {
        @JavascriptInterface public void handleBack(boolean enabled) {
            post(() -> {
                handlingBack = enabled;
                updateBackHandler();
            });
        }

        @JavascriptInterface public void send(String command, String id) {
            if (command == null || id == null || command.length() > 24) return;
            post(() -> {
                if (!isAttachedToWindow() || !ready || nav == null || nav.d == null || !HOME.equals(getUrl())) return;
                if (!id.isEmpty() && !games.containsKey(id)) return;
                try {
                    perform(command, id);
                } catch (RuntimeException ex) {
                    PpsDeck.this.send("error", "Unable to open this option. Check your installation and try again.");
                }
            });
        }
    }

    private void perform(String command, String id) {
        Activity activity = nav.d;
        switch (command) {
            case "add": addGame.a(); return;
            case "settings": case "drivers": case "library": case "downloads":
            case "profile": case "notifications": case "compatibility": case "friends":
                e82.c(nav, command); return;
            case "allPatches": e82.c(nav, "patches"); return;
            case "allTrophies": e82.c(nav, "trophies"); return;
            case "exit": activity.finish(); return;
        }
        id0 game = games.get(id);
        if (game == null) return;
        switch (command) {
            case "gameCompat": e82.c(nav, "compatibility/" + id); break;
            case "play":
                if (game.i) session.g(game);
                else e82.c(nav, "details/" + id);
                break;
            case "gamesettings": case "saves": case "patches": case "details": case "trophies":
                e82.c(nav, command + "/" + id);
                break;
        }
    }

    // Keep Android Back in Compose unless a PPSS44 subpage or sheet is open.
    private void updateBackHandler() {
        if (Build.VERSION.SDK_INT < 33 || !isAttachedToWindow()) return;
        OnBackInvokedDispatcher dispatcher = findOnBackInvokedDispatcher();
        if (dispatcher == null) return;
        if (handlingBack && hasWindowFocus() && isShown()) {
            if (back != null) return;
            OnBackInvokedCallback callback = () -> send("key", "Escape");
            dispatcher.registerOnBackInvokedCallback(OnBackInvokedDispatcher.PRIORITY_OVERLAY, callback);
            back = callback;
        } else {
            clearBackHandler();
        }
    }

    private void clearBackHandler() {
        if (Build.VERSION.SDK_INT >= 33 && back != null) {
            OnBackInvokedDispatcher dispatcher = findOnBackInvokedDispatcher();
            if (dispatcher != null) dispatcher.unregisterOnBackInvokedCallback((OnBackInvokedCallback) back);
            back = null;
        }
    }

    @Override public void onWindowFocusChanged(boolean focused) {
        super.onWindowFocusChanged(focused);
        if (focused) controllerStatus();
        updateBackHandler();
    }

    @Override protected void onAttachedToWindow() {
        super.onAttachedToWindow();
        post(this::syncViewport);
        requestFocus();
        updateBackHandler();
        refresh();
    }

    @Override protected void onDetachedFromWindow() {
        ++revision;
        clearBackHandler();
        super.onDetachedFromWindow();
    }

    // Give only the focused home view the controller. Native menus and gameplay
    // keep their existing key dispatchers when the home destination goes away.
    public static boolean key(Activity activity, KeyEvent event) {
        if (!(activity.getCurrentFocus() instanceof PpsDeck)) return false;
        PpsDeck view = (PpsDeck) activity.getCurrentFocus();
        if (!view.ready || !view.hasWindowFocus() || !view.isShown()) return false;
        if (event.getKeyCode() == KeyEvent.KEYCODE_BACK && !view.handlingBack) return false;
        String name;
        switch (event.getKeyCode()) {
            case KeyEvent.KEYCODE_BUTTON_A: case KeyEvent.KEYCODE_DPAD_CENTER:
            case KeyEvent.KEYCODE_ENTER: name = "Enter"; break;
            case KeyEvent.KEYCODE_BACK: case KeyEvent.KEYCODE_BUTTON_B:
            case KeyEvent.KEYCODE_ESCAPE: name = "Escape"; break;
            case KeyEvent.KEYCODE_BUTTON_L1: name = "PageUp"; break;
            case KeyEvent.KEYCODE_BUTTON_R1: name = "PageDown"; break;
            case KeyEvent.KEYCODE_BUTTON_START: name = "Options"; break;
            case KeyEvent.KEYCODE_DPAD_LEFT: name = "ArrowLeft"; break;
            case KeyEvent.KEYCODE_DPAD_RIGHT: name = "ArrowRight"; break;
            case KeyEvent.KEYCODE_DPAD_UP: name = "ArrowUp"; break;
            case KeyEvent.KEYCODE_DPAD_DOWN: name = "ArrowDown"; break;
            default: return false;
        }
        if (event.getAction() == KeyEvent.ACTION_DOWN && (event.getRepeatCount() == 0 || name.startsWith("Arrow"))) {
            view.send("key", name);
        }
        return true;
    }
}
