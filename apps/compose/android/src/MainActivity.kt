package local.sunfold.phone

import android.app.ActivityManager
import android.app.Application
import android.content.Context
import android.graphics.BitmapFactory
import android.os.Bundle
import android.provider.Settings
import android.speech.tts.TextToSpeech
import android.view.WindowManager
import androidx.activity.ComponentActivity
import androidx.activity.SystemBarStyle
import androidx.activity.compose.BackHandler
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.activity.result.contract.ActivityResultContracts
import androidx.activity.viewModels
import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.runtime.*
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.text.font.Font
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontStyle
import androidx.lifecycle.AndroidViewModel
import core.*
import sunfold.*

/** Outlives the window, so turning the phone or changing a setting never loses a practice. */
class Holder(application: Application) : AndroidViewModel(application) {
    var awake by mutableStateOf(false)
    private val speaker = Speaker(application)
    val reminders = PhoneReminders(application)
    // The trial and key are for the desktop apps only.
    val model = Model(false, Store(application), speaker, reminders, { awake = it }, null) { receive, _ ->
        LocalStore(application.assets.open("library.json").use { it.readBytes().decodeToString() }, application.filesDir, receive)
    }
    override fun onCleared() { model.quit(); speaker.close() }
}

class MainActivity : ComponentActivity() {
    private val holder by viewModels<Holder>()
    private var answered: ((Boolean) -> Unit)? = null
    private val asking = registerForActivityResult(ActivityResultContracts.RequestPermission()) { answered?.invoke(it); answered = null }

    override fun onCreate(saved: Bundle?) {
        setUp()
        super.onCreate(saved)
        holder.reminders.ask = { done -> answered = done; asking.launch("android.permission.POST_NOTIFICATIONS") }
        setContent {
            val dark = isSystemInDarkTheme()
            LaunchedEffect(dark) { SystemBarStyle.auto(0, 0) { dark }.let { enableEdgeToEdge(it, it) } }
            LaunchedEffect(holder.awake) { if (holder.awake) window.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON) else window.clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON) }
            val still = remember { Settings.Global.getFloat(contentResolver, Settings.Global.ANIMATOR_DURATION_SCALE, 1f) == 0f }
            CompositionLocalProvider(LocalDark provides dark, LocalStill provides still) { PhoneRoot(holder.model) { on, back -> BackHandler(on, back) } }
        }
    }

    /** A call or another app came in front: the hold waits. */
    override fun onStop() { super.onStop(); if (!isChangingConfigurations && holder.model.stage in listOf(Stage.Ready, Stage.Countdown, Stage.Hold)) holder.model.togglePause() }

    override fun onDestroy() { holder.reminders.ask = null; super.onDestroy() }

    private fun setUp() {
        val files = applicationContext.assets
        fun open(bytes: ByteArray, smaller: Int) = BitmapFactory.decodeByteArray(bytes, 0, bytes.size, BitmapFactory.Options().apply { inSampleSize = smaller }).asImageBitmap()
        val tight = getSystemService(ActivityManager::class.java).let { it.isLowRamDevice || it.largeMemoryClass < 384 }
        Art.read = { name -> runCatching { files.open(name).use { it.readBytes() } }.getOrNull() }
        Art.decode = { bytes -> open(bytes, if (tight) 2 else 1) }
        Art.decodeSmall = { bytes -> open(bytes, 2) }
        Art.keep = if (tight) 12 else 19          // two skies, the instructor and a few poses
        Type.title = FontFamily(Font("sunfold-title.ttf", files), Font("sunfold-title-italic.ttf", files, style = FontStyle.Italic))
    }
}

class Store(context: Context) : Prefs {
    private val kept = context.getSharedPreferences("sunfold", Context.MODE_PRIVATE)
    override fun get(key: String, other: Boolean) = kept.getBoolean(key, other)
    override fun get(key: String, other: Int) = kept.getInt(key, other)
    override fun set(key: String, value: Boolean) = kept.edit().putBoolean(key, value).apply()
    override fun set(key: String, value: Int) = kept.edit().putInt(key, value).apply()
    override fun text(key: String): String? = kept.getString(key, null)
    override fun text(key: String, value: String?) = kept.edit().putString(key, value).apply()
}

/** The phone's own voice, started only when it is first needed. */
private class Speaker(private val context: Context) : Voice {
    private var engine: TextToSpeech? = null
    private var ready = false
    private var waiting: String? = null
    override fun say(text: String) {
        val voice = engine
        if (voice != null && ready) { voice.speak(text, TextToSpeech.QUEUE_FLUSH, null, text); return }
        waiting = text
        if (voice == null) engine = TextToSpeech(context) { status -> ready = status == TextToSpeech.SUCCESS; if (ready) waiting?.let(::say); waiting = null }
    }
    override fun stop() { waiting = null; engine?.stop() }
    fun close() { engine?.shutdown() }
}
