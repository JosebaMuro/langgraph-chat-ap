// Servicio en primer plano que mantiene vivos, dentro del móvil, FreeLLMAPI y el
// agente LangGraph.js. Los dos son programas de Node.js que viajan en el APK:
//   jniLibs/arm64-v8a/libnode.so            Node.js de Termux (ver scripts/android)
//   jniLibs/arm64-v8a/lib*.so               sus bibliotecas, renombradas
//   jniLibs/arm64-v8a/libfreellmapi_app.so  zip con FreeLLMAPI, el agente y los certificados
// Técnica tomada del proyecto Herrero (github.com/JosebaMuro/Herrero), del mismo autor.
package com.josebamuro.langgraphchat

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.app.Service
import android.content.Context
import android.content.Intent
import android.content.pm.ServiceInfo
import android.os.Build
import android.os.IBinder
import android.os.PowerManager
import android.util.Log
import androidx.core.app.NotificationCompat
import androidx.core.app.ServiceCompat
import java.io.File
import java.io.FileOutputStream
import java.net.InetSocketAddress
import java.net.Socket
import java.security.SecureRandom
import java.util.concurrent.ConcurrentHashMap
import java.util.zip.ZipInputStream

class LgChatService : Service() {
    companion object {
        private const val TAG = "LgChat"
        private const val CHANNEL = "lgchat"
        private const val NOTIF_ID = 2024
        const val AGENT_PORT = 2024
        const val FREELLMAPI_PORT = 3001
        const val ACTION_STOP = "com.josebamuro.langgraphchat.STOP"

        fun start(ctx: Context) {
            val i = Intent(ctx, LgChatService::class.java)
            try {
                if (Build.VERSION.SDK_INT >= 26) ctx.startForegroundService(i) else ctx.startService(i)
            } catch (e: Exception) {
                Log.e(TAG, "no se pudo arrancar el servicio", e)
            }
        }
    }

    private var wakeLock: PowerManager.WakeLock? = null
    private val procs = ConcurrentHashMap<String, Process>()
    @Volatile private var stopping = false
    @Volatile private var started = false

    override fun onBind(intent: Intent?): IBinder? = null

    override fun onCreate() {
        super.onCreate()
        val nm = getSystemService(NotificationManager::class.java)
        if (Build.VERSION.SDK_INT >= 26) {
            nm.createNotificationChannel(
                NotificationChannel(CHANNEL, "Agente en segundo plano", NotificationManager.IMPORTANCE_LOW).apply {
                    description = "Mantiene FreeLLMAPI y el agente funcionando"
                    setShowBadge(false)
                }
            )
        }
        val type = if (Build.VERSION.SDK_INT >= 34) ServiceInfo.FOREGROUND_SERVICE_TYPE_SPECIAL_USE else 0
        ServiceCompat.startForeground(this, NOTIF_ID, notification("Arrancando el agente…"), type)
        wakeLock = (getSystemService(Context.POWER_SERVICE) as PowerManager)
            .newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "LangGraphChat::agente")
            .apply { setReferenceCounted(false); acquire() }
    }

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        if (intent?.action == ACTION_STOP) {
            stopping = true
            stopSelf()
            return START_NOT_STICKY
        }
        if (!started) {
            started = true
            Thread({ runAll() }, "lgchat-arranque").start()
        }
        return START_STICKY
    }

    override fun onDestroy() {
        stopping = true
        procs.values.forEach { it.destroy() }
        wakeLock?.let { if (it.isHeld) it.release() }
        super.onDestroy()
    }

    private fun notification(text: String): Notification {
        val open = PendingIntent.getActivity(
            this, 0, Intent(this, MainActivity::class.java).addFlags(Intent.FLAG_ACTIVITY_SINGLE_TOP),
            PendingIntent.FLAG_IMMUTABLE or PendingIntent.FLAG_UPDATE_CURRENT
        )
        val stop = PendingIntent.getService(
            this, 1, Intent(this, LgChatService::class.java).setAction(ACTION_STOP),
            PendingIntent.FLAG_IMMUTABLE or PendingIntent.FLAG_UPDATE_CURRENT
        )
        return NotificationCompat.Builder(this, CHANNEL)
            .setContentTitle("LangGraph Chat")
            .setContentText(text)
            .setSmallIcon(applicationInfo.icon)
            .setOngoing(true)
            .setOnlyAlertOnce(true)
            .setContentIntent(open)
            .addAction(0, "Detener", stop)
            .setForegroundServiceBehavior(NotificationCompat.FOREGROUND_SERVICE_IMMEDIATE)
            .build()
    }

    private fun setStatus(text: String) {
        if (stopping) return
        getSystemService(NotificationManager::class.java).notify(NOTIF_ID, notification(text))
    }

    // --- preparación: descomprimir el paquete la primera vez (o tras actualizar) ---

    private fun prepare(): File {
        val lib = File(applicationInfo.nativeLibraryDir)
        val pack = File(lib, "libfreellmapi_app.so")
        if (!File(lib, "libnode.so").exists() || !pack.exists()) {
            throw IllegalStateException("este APK no trae Node.js ni FreeLLMAPI")
        }
        val base = File(filesDir, "pack")
        val stamp = File(base, ".stamp")
        @Suppress("DEPRECATION")
        val info = packageManager.getPackageInfo(packageName, 0)
        val want = "${pack.length()}-${info.lastUpdateTime}"
        if (!stamp.exists() || stamp.readText() != want) {
            setStatus("Preparando FreeLLMAPI (solo la primera vez)…")
            val tmp = File(filesDir, "pack.tmp")
            tmp.deleteRecursively()
            unzip(pack, tmp)
            base.deleteRecursively()
            if (!tmp.renameTo(base)) throw IllegalStateException("no se pudo preparar ${base.path}")
            stamp.writeText(want)
        }
        val cnf = File(base, "openssl.cnf")
        if (!cnf.exists()) cnf.writeText("# LangGraph Chat\n")
        return base
    }

    private fun unzip(zip: File, dest: File) {
        val root = dest.canonicalPath + File.separator
        ZipInputStream(zip.inputStream().buffered()).use { z ->
            while (true) {
                val e = z.nextEntry ?: break
                val out = File(dest, e.name)
                if (!out.canonicalPath.startsWith(root)) throw SecurityException("ruta no válida: ${e.name}")
                if (e.isDirectory) {
                    out.mkdirs()
                } else {
                    out.parentFile?.mkdirs()
                    FileOutputStream(out).use { z.copyTo(it) }
                }
            }
        }
    }

    private fun encryptionKey(data: File): String {
        val f = File(data, "encryption.key")
        if (f.exists()) {
            val k = f.readText().trim()
            if (k.length >= 32) return k
        }
        val b = ByteArray(32).also { SecureRandom().nextBytes(it) }
        val k = b.joinToString("") { "%02x".format(it) }
        f.writeText(k)
        return k
    }

    // --- supervisión de los dos procesos ---

    private fun runAll() {
        try {
            val base = prepare()
            val data = File(filesDir, "data").apply { mkdirs() }
            val logs = File(filesDir, "logs").apply { mkdirs() }
            val lib = applicationInfo.nativeLibraryDir
            val node = "$lib/libnode.so"
            val cert = File(base, "cert.pem").path
            val common = mapOf(
                "LD_LIBRARY_PATH" to lib,
                "OPENSSL_CONF" to File(base, "openssl.cnf").path,
                "SSL_CERT_FILE" to cert,
                "NODE_EXTRA_CA_CERTS" to cert,
                "TMPDIR" to cacheDir.path,
                "HOME" to base.path,
                "NODE_ENV" to "production",
                "NO_UPDATE_NOTIFIER" to "1",
            )
            val server = File(base, "app/server")
            supervise(
                "freellmapi", FREELLMAPI_PORT,
                listOf(node, File(server, "dist/index.js").path), server,
                common + mapOf(
                    "HOST" to "127.0.0.1",
                    "PORT" to "$FREELLMAPI_PORT",
                    "FREEAPI_DESKTOP" to "1",
                    "ENCRYPTION_KEY" to encryptionKey(data),
                    "FREEAPI_DB_PATH" to File(data, "freeapi.db").path,
                    "FREEAPI_ENV_PATH" to File(data, ".env").path,
                ),
                File(logs, "freellmapi.log"),
            )
            val agentDir = File(base, "agent")
            supervise(
                "agente", AGENT_PORT,
                listOf(node, File(agentDir, "agent.mjs").path), agentDir,
                common + mapOf(
                    "LGCHAT_HOST" to "127.0.0.1",
                    "LGCHAT_PORT" to "$AGENT_PORT",
                    "FREELLMAPI_URL" to "http://127.0.0.1:$FREELLMAPI_PORT",
                ),
                File(logs, "agente.log"),
            )
            setStatus("Agente y FreeLLMAPI funcionando en el móvil")
        } catch (e: Exception) {
            Log.e(TAG, "no se pudo arrancar", e)
            setStatus("Error al arrancar: ${e.message}")
        }
    }

    private fun portBusy(port: Int): Boolean = try {
        Socket().use { it.connect(InetSocketAddress("127.0.0.1", port), 500); true }
    } catch (e: Exception) {
        false
    }

    /** Arranca el proceso y lo vuelve a arrancar si se cierra (espera creciente si falla seguido). */
    private fun supervise(name: String, port: Int, cmd: List<String>, dir: File, env: Map<String, String>, log: File) {
        Thread({
            var delay = 2_000L
            while (!stopping) {
                if (portBusy(port)) {
                    // Ya hay algo escuchando (p. ej. un proceso anterior que sigue vivo).
                    Thread.sleep(15_000)
                    continue
                }
                val t0 = System.currentTimeMillis()
                try {
                    if (log.length() > 2_000_000) log.delete()
                    val pb = ProcessBuilder(cmd).directory(dir).redirectErrorStream(true)
                    pb.environment().putAll(env)
                    val p = pb.start()
                    procs[name] = p
                    FileOutputStream(log, true).use { out ->
                        out.write("--- ${java.util.Date()} arranca $name\n".toByteArray())
                        p.inputStream.copyTo(out)
                    }
                    val code = p.waitFor()
                    procs.remove(name)
                    if (stopping) break
                    Log.w(TAG, "$name terminó con código $code")
                    FileOutputStream(log, true).use { it.write("--- $name terminó con código $code\n".toByteArray()) }
                } catch (e: Exception) {
                    Log.e(TAG, "$name no arranca", e)
                    if (stopping) break
                }
                delay = if (System.currentTimeMillis() - t0 > 60_000) 2_000L else minOf(delay * 2, 60_000L)
                Thread.sleep(delay)
            }
        }, "lgchat-$name").start()
    }
}
