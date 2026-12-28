package keel

import androidx.compose.runtime.*
import core.*
import kotlinx.serialization.ExperimentalSerializationApi
import kotlinx.serialization.Serializable
import kotlinx.serialization.json.*
import kotlin.math.abs

@Serializable data class Check(val status: String, val measuredValue: Double? = null, val threshold: Double = 1.0, val displayAngleDeg: Double? = null) {
    val past get() = status == "drifting" || status == "reminded"
    /** Where the raw reading sits against its limit. Both use the engine's own units, which are not the degrees on screen. */
    val share get() = (measuredValue ?: 0.0) / threshold
}
@Serializable data class Segment(val check: String, val state: String, val start: Double, val end: Double)
@Serializable data class Session(val start: Double? = null, val end: Double? = null, val tracked: Double = 0.0, val reminders: Map<String, Int> = emptyMap(), val longest: Double = 0.0, val segments: List<Segment> = emptyList()) {
    val reminderCount get() = reminders.values.sum()
}
@Serializable data class PastSession(val start: Double? = null, val end: Double? = null, val trackedSeconds: Double = 0.0, val reminders: Int = 0, val segments: List<Segment> = emptyList())
@Serializable data class DayTotal(val day: String, val tracked: Double, val past: Double)
@Serializable data class PartTotal(val check: String, val past: Double, val reminders: Int)
/** One week, counted by the engine helper, with the finished page for saving. */
@Serializable data class WeekReport(val start: String, val end: String, val days: List<DayTotal>, val parts: List<PartTotal>, val tracked: Double, val longest: Double, val level: Double? = null, val reminders: Int, val summary: String, val tip: String? = null, val page: String)
@Serializable private data class StateMessage(val engineState: String, val tracking: String, val calibrationProgress: Double? = null, val checks: Map<String, Check> = emptyMap(), val failure: String? = null, val session: Session)

enum class Part(val id: String, val label: String, val unit: String, val word: String, val advice: String) {
    Shoulders("shoulder_tilt", "Shoulders", "from even", "Leaning", "One shoulder has dropped. Let them both settle."),
    Head("lateral_head_tilt", "Head", "tilt", "Tilted", "Your head is tipped to one side. Let it float back up."),
    Height("slouch", "Height", "against the height you taught ${AppInfo.keel}", "Low", "You have sunk below your usual height. Grow a little taller."),
    Trunk("trunk_lean", "Trunk", "from even", "Leaning", "You are leaning to one side. Find the middle of your chair.");

    /** The engine's height figure is in points of shoulder width, which means nothing to a reader. */
    fun reading(check: Check): String? = if (this == Height) check.measuredValue?.let { if (check.past) "Low" else "Usual" } else check.displayAngleDeg?.let { "%.1f°".format(abs(it)) }
}

enum class Phase { Welcome, NoCamera, Starting, Calibrating, CalibrationFailed, Watching, Paused, Ended, EngineStopped }
enum class Tab(val label: String) { Now("Now"), History("History"), Report("Report"), Setup("Settings") }

@OptIn(ExperimentalSerializationApi::class)
private val json = Json { ignoreUnknownKeys = true; namingStrategy = JsonNamingStrategy.SnakeCase; coerceInputValues = true }

class Model(val license: License, private val connect: (receive: (String, JsonObject) -> Unit, gone: () -> Unit) -> Link = { receive, gone -> Engine("keel", receive, gone) }, private val notify: (String, String) -> Unit) {
    private val store = Store("keel")
    var phase by mutableStateOf(Phase.Welcome); private set
    var progress by mutableStateOf(0.0); private set
    var tracking by mutableStateOf("ok"); private set
    var checks by mutableStateOf(mapOf<String, Check>()); private set
    var session by mutableStateOf(Session()); private set
    var history by mutableStateOf(listOf<PastSession>()); private set
    var reports by mutableStateOf(listOf<WeekReport>()); private set
    /** Smoothed signed angles for drawing. Positive: the person's own right side is lower, which is the right of a mirror image. */
    var lean by mutableStateOf(0.0); private set
    var headLean by mutableStateOf(0.0); private set
    var flagged by mutableStateOf<Part?>(null); private set
    var engineReady by mutableStateOf(false); private set
    var tab by mutableStateOf(Tab.Now)
    private var reminders by mutableStateOf(store.get("notify", false))
    var remindersOn get() = reminders; set(value) { reminders = value; store.set("notify", value) }
    private var widget by mutableStateOf(store.get("widget", true))
    var widgetOn get() = widget; set(value) { widget = value; store.set("widget", value) }
    /** Put away until the main window has been open again, or until it is chosen in the tray. Not kept. */
    var widgetAway by mutableStateOf(false)
    var widgetWanted get() = widgetOn && !widgetAway; set(value) { widgetAway = false; widgetOn = value }

    private var sense by mutableStateOf(store.get("sensitivity", 30))
    /** Percent. How small a lean counts; the engine turns it into limits. */
    var sensitivity get() = sense; set(value) { if (value != sense) { sense = value; store.set("sensitivity", value); engine?.send("sensitivity", "percent" to value) } }

    private var engine: Link? = null
    private var finished = false                 // the engine has saved its session and cannot start another
    private var failure = ""
    private var opening: String? = null          // command to send once the camera is on
    private var wanted = "start"                 // the command the camera was last turned on for
    private var candidate: Pair<Part?, Long>? = null
    private var refreshed = 0L
    private var lastState = 0L

    val isLive get() = phase == Phase.Watching && tracking == "ok"
    val cameraOn get() = phase in listOf(Phase.Starting, Phase.Calibrating, Phase.Watching)
    val canPause get() = phase in listOf(Phase.Calibrating, Phase.Watching, Phase.Paused)

    init { openEngine(); askHistory() }

    fun begin() {
        // "Try again" in a session that is already running carries on with it, trial over or not.
        if (phase == Phase.NoCamera && wanted != "start") { startCamera(wanted); return }
        if (phase == Phase.CalibrationFailed && session.start != null) { startCamera("recalibrate"); return }
        if (!license.mayStart()) return
        if (phase == Phase.Ended) quit()             // still saving the last session, and cannot start again
        if (engine == null) { openEngine(); askHistory() }
        if (engine == null) return
        session = Session(); checks = emptyMap(); flagged = null
        startCamera("start")
    }

    fun recalibrate() {
        tab = Tab.Now
        when (phase) {
            Phase.Paused -> startCamera("recalibrate")
            Phase.Watching -> { phase = Phase.Calibrating; progress = 0.0; engine?.send("recalibrate") }
            else -> begin()
        }
    }

    fun togglePause() {
        if (phase == Phase.Paused) startCamera("resume")
        else if (canPause) {
            phase = Phase.Paused
            settle()
            engine?.send("pause")
            camera(false)
        }
    }

    fun end() {
        phase = Phase.Ended
        settle()
        camera(false)
        engine?.send("stop")
    }

    /** Sessions and weeks again, since the sensitivity decides which leans they show. */
    fun askHistory() {
        if (engine == null && phase == Phase.Ended) openEngine()
        engine?.send("history", "name" to AppInfo.keel)
    }

    fun quit() { engine?.close(); engine = null }

    private fun camera(on: Boolean) = engine?.send("camera", "on" to on, "rate" to 10)

    private fun startCamera(command: String) {
        opening = command
        wanted = command
        progress = 0.0
        phase = Phase.Starting
        camera(true)
    }

    private fun openEngine() {
        engineReady = false
        finished = false
        engine = runCatching { connect(::receive) { engine = null; settle(); phase = Phase.EngineStopped } }.getOrElse { phase = Phase.EngineStopped; null }
        engine?.send("sensitivity", "percent" to sense)
    }

    private fun receive(type: String, message: JsonObject) {
        when (type) {
            "ready" -> engineReady = true
            "camera" -> {
                val command = opening ?: return
                opening = null
                if (message["ok"]!!.jsonPrimitive.boolean) { engine?.send(command); phase = if (command == "resume") Phase.Watching else Phase.Calibrating; lastState = System.currentTimeMillis() }
                else { camera(false); phase = Phase.NoCamera }
            }
            "state" -> {
                apply(json.decodeFromJsonElement(message))
                // States arrive many times a second, so a long gap means the computer slept. The camera must not carry on by itself.
                val gap = System.currentTimeMillis() - lastState
                lastState += gap
                if (gap > 60_000 && (phase == Phase.Watching || phase == Phase.Calibrating)) togglePause()
            }
            "slept" -> if (phase == Phase.Watching || phase == Phase.Calibrating) togglePause()
                else if (phase == Phase.Starting) { opening = null; camera(false); phase = Phase.NoCamera }
            "reminder" -> Part.entries.find { it.id == message["check"]!!.jsonPrimitive.content }?.let { if (phase == Phase.Watching && remindersOn) notify(it.word, it.advice) }
            "summary" -> { session = json.decodeFromJsonElement(message["session"]!!); finished = true; askHistory() }
            "history" -> {
                history = json.decodeFromJsonElement<List<PastSession>>(message["rows"]!!).reversed()
                reports = json.decodeFromJsonElement(message["reports"]!!)
                if (finished) { quit(); finished = false }
            }
        }
    }

    private fun apply(message: StateMessage) {
        if (phase != Phase.Calibrating && phase != Phase.Watching) { if (phase != Phase.Starting) session = message.session; return }   // a late answer after pausing
        val fresh = message.checks
        // Numbers people read change twice a second; anything that changes meaning shows at once.
        if (tracking != message.tracking || fresh.mapValues { it.value.status } != checks.mapValues { it.value.status } || System.currentTimeMillis() - refreshed > 500) {
            refreshed = System.currentTimeMillis()
            session = message.session
            checks = fresh
            tracking = message.tracking
        }
        message.calibrationProgress?.let { progress = it }
        when (message.engineState) {
            "calibrating" -> phase = Phase.Calibrating
            "running" -> phase = Phase.Watching
            "idle" -> if (message.failure != null) { failure = message.failure; session = message.session; phase = Phase.CalibrationFailed; camera(false) }
        }
        if (!isLive) { settle(); return }
        lean = smooth(lean, fresh[Part.Shoulders.id]?.displayAngleDeg)
        headLean = smooth(headLean, fresh[Part.Head.id]?.displayAngleDeg)
        val part = Part.entries.filter { fresh[it.id]?.past == true }.maxByOrNull { fresh[it.id]!!.share }
        val waiting = candidate
        if (part == flagged) candidate = null
        else if (waiting == null || waiting.first != part) candidate = part to System.currentTimeMillis()
        else if (System.currentTimeMillis() - waiting.second > 800) { flagged = part; candidate = null }
    }

    /** Ignores changes too small to see, so the drawing rests while the person sits still. */
    private fun smooth(old: Double, new: Double?) = if (new == null || abs(new - old) < 0.6) old else old + (new - old) * 0.45
    private fun settle() { lean = 0.0; headLean = 0.0; flagged = null; candidate = null }

    val word get() = when (phase) {
        Phase.Welcome -> AppInfo.keel
        Phase.NoCamera -> "No camera"
        Phase.Starting -> "One moment"
        Phase.Calibrating -> "Sit as usual"
        Phase.CalibrationFailed -> "Try again"
        Phase.Paused -> "Paused"
        Phase.Ended -> "Done"
        Phase.EngineStopped -> "Stopped"
        Phase.Watching -> when (tracking) { "ok" -> flagged?.word ?: "Level"; "camera_error" -> "No camera"; "low_visibility" -> "Hard to see"; else -> "Can’t see you" }
    }

    val sentence get() = when (phase) {
        Phase.Welcome -> "${AppInfo.keel} watches how you sit and speaks up only when a lean lasts. The video stays on this computer and is never saved."
        Phase.NoCamera -> "Connect a camera, or close the app that is using it. Windows may also be blocking it: look in Settings, under Privacy, Camera."
        Phase.Starting -> "Turning on the camera."
        Phase.Calibrating -> if (!engineReady) "Getting ready. The first time can take half a minute." else if (tracking == "ok") "${AppInfo.keel} is learning your usual position. Five seconds is enough." else lost
        Phase.CalibrationFailed -> lost
        Phase.Paused -> "The camera is off. Nothing is being measured."
        Phase.Ended -> if (session.tracked < 1) "Nothing was measured this time." else "${AppInfo.keel} watched for ${spell(session.tracked)}. The camera is off."
        Phase.EngineStopped -> "The part of ${AppInfo.keel} that measures posture closed unexpectedly. Your earlier sessions are safe."
        Phase.Watching -> if (tracking == "ok") flagged?.advice ?: "You are close to even. Nothing to do." else lost
    }

    private val lost get() = when (if (phase == Phase.CalibrationFailed) failure else tracking) {
        "camera_error" -> "The camera stopped sending pictures. Check that it is connected."
        "low_visibility" -> "Your head and shoulders are hard to make out. More light in front of you helps."
        else -> if (phase == Phase.Watching) "Your head and shoulders need to be in view. Measuring starts again when you are back." else "${AppInfo.keel} needs to see your head and shoulders. Move back a little, or tilt the screen."
    }

    val widgetLine: String get() {
        val part = flagged ?: Part.Shoulders
        val reading = if (isLive) checks[part.id]?.let(part::reading) else null
        return if (reading != null) "${part.label} $reading ${part.unit}" else if (cameraOn) "Not measuring yet" else "Camera off"
    }
}
