"""Present Vulkan and X11 frames through a readable, tightly packed game image."""
from pathlib import Path


def apply(core, component, edit):
    renderer = component("WinlatorEmbeddedXServer")
    source = renderer.read_text()
    before = source[source.index("private class SurfaceWindowRenderer("):]
    edit(renderer, before, Path(__file__).with_name("SurfaceWindowRenderer.kt.inc").read_text())
    x = core / "java/com/winlator/xserver"
    bridge = core / "java/com/bachatas4/android/runtime/vortek/VortekWindowBridge.java"
    present = x / "extensions/PresentExtension.java"
    dri = x / "extensions/DRI3Extension.java"
    # Setting a GPUImage replaces Drawable.data with the image's current CPU mapping.
    # Never reuse a mapping after unlock. Keep a separate tightly packed snapshot.
    edit(bridge, '''                ensureCpuBuffer(drawable);
                drawable.setTexture(gpuImage);''', '''                synchronized (drawable.renderLock) {
                    drawable.setTexture(gpuImage);
                    ensureCpuBuffer(drawable);
                }''')
    edit(bridge, "    private static ByteBuffer ensureCpuBuffer(Drawable drawable) {", '''
    // DRI3 may send a Present notification without a pixmap after exporting its window buffer.
    public static void snapshotExportedBuffer(Drawable drawable) {
        synchronized (drawable.renderLock) {
            if (!(drawable.getTexture() instanceof GPUImage)) return;
            GPUImage gpu = (GPUImage)drawable.getTexture();
            if (gpu.isLocked() || gpu.getHardwareBufferPtr() == 0) return;
            ByteBuffer dst = ensureCpuBuffer(drawable);
            int result = nativeCopyAhbToBuffer(gpu.getHardwareBufferPtr(), dst, drawable.width, drawable.height);
            if (result != 0) Log.w(TAG, "Android buffer copy failed " + result);
        }
    }

    private static ByteBuffer ensureCpuBuffer(Drawable drawable) {''')
    edit(x / "Drawable.java", "return texture instanceof GPUImage ? ((GPUImage)texture).getStride() : width;",
         """return texture instanceof GPUImage && ((GPUImage)texture).getVirtualData() == data
            ? ((GPUImage)texture).getStride() : width;""")
    # Ordinary X11 pixmaps already have CPU storage. Allocate an AHB only if exported via DRI3.
    edit(present, """        Drawable content = window.getContent();
        final Texture texture = content.getTexture();

        if (!(texture instanceof GPUImage)) {
            texture.destroy();
            content.setTexture(new GPUImage(content));
        }

""", "")
    edit(present, "            else content.forceUpdate();", """            else {
                com.bachatas4.android.runtime.vortek.VortekWindowBridge.snapshotExportedBuffer(content);
                content.forceUpdate();
            }""")
    edit(dri, """            texture.destroy();
            content.setTexture(new GPUImage(content, false));""", """            GPUImage exported = new GPUImage(content, true);
            if (exported.getHardwareBufferPtr() == 0) throw new BadAlloc();
            exported.releaseCpuLock();
            synchronized (content.renderLock) {
                if (texture != null) texture.destroy();
                content.setTexture(exported);
                content.setData(ByteBuffer.allocateDirect(content.width * content.height * 4));
            }""")
    gpu = core / "cpp/winlator/src/gpu_image.c"
    edit(gpu, """    void *virtualAddr;
    AHardwareBuffer_lock(hardwareBuffer,
                         AHARDWAREBUFFER_USAGE_CPU_READ_OFTEN | AHARDWAREBUFFER_USAGE_CPU_WRITE_OFTEN,
                         -1, NULL, &virtualAddr);""", """    void *virtualAddr = NULL;
    if (AHardwareBuffer_lock(hardwareBuffer,
                         AHARDWAREBUFFER_USAGE_CPU_READ_OFTEN | AHARDWAREBUFFER_USAGE_CPU_WRITE_OFTEN,
                         -1, NULL, &virtualAddr) != 0 || !virtualAddr) return NULL;""")
    edit(core / "java/com/winlator/renderer/GPUImage.java", "            locked = true;",
         "            locked = virtualData != null;")
    ahb = core / "cpp/vortek/bachata_ahb_present.c"
    edit(ahb, "        /* Still copy the min region. */", "        return -4;")
    edit(ahb, "    if ((size_t)dstBytes < need) {", "    if (stridePx < width || (size_t)dstBytes < need) {")
