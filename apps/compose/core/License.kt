package core

import androidx.compose.runtime.*
import kotlinx.serialization.json.*
import java.security.MessageDigest
import kotlin.math.max

// The seven-day trial and the activation key. The rules are in docs/design/trial-and-activation.md.

sealed interface Access {
    data class Trial(val days: Int) : Access
    data object Ended : Access
    data class Active(val ending: String) : Access
}

private const val DAY = 86_400L
const val KEY_LENGTH = 25

fun cleanKey(typed: String) = typed.uppercase().replace('O', '0').replace('I', '1').replace('L', '1').filter { it in 'A'..'Z' || it in '0'..'9' }

fun validKey(typed: String, app: String): Boolean {
    val key = cleanKey(typed)
    if (key.length != KEY_LENGTH) return false
    val print = MessageDigest.getInstance("SHA-256").digest("$app:$key".toByteArray()).joinToString("") { "%02x".format(it) }
    return print in AppInfo.keys.getValue(app)
}

fun accessAt(now: Long, first: Long, last: Long, key: String?, app: String): Access {
    if (key != null && validKey(key, app)) return Access.Active(cleanKey(key).takeLast(5))
    val left = first + AppInfo.trialDays * DAY - max(now, last)
    return if (left > 0) Access.Trial(((left + DAY - 1) / DAY).toInt().coerceAtMost(AppInfo.trialDays)) else Access.Ended
}

/** One copy of the record: a file, or the system's settings store. */
class RecordCopy(val read: () -> String?, val write: (String) -> Unit)

/** The record of one app, kept in [places]. [app] is "keel" or "sunfold" and never changes with the name. */
class License(private val app: String, private val places: List<RecordCopy>, private val clock: () -> Long = { System.currentTimeMillis() / 1000 }) {
    val name = if (app == "keel") AppInfo.keel else AppInfo.sunfold
    private val first: Long
    private var last: Long
    private var key: String?
    private var saved = 0L
    var access by mutableStateOf<Access>(Access.Ended); private set
    /** The activation dialog is on screen. */
    var asking by mutableStateOf(false)

    init {
        val records = places.mapNotNull { place ->
            runCatching {
                val record = Json.parseToJsonElement(place.read()!!).jsonObject
                Triple(record.getValue("first").jsonPrimitive.long, record.getValue("last").jsonPrimitive.long, record["key"]?.jsonPrimitive?.contentOrNull)
            }.getOrNull()
        }
        val now = clock()
        first = records.minOfOrNull { it.first } ?: now
        last = max(records.maxOfOrNull { it.second } ?: now, now)
        // A key this build does not know is still kept, for the build that does.
        val keys = records.mapNotNull { it.third }
        key = keys.firstOrNull { validKey(it, app) } ?: keys.firstOrNull()
        save()
        access = accessAt(now, first, last, key, app)
    }

    fun refresh(): Access {
        val now = clock()
        last = max(last, now)
        val fresh = accessAt(now, first, last, key, app)
        // An end is saved at once, or setting the clock back would bring the last hour of the trial back.
        if (last - saved >= 3600 || fresh == Access.Ended && access != fresh) save()
        access = fresh
        return access
    }

    /** Whether a new session may start. If not, the dialog opens. */
    fun mayStart() = (refresh() != Access.Ended).also { if (!it) asking = true }

    fun activate(typed: String): Boolean {
        if (!validKey(typed, app)) return false
        key = cleanKey(typed)
        save()
        refresh()
        return true
    }

    val line get() = when (val now = access) {
        is Access.Active -> "Activated, key ending ${now.ending}"
        is Access.Trial -> if (now.days == 1) "Last day of your trial" else "${now.days} days left in your trial"
        Access.Ended -> "Your trial has ended"
    }

    private fun save() {
        saved = last
        val record = buildJsonObject { put("first", first); put("last", last); put("key", key) }.toString()
        for (place in places) runCatching { place.write(record) }
    }
}
