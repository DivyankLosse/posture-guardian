package sunfold

import core.*
import org.junit.jupiter.api.Assumptions.assumeTrue
import java.io.File
import kotlin.test.*

/** The cases of docs/design/trial-and-activation.md. Real keys are read from the sheet named by CARE_UP_KEYS and never printed. */
class LicenseTest {
    private val first = 1_000_000L
    private val day = 86_400L

    private fun key(app: String): String {
        val path = System.getenv("CARE_UP_KEYS")
        assumeTrue(path != null, "CARE_UP_KEYS is not set: the cases with a real key were skipped")
        // Found by fingerprint, not by name: the sheet keeps the name an app had when its keys were made.
        return File(path!!).readLines().map { it.split(",") }.first { it.size > 1 && validKey(it[1], app) }[1]
    }

    @Test fun table() {
        for (app in listOf("keel", "sunfold")) {
            fun at(now: Long, last: Long) = accessAt(now, first, last, null, app)
            assertEquals(Access.Trial(7), at(first, first))
            assertEquals(Access.Trial(7), at(first + 1, first))
            assertEquals(Access.Trial(6), at(first + day, first))
            assertEquals(Access.Trial(1), at(first + 7 * day - 1, first))
            assertEquals(Access.Ended, at(first + 7 * day, first))
            assertEquals(Access.Ended, at(first - 5 * day, first + 8 * day))
            assertEquals(Access.Trial(7), at(first - 5 * day, first))
        }
    }

    @Test fun realKeys() {
        for ((app, other) in listOf("keel" to "sunfold", "sunfold" to "keel")) {
            val own = key(app)
            val state = accessAt(first + 90 * day, first, first, own, app)
            assertTrue(state is Access.Active && state.ending == cleanKey(own).takeLast(5), "own key of $app")
            assertTrue(accessAt(first + 90 * day, first, first, key(other), app) == Access.Ended, "other app's key in $app")
            assertTrue(validKey(" " + own.lowercase().replace("-", "  ").replace('0', 'o').replace('1', 'l'), app), "typed loosely, $app")
        }
    }

    @Test fun cleaning() {
        assertEquals("AB01119Z", cleanKey(" ab-oIL1 9z!é "))
        assertFalse(validKey("00000-00000-00000-00000-00000", "keel"))
    }

    private class Box(var text: String? = null) { val place = RecordCopy({ text }) { text = it } }
    private fun record(first: Long, last: Long) = """{"first": $first, "last": $last, "key": null}"""

    @Test fun recordsAreJoinedAndTheClockCannotGoBack() {
        val a = Box(record(first + day, first + 8 * day)); val b = Box(record(first, first))
        assertEquals(Access.Ended, License("keel", listOf(a.place, b.place)) { first }.access)
        assertEquals(record(first, first + 8 * day).replace(" ", ""), a.text)
        assertEquals(a.text, b.text)
    }

    @Test fun unreadableCopiesAreIgnored() {
        val a = Box("not json"); val b = Box(record(first, first))
        assertEquals(Access.Trial(6), License("keel", listOf(a.place, b.place, RecordCopy({ error("denied") }) { error("denied") })) { first + day }.access)
        assertEquals(Access.Trial(7), License("keel", listOf(Box("{}").place)) { first }.access)
    }

    @Test fun lastIsSavedEveryHourAndAnUnknownKeyIsKept() {
        var now = first
        val box = Box("""{"first":$first,"last":$first,"key":"LATER"}""")
        val license = License("keel", listOf(box.place)) { now }
        now += 3599; license.refresh(); assertTrue("\"last\":$first," in box.text!!)
        now += 1; license.refresh(); assertTrue("\"last\":$now," in box.text!!)
        assertTrue("\"key\":\"LATER\"" in box.text!!)
        now = first + 8 * day; assertFalse(license.mayStart()); assertTrue(license.asking)
        now = first; assertEquals(Access.Ended, license.refresh())
    }

    @Test fun activating() {
        val own = key("sunfold")
        val box = Box(record(first, first + 8 * day))
        val license = License("sunfold", listOf(box.place)) { first }
        assertFalse(license.activate("00000-00000-00000-00000-00000"))
        assertTrue(license.activate(own.lowercase()))
        assertTrue(license.access is Access.Active && license.mayStart())
        assertTrue(License("sunfold", listOf(box.place)) { first }.access is Access.Active, "kept after a restart")
    }
}
