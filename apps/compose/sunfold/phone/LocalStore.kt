package sunfold

import core.Link
import kotlinx.serialization.json.*
import java.io.File
import java.time.Instant
import java.time.temporal.ChronoUnit

/**
 * Does on the phone what the engine helper does on a computer, except for checking poses.
 * The files have the same form as the computer's, so a later version can share code with it.
 */
class LocalStore(library: String, private val folder: File, private val receive: (String, JsonObject) -> Unit) : Link {
    private val all = Json.parseToJsonElement(library).jsonObject
    private val programmes = all["programmes"]!!.jsonArray.map { it.jsonObject }
    private val progress = File(folder, "programme_progress.json")
    private val log = File(folder, "practice_log.jsonl")

    private var chosen = programmes[0].text("id")
    private var done = setOf<Int>()

    init {
        runCatching { Json.parseToJsonElement(progress.readText()).jsonObject }.getOrNull()?.let { saved ->
            saved["programme_id"]?.jsonPrimitive?.contentOrNull?.takeIf { id -> programmes.any { it.text("id") == id } }?.let { id ->
                chosen = id
                done = (saved["completed_days"] as? JsonArray)?.mapNotNull { it.jsonPrimitive.intOrNull?.takeIf { day -> day >= 0 } }?.toSet() ?: emptySet()
            }
        }
    }

    private fun JsonObject.text(key: String) = getValue(key).jsonPrimitive.content

    override fun send(command: String, vararg fields: Pair<String, Any?>) {
        val message = fields.toMap()
        when (command) {
            "library" -> library()
            "programme" -> { val id = message["id"] as String; if (id != chosen || message["again"] == true) { chosen = id; done = emptySet(); save() }; library() }
            "day_done" -> { done += message["day"] as Int; save() }
            "timed" -> timed(message["id"] as String, message["seconds"] as Double)
            "history" -> receive("history", buildJsonObject { put("rows", JsonArray(rows().takeLast(200))) })
        }
    }

    private fun library() {
        val programme = programmes.first { it.text("id") == chosen }
        val today = programme["days"]!!.jsonArray.indices.firstOrNull { it !in done }
        receive("library", buildJsonObject {
            put("programme", programme); put("poses", all["poses"]!!); put("programmes", JsonArray(programmes)); put("today", today)
            putJsonArray("completed") { done.sorted().forEach { add(it) } }
        })
    }

    /** Written beside the old file and then exchanged, so a phone that switches off never leaves half a file. */
    private fun save() {
        val fresh = File(folder, "programme_progress.json.tmp")
        fresh.writeText(buildJsonObject { put("programme_id", chosen); putJsonArray("completed_days") { done.sorted().forEach { add(it) } } }.toString())
        fresh.renameTo(progress)
    }

    private fun rows() = runCatching { log.readLines() }.getOrDefault(emptyList()).mapNotNull { runCatching { Json.parseToJsonElement(it).jsonObject }.getOrNull() }

    private fun timed(id: String, seconds: Double) {
        val pose = all["poses"]!!.jsonObject[id]?.jsonObject ?: return
        val ended = Instant.now()
        log.appendText(buildJsonObject {
            put("timestamp", "$ended"); put("pose_id", id); put("display_name", pose["name"]!!); put("held_seconds", 0.0); put("target_seconds", pose["hold"]!!); put("completed", false)
            put("started_at", "${ended.minus((seconds * 1000).toLong(), ChronoUnit.MILLIS)}"); put("ended_at", "$ended"); put("mode", "timer")
        }.toString() + "\n")
    }

    override fun close() {}
}
