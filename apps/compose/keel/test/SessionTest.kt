package keel

import core.License
import core.Link
import core.RecordCopy
import kotlinx.serialization.json.*
import kotlin.test.*

/** Care Up's model with a made-up engine: what an ended trial stops, and what it leaves alone. */
class SessionTest {
    private lateinit var answer: (String, JsonObject) -> Unit
    private val sent = mutableListOf<String>()
    private var time = 1_000_000L
    private var record: String? = null
    private val model = Model(License("keel", listOf(RecordCopy({ record }) { record = it })) { time }, { receive, _ ->
        answer = receive
        object : Link {
            override fun send(command: String, vararg fields: Pair<String, Any?>) { sent += command }
            override fun close() {}
        }
    }) { _, _ -> }

    private fun camera(ok: Boolean = true) = answer("camera", buildJsonObject { put("ok", ok) })
    private fun state(engine: String, start: Double?, failure: String? = null) = answer("state", buildJsonObject {
        put("engine_state", engine); put("tracking", "ok"); put("failure", failure); putJsonObject("session") { put("start", start) }
    })
    private fun watching() { model.begin(); camera(); state("calibrating", null); state("running", 5.0); assertEquals(Phase.Watching, model.phase) }
    private fun endTrial() { time += 8 * 86_400 }

    @Test fun theEngineLearnsTheSensitivityFirst() {
        assertEquals(listOf("sensitivity", "history"), sent)
        model.sensitivity = 80; model.sensitivity = 80
        assertEquals(2, sent.count { it == "sensitivity" })
    }

    @Test fun endedTrialStartsNothing() {
        endTrial(); model.begin()
        assertEquals(Phase.Welcome, model.phase); assertTrue(model.license.asking); assertFalse("start" in sent)
    }

    @Test fun failedTeachAgainCarriesOnAfterTheTrial() {
        watching(); endTrial()
        model.recalibrate(); state("idle", 5.0, "no_person"); assertEquals(Phase.CalibrationFailed, model.phase)
        sent.clear(); model.begin(); camera()
        assertEquals(Phase.Calibrating, model.phase); assertTrue("recalibrate" in sent); assertFalse("start" in sent); assertFalse(model.license.asking)
    }

    @Test fun pausedSessionWithoutCameraCarriesOnAfterTheTrial() {
        watching(); model.togglePause(); endTrial()
        model.togglePause(); camera(false); assertEquals(Phase.NoCamera, model.phase)
        sent.clear(); model.begin(); camera()
        assertEquals(Phase.Watching, model.phase); assertTrue("resume" in sent); assertFalse(model.license.asking)
    }

    @Test fun firstCalibrationThatFailsNeedsTheTrial() {
        model.begin(); camera(); state("idle", null, "no_person"); endTrial()
        model.begin(); assertTrue(model.license.asking)
    }

    @Test fun historyStillAnswersAfterTheSessionIsSaved() {
        val empty = buildJsonObject { putJsonArray("rows") {}; putJsonArray("reports") {} }
        watching(); model.end()
        answer("history", empty)                      // an earlier question, answered before the session was saved
        sent.clear(); answer("summary", buildJsonObject { putJsonObject("session") { put("start", 5.0) } })
        assertEquals(listOf("history"), sent)
        answer("history", empty)                      // this one closes the finished engine
        sent.clear(); model.sensitivity = 60; assertEquals(emptyList(), sent)
        model.askHistory(); assertEquals(listOf("sensitivity", "history"), sent)
        assertEquals(Phase.Ended, model.phase)
        sent.clear(); watching()                      // a new session starts while the helper opened for the history is still there
        assertEquals(1, sent.count { it == "start" }); answer("history", empty)
        sent.clear(); model.sensitivity = 50; assertEquals(listOf("sensitivity"), sent)
    }
}
