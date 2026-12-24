// SPDX-License-Identifier: GPL-2.0-or-later
// Compile-only signatures for the pinned v0.2.8 Compose home destination.
// Never include these classes in the APK. The primary DEX supplies them.
import android.app.Activity;
import android.content.Context;
import java.io.File;
import java.util.List;

interface d61 { Object l(Object argument); }
interface s51 { Object a(); }
interface b32 {}
class cy0 implements b32 {}
class vl3 { static cy0 c; }                         // Modifier.fillMaxSize()
class v91 {}                                       // Composer
class ka4 { static ka4 a; }                        // Unit
interface ip3 { Object getValue(); }
interface o52 extends ip3 {}
interface jp3 {}
class az2 implements jp3 {}
class lq2 { static native o52 q(jp3 flow, v91 composer); }
class fy2 { static native void b(d61 factory, b32 size, d61 update, v91 composer, int flags, int defaults); }
class e82 {
    Activity d;
    static native void c(e82 controller, String route);
}
class zv1 { az2 c; }                               // Dashboard games flow
class ut3 { native void g(id0 game); }              // Same launch action as Home
class b91 { static b91 g; }                        // Direct folder
class c81 { static c81 g; }                        // PS5
class id0 {
    String a, b;                                   // Game ID and display name
    boolean i;                                     // Installed
    b91 z;
    c81 B;
}
class b71 { static native File b(Context context, id0 game, List<String> paths); }
