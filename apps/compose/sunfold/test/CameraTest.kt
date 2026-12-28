package sunfold

import core.License
import core.RecordCopy
import core.Prefs
import core.Voice
import core.Link
import kotlinx.serialization.json.*
import kotlin.test.*

/** The camera must be off whenever the screen says so. A stand-in for the engine remembers the last camera command. */
class CameraTest {
    private var on = false
    private lateinit var answer: (String, JsonObject) -> Unit

    private val prefs = object : Prefs {
        override fun get(key: String, other: Boolean) = other
        override fun get(key: String, other: Int) = other
        override fun set(key: String, value: Boolean) {}
        override fun set(key: String, value: Int) {}
        override fun text(key: String): String? = null
        override fun text(key: String, value: String?) {}
    }
    private val silent = object : Voice {
        override fun say(text: String) {}
        override fun stop() {}
    }
    private var time = 1_000_000L
    private var record: String? = null
    private val model = model()
    private fun model(license: License? = License("sunfold", listOf(RecordCopy({ record }) { record = it })) { time }) = Model(true, prefs, silent, null, {}, license, { receive, _ ->
        answer = receive
        object : Link {
            override fun send(command: String, vararg fields: Pair<String, Any?>) { if (command == "camera") on = fields.toMap()["on"] as Boolean }
            override fun close() { on = false }
        }
    })

    private fun library() = answer("library", Json.parseToJsonElement("""{"programme":{"id":"w","title":"W","days":[{"label":"Day 1","poses":["a","b"]}]},"today":0,
            "poses":{"a":{"name":"A","hold":30.0,"view":"front","category":"standing"},"b":{"name":"B","hold":30.0,"view":"front","category":"standing"}}}""").jsonObject)

    @BeforeTest fun setUp() {
        library()
        model.begin(listOf("a", "b"), 0)
        model.start()
        assertTrue(on)
    }

    private fun opened() = answer("camera", buildJsonObject { put("ok", true) })

    @Test fun switchedOffWhileOpening() {
        model.withCamera = false
        assertFalse(on)
        opened()
        assertEquals(Stage.Setup, model.stage, "nothing starts by itself")
        model.start()
        assertTrue(model.practising)
        assertFalse(on)
    }

    @Test fun backWhileOpening() {
        model.stop(); opened()
        assertFalse(on); assertEquals(Stage.Off, model.stage)
    }

    @Test fun backAfterSwitchingOff() {
        model.withCamera = false; model.stop(); opened()
        assertFalse(on); assertEquals(Stage.Off, model.stage)
    }

    @Test fun sleepPausesUntilResumed() {
        opened(); answer("slept", JsonObject(emptyMap()))
        assertEquals(Stage.Paused, model.stage); assertFalse(on)
        model.togglePause(); opened(); assertTrue(on)
    }

    @Test fun endedTrialNeverCutsARunningPractice() {
        opened(); time += 8 * 86_400
        model.togglePause(); model.togglePause(); opened()
        assertEquals(Stage.Ready, model.stage); assertTrue(on)
        assertFalse(model.license!!.asking)
    }

    @Test fun endedTrialStartsNothingNew() {
        model.stop(); time += 8 * 86_400
        model.begin(listOf("a"))                          // a single pose, and a day of the week
        model.begin(listOf("a", "b"), 0)
        assertEquals(Stage.Off, model.stage); assertTrue(model.license!!.asking); assertFalse(on)
    }

    @Test fun trialEndingBeforeStartStopsTheStart() {
        model.stop(); model.begin(listOf("a"))
        time += 8 * 86_400
        model.withCamera = false
        model.start()
        assertEquals(Stage.Setup, model.stage); assertTrue(model.license!!.asking)
    }

    @Test fun phonesHaveNoTrial() {
        record = null
        val phone = model(null); library()
        phone.begin(listOf("a"))
        assertEquals(Stage.Setup, phone.stage); assertNull(record)
    }

    @Test fun pauseResumeAndEnd() {
        opened(); assertEquals(Stage.Ready, model.stage)
        model.togglePause(); assertFalse(on)
        model.togglePause(); opened(); assertTrue(on)
        model.stop(); assertFalse(on)
    }
}
