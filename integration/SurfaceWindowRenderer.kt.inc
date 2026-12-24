private class SurfaceWindowRenderer(
    private val scope: CoroutineScope,
    private val initialSurface: Surface,
    private val xServer: XServer,
    private val activeSurface: (() -> Surface?)?,
) {
    private val paint = Paint(Paint.FILTER_BITMAP_FLAG)
    private val images = java.util.WeakHashMap<com.winlator.xserver.Drawable, Bitmap>()
    private var renderJob: Job? = null
    private var loggedFailure = false

    fun start() {
        check(renderJob == null)
        renderJob = scope.launch {
            // A phone may remove and replace the SurfaceView while emulation continues.
            while (isActive) {
                val target = if (activeSurface == null) initialSurface else activeSurface.invoke()
                if (target != null && target.isValid) {
                    try {
                        renderFrame(target)
                        loggedFailure = false
                    } catch (error: Exception) {
                        if (!loggedFailure) Log.w("SurfaceRenderer", "Waiting for display", error)
                        loggedFailure = true
                    }
                }
                delay(16)
            }
        }
    }

    fun resize(width: Int, height: Int) {
        // The canvas supplies the current size, including after rotation or a surface swap.
        require(width > 0 && height > 0)
    }

    suspend fun stop() {
        renderJob?.cancelAndJoin()
        renderJob = null
        images.clear()
    }

    private fun renderFrame(surface: Surface) {
        val windows = xServer.windowManager.rootWindow.children.toList()
        if (windows.isEmpty()) return
        val canvas = surface.lockHardwareCanvas() ?: return
        try {
            canvas.drawColor(Color.BLACK)
            for (window in windows) {
                if (!window.isRenderable) continue
                val bounds = aspectFitBounds(window.width.toInt(), window.height.toInt(), canvas.width, canvas.height)
                val scale = (bounds.right - bounds.left) / window.width
                val saved = canvas.save()
                try {
                    canvas.translate(bounds.left - window.rootX * scale, bounds.top - window.rootY * scale)
                    canvas.scale(scale, scale)
                    drawWindow(canvas, window)
                } finally {
                    canvas.restoreToCount(saved)
                }
            }
        } finally {
            surface.unlockCanvasAndPost(canvas)
        }
    }

    private fun drawWindow(canvas: Canvas, window: Window) {
        if (!window.isRenderable) return
        window.content?.let { drawable ->
            synchronized(drawable.renderLock) {
                val data = drawable.data?.duplicate()?.apply { clear() }
                val w = drawable.width.toInt()
                val h = drawable.height.toInt()
                if (data != null && w > 0 && h > 0 && data.capacity().toLong() >= w.toLong()*h*4) {
                    val bitmap = images.getOrPut(drawable) {
                        Bitmap.createBitmap(w, h, Bitmap.Config.ARGB_8888).apply {
                            // XRGB swapchains can leave the unused byte zero. The game is opaque.
                            setHasAlpha(false)
                            density = Bitmap.DENSITY_NONE
                        }
                    }
                    bitmap.copyPixelsFromBuffer(data)
                    canvas.drawBitmap(bitmap, window.rootX.toFloat(), window.rootY.toFloat(), paint)
                }
            }
        }
        // Container windows sometimes carry no pixels. Their child may hold the real image.
        window.children.toList().forEach { drawWindow(canvas, it) }
    }
}
