package core

import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.toArgb
import androidx.compose.ui.graphics.toComposeImageBitmap
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.sun.jna.Function
import com.sun.jna.Native
import com.sun.jna.platform.win32.COM.COMLateBindingObject
import com.sun.jna.platform.win32.Ole32
import com.sun.jna.platform.win32.Variant.VARIANT
import com.sun.jna.ptr.IntByReference
import java.awt.Window
import java.io.File
import java.io.RandomAccessFile
import java.nio.file.Files
import java.nio.file.StandardCopyOption
import java.util.concurrent.Executors
import java.util.prefs.Preferences
import javax.swing.Timer

val windows = System.getProperty("os.name").startsWith("Windows")
val testFeed = System.getenv("TEST_FEED") != null

fun setUpArt() {
    Art.read = { name -> Art::class.java.getResourceAsStream("/$name")?.use { it.readBytes() } }
    Art.decode = { org.jetbrains.skia.Image.makeFromEncoded(it).toComposeImageBitmap() }
}

/** Colours the title bar like the page and lets Windows draw its dark buttons. Windows 11 only; earlier versions ignore it. */
fun paintTitleBar(window: Window, colour: Color, dark: Boolean) {
    if (!windows) return
    fun set(attribute: Int, value: Int) = runCatching {
        Function.getFunction("dwmapi", "DwmSetWindowAttribute").invokeInt(arrayOf(Native.getWindowPointer(window), attribute, IntByReference(value), 4))
    }
    val c = colour.toArgb()
    set(20, if (dark) 1 else 0)                                                          // DWMWA_USE_IMMERSIVE_DARK_MODE
    set(35, (c and 0xFF shl 16) or (c and 0xFF00) or (c shr 16 and 0xFF))                // DWMWA_CAPTION_COLOR, blue first
}

/** Settings > Accessibility > Visual effects > Animation effects. */
private fun animationsOff(): Boolean = windows && runCatching {
    val on = IntByReference(1)
    Function.getFunction("user32", "SystemParametersInfoW").invokeInt(arrayOf(0x1042, 0, on, 0))   // SPI_GETCLIENTAREAANIMATION
    on.value == 0
}.getOrDefault(false)

fun openCameraSettings() {
    runCatching { ProcessBuilder(if (windows) listOf("cmd", "/c", "start", "ms-settings:privacy-webcam") else listOf("open", "x-apple.systempreferences:com.apple.preference.security?Privacy_Camera")).start() }
}

/** Keeps the screen awake during a practice. Windows ties the request to the calling thread, so always call it from the same one. */
fun keepAwake(on: Boolean) {
    if (windows) runCatching { Function.getFunction("kernel32", "SetThreadExecutionState").invokeInt(arrayOf(if (on) 0x80000003.toInt() else 0x80000000.toInt())) }
}

class Store(app: String) : Prefs {
    private val node = Preferences.userRoot().node("local/$app")
    private val testing = System.getenv("DATA_FOLDER") != null
    override fun get(key: String, other: Boolean) = if (testing) other else node.getBoolean(key, other)
    override fun get(key: String, other: Int) = if (testing) other else node.getInt(key, other)
    override fun set(key: String, value: Boolean) { if (!testing) node.putBoolean(key, value) }
    override fun set(key: String, value: Int) { if (!testing) node.putInt(key, value) }
    private val texts = HashMap<String, String?>()
    override fun text(key: String): String? = if (testing) texts[key] ?: System.getenv(key.uppercase()) else node.get(key, null)
    override fun text(key: String, value: String?) { if (testing) texts[key] = value else if (value == null) node.remove(key) else node.put(key, value) }
}

@Composable fun Look(content: @Composable () -> Unit) {
    val dark = System.getenv("APPEARANCE")?.let { it == "dark" } ?: isSystemInDarkTheme()
    CompositionLocalProvider(LocalDark provides dark, LocalStill provides remember { animationsOff() }) {
        Box(Modifier.fillMaxSize()) {
            content()
            // Marks a run that uses pictures in place of the camera, so it is never mistaken for the real thing.
            if (testFeed) Words("Test pictures, not your camera", 12.sp, Modifier.align(Alignment.BottomCenter).padding(8.dp).background(Color.Black.copy(alpha = 0.75f), RoundedCornerShape(5.dp)).padding(8.dp, 4.dp), weight = FontWeight.SemiBold, color = Color.White)
        }
    }
}

/** Small files of the app itself. History is kept by the engine. */
fun folder(app: String) = File(System.getenv("DATA_FOLDER") ?: System.getenv("LOCALAPPDATA") ?: System.getProperty("java.io.tmpdir"), app).apply { mkdirs() }

/** The trial record: a file in the app's folder and, outside test runs, the system's settings store. */
fun desktopLicense(app: String): License {
    val file = File(folder(app.replaceFirstChar(Char::uppercase)), "license.json")
    val places = mutableListOf(RecordCopy({ file.takeIf { it.exists() }?.readText() }) { text ->
        // Written beside the old file and then exchanged, so half a file is never left.
        val fresh = File(file.path + ".tmp")
        fresh.writeText(text)
        Files.move(fresh.toPath(), file.toPath(), StandardCopyOption.REPLACE_EXISTING)
    })
    if (System.getenv("DATA_FOLDER") == null) Preferences.userRoot().node("local/$app").let { node -> places += RecordCopy({ node.get("license", null) }) { node.put("license", it) } }
    return License(app, places)
}

/** Keeps one copy running. A second launch asks the first to come forward, then leaves. */
class Single(app: String, private val show: () -> Unit) {
    private val call = File(folder(app), "show")
    private val lock = RandomAccessFile(File(folder(app), "running"), "rw").channel.tryLock()
    val first = lock != null
    init {
        if (first) { call.delete(); Timer(500) { if (call.delete()) show() }.start() } else call.createNewFile()
    }
}

/** The voice that comes with Windows. Every call stays on one thread because the speech object belongs to it. */
class Speaker : Voice {
    private class Sapi : COMLateBindingObject("SAPI.SpVoice", false) {
        fun speak(text: String) = invokeNoReply("Speak", VARIANT(text), VARIANT(3))     // 1: do not wait, 2: drop what is being said
    }
    private val thread = Executors.newSingleThreadExecutor { Thread(it, "voice").apply { isDaemon = true } }
    private val sapi by lazy { runCatching { Ole32.INSTANCE.CoInitializeEx(null, Ole32.COINIT_MULTITHREADED); Sapi() }.getOrNull() }
    private var mac: Process? = null
    override fun say(text: String) = thread.execute {
        if (windows) runCatching { sapi?.speak(text) } else { mac?.destroy(); mac = runCatching { ProcessBuilder("say", text).start() }.getOrNull() }
    }
    override fun stop() = thread.execute { if (windows) runCatching { sapi?.speak("") } else mac?.destroy() }
}
