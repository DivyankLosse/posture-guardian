package sunfold

import core.AppInfo
import core.Art
import kotlinx.serialization.Serializable
import kotlinx.serialization.json.Json
import java.time.LocalTime
import java.time.format.DateTimeFormatter
import java.time.format.FormatStyle

/** The wording of the first questions, shared by every platform (apps/design/onboarding.json). */
@Serializable data class Questions(val welcome: Page, val goal: Page, val experience: Page, val about: About, val reminder: Page, val sign: Page, val plan: Page) {
    @Serializable data class Option(val id: String, val title: String, val text: String? = null, val week: String? = null, val came: String? = null, val pace: Double = 1.0, val minutes: Int? = null)
    @Serializable data class Page(val title: String, val text: String = "", val button: String = "", val options: List<Option> = emptyList(), val refused: String = "", val name: String = "", val email: String = "", val wrong: String = "", val care: String = "")
    @Serializable data class Choice(val title: String, val options: List<String>)
    @Serializable data class About(val title: String, val text: String, val age: Choice, val gender: Choice)
    companion object { val all: Questions by lazy { Json { ignoreUnknownKeys = true }.decodeFromString(Art.read("onboarding.json")!!.decodeToString().replace("Sunfold", AppInfo.sunfold)) } }
}

private val email = Regex("[^@\\s]+@[^@\\s]+\\.[^@\\s]+")

/** What the person told us. It is kept on this device; nothing sends it anywhere. [reminder] is in minutes after midnight, or null for none. */
@Serializable data class Profile(val name: String = "", val email: String = "", val goal: String? = null, val experience: String? = null, val age: String? = null, val gender: String? = null, val reminder: Int? = null) {
    private val chosen get() = Questions.all.goal.options.firstOrNull { it.id == goal }
    val week get() = chosen?.week
    val came get() = chosen?.came
    val pace get() = Questions.all.experience.options.firstOrNull { it.id == experience }?.pace ?: 1.0
    /** Children are not asked for an email. */
    val mayGiveEmail get() = age != Questions.all.about.age.options[0]
    val tidy get() = copy(name = name.trim(), email = if (mayGiveEmail) email.trim() else "")
    val emailLooksRight get() = tidy.email.isEmpty() || email(tidy.email)
    private fun email(text: String) = sunfold.email.matches(text)

    fun text() = Json.encodeToString(serializer(), this)
    companion object { fun read(text: String?) = text?.let { runCatching { Json { ignoreUnknownKeys = true }.decodeFromString(serializer(), it) }.getOrNull() } }
}

enum class Step { Welcome, Goal, Experience, About, Reminder, Sign, Plan }

/** One notice a day from the system, also while the app is closed. */
interface Reminders {
    /** [done] hears false when the person or the system refuses. Null switches the notice off. */
    fun set(minutes: Int?, name: String, done: (Boolean) -> Unit)
}

fun clock(minutes: Int): String = LocalTime.of(minutes / 60, minutes % 60).format(DateTimeFormatter.ofLocalizedTime(FormatStyle.SHORT))
fun reminderTitle(name: String) = if (name.isEmpty()) "Time to practise" else "Time to practise, $name"
const val REMINDER_TEXT = "Your next day is waiting. A few minutes is enough."

/** "Good evening, Maya" */
val Model.greeting: String get() {
    val part = when (LocalTime.now().hour) { in 5..11 -> "Good morning"; in 12..17 -> "Good afternoon"; else -> "Good evening" }
    return profile?.name?.takeIf { it.isNotEmpty() }?.let { "$part, $it" } ?: part
}
val Model.wellDone get() = profile?.name?.takeIf { it.isNotEmpty() }?.let { "Well done, $it" } ?: "Well done"

/** The week, the holds and the reminder, in plain sentences. */
fun Model.planned(profile: Profile): String {
    val library = library ?: return "Your week is being prepared."
    val week = library.programmes.firstOrNull { it.id == profile.week } ?: library.programmes.first()
    return (if (library.completed.isEmpty()) "${week.title}. ${week.blurb}" else "You carry on with ${library.programme.title}, where you left off.") +
        (if (profile.pace < 1) " Your holds start shorter. You can lengthen them in your profile." else "") +
        (profile.reminder?.let { " ${AppInfo.sunfold} will remind you at ${clock(it)}." } ?: "")
}
