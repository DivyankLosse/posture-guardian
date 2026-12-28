package sunfold

import androidx.compose.runtime.*
import androidx.compose.ui.graphics.ImageBitmap
import core.*
import kotlinx.serialization.ExperimentalSerializationApi
import kotlinx.serialization.Serializable
import kotlinx.serialization.json.*
import java.util.Base64
import kotlin.math.ceil
import kotlin.math.min

@Serializable data class Pose(val name: String, val hold: Double, val view: String, val hint: String? = null, val category: String, val checks: Map<String, String> = emptyMap()) {
    /** The library writes both names together: "Tree Pose (Vrksasana)". */
    val title get() = name.substringBefore(" (")
    val sanskrit get() = if ("(" in name) name.substringAfterLast(" (").removeSuffix(")") else null
}
@Serializable data class Day(val label: String, val poses: List<String>)
@Serializable data class Programme(val id: String, val title: String, val blurb: String = "", val days: List<Day>)
@Serializable data class Choice(val id: String, val title: String, val blurb: String = "")
@Serializable data class Library(val programme: Programme, val completed: List<Int> = emptyList(), val today: Int? = null, val programmes: List<Choice> = emptyList(), val poses: Map<String, Pose>)
@Serializable data class FormCheck(val name: String, val ok: Boolean, val say: String? = null)
@Serializable data class Practice(val status: String, val good: Boolean = false, val checks: List<FormCheck> = emptyList(), val points: Map<String, List<Float>> = emptyMap(), val held: Double = 0.0, val target: Double = 0.0, val complete: Boolean = false, val say: String? = null)
@OptIn(ExperimentalSerializationApi::class)
@Serializable data class LogRow(
    val timestamp: String, @JsonNames("display_name") val displayName: String, @JsonNames("held_seconds") val heldSeconds: Double = 0.0, @JsonNames("target_seconds") val targetSeconds: Double = 0.0,
    val completed: Boolean = false, @JsonNames("started_at") val startedAt: String? = null, @JsonNames("ended_at") val endedAt: String? = null, val mode: String = "camera",
)

enum class Page(val label: String, val short: String) { Week("This week", "Week"), Poses("Poses", "Poses"), Log("Practice log", "Log"), You("You", "You") }
enum class Stage { Off, Setup, Ready, Countdown, Hold, Paused, Between, Finished }
enum class Trouble { NoCamera, Engine }

private val json = Json { ignoreUnknownKeys = true; coerceInputValues = true }
private fun now() = System.nanoTime() / 1e9

/** [connect] opens whatever does the work behind the app. [checksPoses] is false where there is no pose checking yet, and [license] null where there is no trial. */
class Model(val checksPoses: Boolean, private val prefs: Prefs, private val speaker: Voice, private val reminders: Reminders?, private val awake: (Boolean) -> Unit, val license: License?, private val connect: (receive: (String, JsonObject) -> Unit, gone: () -> Unit) -> Link) {
    var library by mutableStateOf<Library?>(null); private set
    var log by mutableStateOf(listOf<LogRow>()); private set
    var page by mutableStateOf(Page.Week)
    /** Null until the person has been welcomed. */
    var profile by mutableStateOf(Profile.read(prefs.text("profile"))); private set
    /** The question on screen at the first meeting, and the one answer being changed later. */
    var asking by mutableStateOf(Step.Welcome)
    var editing by mutableStateOf<Step?>(null)
    val questions get() = editing ?: if (profile == null) Step.Welcome else null
    val canRemind get() = reminders != null
    private var wanted: String? = null
    /** The day being looked at. */
    var day by mutableStateOf(0)
    var chosen by mutableStateOf("downward_dog")

    var stage by mutableStateOf(Stage.Off); private set
    var plan by mutableStateOf(listOf<String>()); private set
    var index by mutableStateOf(0); private set
    var planDay by mutableStateOf<Int?>(null); private set
    var count by mutableStateOf(0); private set
    var live by mutableStateOf<Practice?>(null); private set
    var held by mutableStateOf(0.0); private set
    var total by mutableStateOf(0.0); private set
    var completedPoses by mutableStateOf(0); private set
    var trouble by mutableStateOf<Trouble?>(null); private set
    var opening by mutableStateOf(false); private set
    var preview by mutableStateOf<ImageBitmap?>(null); private set
    var aspect by mutableStateOf(16 / 9f); private set
    private var camera by mutableStateOf(checksPoses)
    var withCamera get() = camera; set(value) { camera = value; if (!value) camera(false); trouble = trouble.takeIf { it == Trouble.Engine } }
    var swapped by mutableStateOf(false)
    private var aloud by mutableStateOf(prefs.get("voice", false))
    var voice get() = aloud; set(value) { aloud = value; prefs.set("voice", value); if (!value) speaker.stop() }

    private var engine: Link? = null
    private var seenSince: Double? = null
    private var countEnds = 0.0
    private var countIsManual = false
    private var nextAt = 0.0
    private var lastTick = now()
    private var leaving = false
    private var underway = false      // a practice that has begun is never cut off

    val poseId get() = plan.getOrNull(index)
    val pose get() = poseId?.let { library?.poses?.get(it) }
    val today get() = library?.today
    val practising get() = stage != Stage.Off && stage != Stage.Finished
    val tracking get() = live?.status == "OK"
    val cameraOn get() = withCamera && stage in listOf(Stage.Ready, Stage.Countdown, Stage.Hold, Stage.Between)

    init { openEngine() }

    fun begin(poses: List<String>, day: Int? = null) {
        if (poses.isEmpty() || library == null || license?.mayStart() == false) return
        if (engine == null) openEngine()
        plan = poses; index = 0; planDay = day; total = 0.0; completedPoses = 0; held = 0.0; live = null; trouble = null; swapped = false; opening = false; underway = false
        engine?.send("begin")
        stage = Stage.Setup
        if (engine == null) trouble = Trouble.Engine
    }

    fun start() {
        if (!underway && license?.mayStart() == false) return
        trouble = null
        if (withCamera) { opening = true; camera(true) } else go()
    }

    private fun go() {
        underway = true
        awake(true)
        lastTick = now()
        if (stage == Stage.Paused) { seenSince = null; live = null; stage = Stage.Ready } else open(index)     // get back into the pose first; the seconds already held are kept
    }

    private fun camera(on: Boolean) { engine?.send("camera", "on" to on, "preview" to true, "rate" to 12); if (!on) { preview = null; opening = false } }

    private fun open(next: Int) {
        index = next; held = 0.0; live = null; seenSince = null; leaving = false
        if (withCamera) engine?.send("pose", "id" to plan[next], "seconds" to library?.poses?.get(plan[next])?.hold)
        stage = Stage.Ready
        // Without the camera nothing can see that the person is ready, and the screen is out of reach: later poses count down alone.
        val alone = !withCamera && next > 0
        if (alone) startCount(15, manual = true)
        pose?.let { say(it.title + ". " + if (alone) "Take your time." else if (withCamera) it.hint ?: wholeBody else "Start when you are ready.") }
    }

    fun startCount(least: Int, manual: Boolean) {
        val seconds = if (withCamera) least else maxOf(least, 10)     // time to walk to the mat
        countEnds = now() + seconds; count = seconds; countIsManual = manual
        stage = Stage.Countdown
    }

    fun togglePause() {
        if (stage == Stage.Paused) { if (!opening) start() }
        else if (stage in listOf(Stage.Ready, Stage.Countdown, Stage.Hold)) {
            if (withCamera) engine?.send("pause")
            camera(false)
            speaker.stop()
            stage = Stage.Paused
        }
    }

    /** Leaves this pose for the next one, or finishes. */
    fun advance() {
        if (!practising || stage == Stage.Setup || leaving) return
        leaving = true
        leavePose()
        if (index + 1 >= plan.size) { finish(); return }
        if (stage == Stage.Paused && withCamera) camera(true)
        stage = Stage.Between
        nextAt = now() + 2.2
    }

    private fun leavePose() {
        total += held
        if (withCamera) engine?.send("leave") else if (held >= 1) engine?.send("timed", "id" to poseId, "seconds" to held)
    }

    private fun finish() {
        close()
        val id = library?.programme?.id
        if (planDay != null && completedPoses > 0 && id != null) { engine?.send("day_done", "programme" to id, "day" to planDay); engine?.send("library") }
        engine?.send("history")
        stage = Stage.Finished
        say("That is today’s practice. Well done.")
    }

    fun stop() {
        if (practising && stage != Stage.Setup && !leaving) leavePose()
        close()
        engine?.send("history")
        stage = Stage.Off
    }

    fun backToWeek() { stage = Stage.Off; page = Page.Week; today?.let { day = it } }

    private fun close() { camera(false); awake(false); speaker.stop() }

    /** Time asleep is not practice, and the camera never comes back on by itself. */
    private fun pauseForSleep() {
        if (stage == Stage.Between) open(index + 1)
        if (stage != Stage.Paused) togglePause()
        if (opening) camera(false)
    }

    /** Called ten times a second while practising. */
    fun tick() {
        val t = now(); val gap = t - lastTick; val step = min(gap, 0.5)
        lastTick = t
        if (gap > 60) { pauseForSleep(); return }
        when (stage) {
            Stage.Countdown -> {
                val left = ceil(countEnds - t).toInt()
                if (left <= 0) { stage = Stage.Hold; if (withCamera) engine?.send("hold"); say("Hold.") }
                else if (left != count) { count = left; if (left <= 3) say("$left") }
            }
            Stage.Hold -> if (!withCamera) pose?.let { held = min(held + step, it.hold); if (held >= it.hold) completed() }
            Stage.Between -> if (t >= nextAt) open(index + 1)
            else -> {}
        }
    }

    private fun completed() {
        if (leaving) return
        completedPoses += 1
        if (index + 1 < plan.size) say("And rest.")
        advance()
    }

    fun choose(id: String) { engine?.send("programme", "id" to id) }

    fun remind(minutes: Int?, name: String, done: (Boolean) -> Unit) { reminders?.set(minutes, name, done) ?: done(minutes == null) }
    fun keep(fresh: Profile) {
        val first = profile == null
        if (first) page = Page.Week
        if (first || profile?.goal != fresh.goal) wanted = fresh.week
        profile = fresh; editing = null
        prefs.text("profile", fresh.text())
        if (fresh.reminder != null) remind(fresh.reminder, fresh.name) {}       // the notice carries the name
        engine?.send("library")
    }
    fun forget() { prefs.text("profile", null); remind(null, "") {}; profile = null; asking = Step.Welcome; page = Page.Week }

    /** Opens the week that fits the goal. A week already begun is left alone. */
    private fun followGoal() {
        val id = wanted ?: return; val library = library ?: return
        wanted = null
        if (library.programme.id != id && library.completed.isEmpty()) choose(id)
    }
    /** A rest day has nothing to hold, so the person says when it is over. */
    fun rested() {
        val id = library?.programme?.id ?: return
        engine?.send("day_done", "programme" to id, "day" to day); engine?.send("library")
        step(1)
    }
    val weekDone get() = library?.let { it.today == null && it.completed.isNotEmpty() } == true
    fun again() { library?.programme?.id?.let { engine?.send("programme", "id" to it, "again" to true) }; day = 0 }
    fun step(days: Int) { day = (day + days).coerceIn(0, (library?.programme?.days?.size ?: 1) - 1) }
    fun quit() { engine?.close(); engine = null }

    private fun openEngine() {
        engine = runCatching { connect(::receive) { engine = null; trouble = Trouble.Engine; if (practising) { close(); stage = Stage.Setup } } }.getOrElse { trouble = Trouble.Engine; null }
        engine?.send("library"); engine?.send("history")
    }

    fun reopenEngine() { trouble = null; if (engine == null) openEngine(); engine?.send("begin") }

    private fun receive(type: String, message: JsonObject) {
        when (type) {
            "library" -> {
                val pace = profile?.pace ?: 1.0
                val fresh = json.decodeFromJsonElement<Library>(message).let { all -> all.copy(poses = all.poses.mapValues { (_, p) -> if (pace == 1.0) p else p.copy(hold = maxOf(10.0, Math.round(p.hold * pace / 5) * 5.0)) }) }
                val first = library?.programme?.id != fresh.programme.id
                library = fresh
                if (first) day = fresh.today ?: 0
                followGoal()
            }
            "history" -> log = json.decodeFromJsonElement<List<LogRow>>(message["rows"]!!).reversed()
            "camera" -> if (opening) {
                opening = false
                if (message["ok"]!!.jsonPrimitive.boolean) go() else { camera(false); trouble = Trouble.NoCamera }
            }
            "slept" -> if (practising) pauseForSleep()
            "preview" -> if (cameraOn) { preview = Art.decode(Base64.getDecoder().decode(message["jpg"]!!.jsonPrimitive.content)); aspect = message["aspect"]!!.jsonPrimitive.float }
            "practice" -> if (cameraOn && stage != Stage.Between) json.decodeFromJsonElement<Practice>(message).let { live = it; follow(it) }
        }
    }

    private fun follow(message: Practice) {
        val seen = message.status == "OK"
        when (stage) {
            Stage.Ready -> if (!seen) seenSince = null else if (seenSince == null) seenSince = now() else if (now() - seenSince!! > 1.2) startCount(5, false)
            Stage.Countdown -> if (!seen && !countIsManual) { seenSince = null; stage = Stage.Ready }
            Stage.Hold -> { held = message.held; message.say?.let(::say); if (message.complete) completed() }
            else -> {}
        }
    }

    private fun say(text: String) { if (voice) speaker.say(text) }

    val wholeBody = "Step back until your whole body is in view."
    val correcting get() = stage == Stage.Hold && withCamera && live?.good != true
    val number get() = when (stage) { Stage.Countdown -> "$count"; Stage.Hold, Stage.Paused -> "${ceil((pose?.hold ?: 0.0) - held).toInt().coerceAtLeast(0)}"; else -> null }

    /** One short line, large enough to read from the mat. */
    val cue: String get() = when (stage) {
        Stage.Ready -> if (!withCamera) "Get into place" else if (live == null) "Finding you" else if (tracking) "Good, stay there" else "Step into view"
        Stage.Countdown -> "Get into the pose"
        Stage.Between -> "Rest"
        Stage.Paused -> if (trouble == Trouble.NoCamera) "No camera" else if (opening) "One moment" else "Paused"
        Stage.Hold -> when {
            !withCamera -> "Breathe"
            live?.status == "CAMERA_ERROR" -> "No picture from the camera"
            !tracking -> "Step back into view"
            live?.good == true -> "That’s it"
            else -> live?.checks?.firstOrNull { !it.ok && it.say != null }?.say ?: "Adjust the pose"
        }
        else -> ""
    }

    /** What a day holds, in one sentence. */
    fun detail(day: Day): String {
        val poses = day.poses.mapNotNull { library?.poses?.get(it) }
        if (poses.isEmpty()) return "Nothing to hold today. Rest is part of the week."
        return "${listed(poses.map { it.title })}. ${spoken(poses.sumOf { it.hold }).replaceFirstChar(Char::uppercase)} of holding."
    }

    val summary: String get() {
        val some = if (completedPoses < plan.size) " $completedPoses of ${plan.size} poses held to the end." else ""
        val held = (if (total < 1) "No time was counted." else if (withCamera) "You held good form for ${spoken(total)}." else "You practised for ${spoken(total)}, without the camera.") + some
        val next = library?.let { l -> l.today?.let { l.programme.days.getOrNull(it) } }
        return if (planDay == null || next == null) held else "$held${profile?.came?.let { " You came $it, and you showed up." } ?: ""} Next is ${next.label}, whenever you are ready."
    }
}

fun spoken(seconds: Double): String {
    val s = Math.round(seconds).toInt(); val m = s / 60; val r = s % 60
    val sec = "$r second${if (r == 1) "" else "s"}"; val min = "$m minute${if (m == 1) "" else "s"}"
    return if (m == 0) sec else if (r == 0) min else "$min $sec"
}

/** Seconds practised: good form where the camera checked it, otherwise the time on the timer. */
fun practised(row: LogRow) = if (row.mode != "timer") row.heldSeconds else
    runCatching { java.time.Duration.between(java.time.OffsetDateTime.parse(row.startedAt), java.time.OffsetDateTime.parse(row.endedAt)).toMillis() / 1000.0 }.getOrDefault(0.0)

/** What a logged pose says: form is only claimed when the camera checked it. */
fun said(row: LogRow): String {
    if (row.mode == "timer") return "${spoken(practised(row)).replaceFirstChar(Char::uppercase)} with the timer"
    return if (row.completed) "Held the full ${spoken(row.targetSeconds)}" else "Held ${spoken(row.heldSeconds)} of ${spoken(row.targetSeconds)}"
}

fun byDay(log: List<LogRow>): List<Pair<String, List<LogRow>>> {
    val format = java.time.format.DateTimeFormatter.ofPattern("EEEE d MMMM")
    return log.groupBy { row -> runCatching { java.time.OffsetDateTime.parse(row.timestamp).atZoneSameInstant(java.time.ZoneId.systemDefault()).format(format) }.getOrDefault("Earlier") }.toList()
}

/** One plain sentence about the last seven days. */
fun lastSevenDays(log: List<LogRow>, now: java.time.ZonedDateTime = java.time.ZonedDateTime.now()): String {
    val first = now.toLocalDate().minusDays(6)
    val recent = log.mapNotNull { row -> runCatching { java.time.OffsetDateTime.parse(row.timestamp).atZoneSameInstant(now.zone).toLocalDate() }.getOrNull()?.takeIf { it >= first }?.let { it to row } }
    val days = recent.map { it.first }.distinct().size
    return if (days == 0) "No practice in the last seven days." else "${spoken(recent.sumOf { practised(it.second) }).replaceFirstChar(Char::uppercase)} on $days ${if (days == 1) "day" else "days"} in the last week."
}
