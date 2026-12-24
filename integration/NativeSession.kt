// SPDX-License-Identifier: GPL-2.0-or-later
package com.bachatas4.android.runtime.process

import android.app.Service
import android.content.ComponentName
import android.content.Context
import android.content.Intent
import android.content.ServiceConnection
import android.os.*
import android.view.Surface
import java.io.File
import java.util.concurrent.CountDownLatch
import java.util.concurrent.TimeUnit
import java.util.concurrent.atomic.AtomicBoolean

/** JNI interface of the Android ARM64 core. Loaded only in the private game process. */
internal object NativeRuntimeBridge {
    @Volatile var exited: ((Int) -> Unit)? = null
    init { System.loadLibrary("bachata_native_runtime") }
    @JvmStatic external fun run(surface: Surface, ps5: Boolean, args: Array<String>,
                                environment: Array<String>, cwd: String, output: Int): Int
    @JvmStatic external fun stop()
    @JvmStatic fun onNativeExit(code: Int) { exited?.invoke(code) }
}

private const val START_GAME = 1
private const val STOP_GAME = 2
private const val FINISHED = 3
private const val RELEASE = 4

/** Separate process, same app UID and storage grant. No game code is loaded by the launcher. */
class GameService : Service() {
    private val main = Handler(Looper.getMainLooper())
    private val busy = AtomicBoolean()
    private val done = AtomicBoolean()
    private val incoming = Messenger(Handler(Looper.getMainLooper()) { msg ->
        when (msg.what) {
            START_GAME -> if (busy.compareAndSet(false, true)) startGame(msg.data, msg.replyTo)
            STOP_GAME -> requestStop()
            RELEASE -> closeWorker()
        }
        true
    })
    override fun onBind(intent: Intent): IBinder = incoming.binder

    @Suppress("DEPRECATION")
    private fun startGame(data: Bundle, reply: Messenger) {
        fun finish(code: Int) {
            if (!done.compareAndSet(false, true)) return
            runCatching { reply.send(Message.obtain(null, FINISHED, code, 0)) }
            main.postDelayed({ closeWorker() }, 1500L)
        }
        Thread({
            val surface = data.getParcelable<Surface>("window")
            try {
                require(surface != null && surface.isValid)
                val cwd = File(filesDir, "native-runtime").canonicalFile
                require(cwd.isDirectory)
                val output = File(requireNotNull(data.getString("log"))).canonicalFile
                require(output.toPath().startsWith(File(filesDir, "logs").canonicalFile.toPath()))
                val args = requireNotNull(data.getStringArray("arguments"))
                val env = requireNotNull(data.getStringArray("environment"))
                NativeRuntimeBridge.exited = ::finish
                val mode = ParcelFileDescriptor.MODE_CREATE or ParcelFileDescriptor.MODE_TRUNCATE or
                    ParcelFileDescriptor.MODE_WRITE_ONLY
                val result = ParcelFileDescriptor.open(output, mode).use {
                    NativeRuntimeBridge.run(surface, false, args, env, cwd.path, it.fd)
                }
                finish(result)
            } catch (error: Throwable) {
                android.util.Log.e("PPSS44", "Unable to initialize Android engine", error)
                finish(126)
            } finally {
                surface?.release()
            }
        }, "PPSS44-game").start()
    }

    private fun requestStop() {
        if (busy.get() && !done.get()) Thread({ runCatching { NativeRuntimeBridge.stop() } }, "PPSS44-stop").start()
        main.postDelayed({ closeWorker() }, 2500L)
    }

    private fun closeWorker() {
        // FEX owns process-global memory mappings. Each game receives a fresh process.
        if (android.app.Application.getProcessName() == "$packageName:ppss44_game")
            android.os.Process.killProcess(android.os.Process.myPid())
    }
    override fun onUnbind(intent: Intent): Boolean {
        if (!done.get()) requestStop() else closeWorker()
        return false
    }
}

/** Adapter to the existing input, save locking, controller and frame telemetry lifecycle. */
internal class NativeSession private constructor(
    private val context: Context, private val data: Bundle
) : RuntimeProcessHandle, ServiceConnection {
    private val main = Handler(Looper.getMainLooper())
    private val finished = CountDownLatch(1)
    private val released = AtomicBoolean()
    @Volatile private var remote: Messenger? = null
    @Volatile private var stopping = false
    @Volatile override var exitCode: Int? = null
        private set
    override val isAlive get() = exitCode == null
    private val reply = Messenger(Handler(Looper.getMainLooper()) { msg ->
        if (msg.what == FINISHED) complete(msg.arg1)
        true
    })
    @Synchronized private fun complete(code: Int) {
        if (exitCode != null) return
        exitCode = code
        finished.countDown()
        release()
    }

    private fun bind() {
        check(context.bindService(Intent(context, GameService::class.java), this,
            Context.BIND_AUTO_CREATE or Context.BIND_IMPORTANT)) { "Cannot connect to Android engine" }
        main.postDelayed({ if (remote == null && isAlive) complete(125) }, 15000L)
    }
    override fun onServiceConnected(name: ComponentName, service: IBinder) {
        if (released.get() || stopping) { complete(0); return }
        remote = Messenger(service)
        runCatching {
            service.linkToDeath({ main.post { complete(if (stopping) 0 else 128) } }, 0)
            remote!!.send(Message.obtain(null, START_GAME).also { it.replyTo = reply; it.data = data })
        }.onFailure { complete(125) }
    }
    override fun onServiceDisconnected(name: ComponentName) = complete(if (stopping) 0 else 128)
    override fun onNullBinding(name: ComponentName) = complete(125)
    override fun onBindingDied(name: ComponentName) = complete(125)
    private fun send(what: Int) { runCatching { remote?.send(Message.obtain(null, what)) } }
    private fun release() {
        if (released.compareAndSet(false, true)) {
            if (!stopping) send(RELEASE)
            runCatching { context.unbindService(this) }
        }
    }
    override fun waitFor(timeout: Long, unit: TimeUnit) = finished.await(timeout, unit)
    override fun destroy() {
        if (!isAlive || stopping) return
        stopping = true
        send(STOP_GAME)
        main.postDelayed({ complete(0) }, 3000L)
    }
    override fun destroyForcibly() {
        destroy()
        if (Looper.myLooper() != Looper.getMainLooper()) finished.await(3, TimeUnit.SECONDS)
        release()
    }

    companion object {
        fun launch(context: Context, window: Surface, request: RuntimeProcessRequest): NativeSession {
            val home = request.runtimeRoot.toRealPath()
            val storage = request.storageRoot.toRealPath()
            require(home == storage.resolve("native-runtime"))
            val log = requireNotNull(request.outputPath)
            require(log.parent.toRealPath().startsWith(storage.resolve("logs")))
            val argv = RuntimeProcessLauncher().nativeArguments(request)
            val env = request.environment.entries.sortedBy { it.key }.map { (key, value) ->
                require(key.matches(Regex("[A-Z0-9_]+")) && '\u0000' !in value)
                "$key=$value"
            }
            val data = Bundle().apply {
                putParcelable("window", window)
                putStringArray("arguments", argv.toTypedArray())
                putStringArray("environment", env.toTypedArray())
                putString("log", log.toString())
            }
            return NativeSession(context.applicationContext, data).also { it.bind() }
        }
    }
}
