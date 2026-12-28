package sunfold

import androidx.compose.animation.*
import androidx.compose.animation.core.*
import androidx.compose.foundation.*
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.BasicTextField
import androidx.compose.foundation.text.KeyboardActions
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.SolidColor
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.platform.LocalFocusManager
import androidx.compose.ui.semantics.*
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.text.input.KeyboardCapitalization
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.unit.*
import core.*
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import kotlin.math.abs
import kotlin.math.min

/** The first meeting, and later the place to change one answer ([only]). The sun climbs with every answer. */
@Composable fun GettingStarted(model: Model, only: Step?, onBack: @Composable (Boolean, () -> Unit) -> Unit = { _, _ -> }) = BoxWithConstraints(Modifier.fillMaxSize()) {
    val w = maxWidth; val h = maxHeight; val wide = w > h; val low = wide && h < 500.dp
    var answers by remember { mutableStateOf(model.profile ?: Profile()) }
    var refused by remember { mutableStateOf(false) }
    val step = only ?: model.asking
    val steps = Step.entries.filter { it != Step.Reminder || model.canRemind }

    fun back() { if (only != null) model.editing = null else model.asking = steps[(steps.indexOf(step) - 1).coerceAtLeast(0)] }
    fun onward() {
        answers = answers.tidy
        if (only != null || step == Step.Plan) model.keep(answers) else model.asking = steps[steps.indexOf(step) + 1]
    }
    fun next() {
        if (step != Step.Reminder) onward()
        else if (refused) { answers = answers.copy(reminder = null); onward() }
        else model.remind(answers.reminder, answers.name) { if (it) onward() else refused = true }
    }
    onBack(only != null || step != Step.Welcome, ::back)

    Scene(step, w, h, wide, low)
    val turn: AnimatedContentTransitionScope<Step>.() -> ContentTransform = {
        // The old words leave before the new ones arrive, so they never lie on each other.
        (fadeIn(tween(250, 180)) togetherWith fadeOut(tween(150))).using(null)
    }
    AnimatedContent(step, Modifier.fillMaxSize(), turn) { shown ->
        BoxWithConstraints(Modifier.fillMaxSize().windowInsetsPadding(WindowInsets.safeDrawing)) {
            val room = maxHeight; val across = maxWidth
            // The heading is large already and stands on the drawing, so it grows only a little. The answers grow with the phone's text size.
            val density = LocalDensity.current
            val heading = @Composable { m: Modifier, size: TextUnit -> CompositionLocalProvider(LocalDensity provides Density(density.density, min(density.fontScale, 1.15f))) { Heading(model, shown, only, answers, size, m, ::back) } }
            val panel = @Composable { m: Modifier ->
                Panel(model, shown, only, answers, refused, m, { answers = it; refused = false }, ::next)
            }
            if (low) Row(Modifier.fillMaxSize().verticalScroll(rememberScrollState()).heightIn(min = room).padding(12.dp, 8.dp), Arrangement.SpaceBetween, Alignment.CenterVertically) {
                // a phone on its side: question, instructor, answers
                heading(Modifier.width(across * 0.33f).align(Alignment.Top), 34.sp); panel(Modifier.width(across * 0.46f))
            } else Box(Modifier.fillMaxSize().verticalScroll(rememberScrollState()), if (wide) Alignment.TopStart else Alignment.TopCenter) {
                Column(Modifier.then(if (wide) Modifier.padding(start = 64.dp, top = min(room.value * 0.11f, 84f).dp, bottom = 16.dp).width(440.dp) else Modifier.heightIn(min = room).widthIn(max = 592.dp).padding(16.dp, 4.dp, 16.dp, 14.dp)), if (wide) Arrangement.spacedBy(22.dp) else Arrangement.SpaceBetween) {
                    heading(Modifier, if (wide) 46.sp else 38.sp)
                    if (!wide) Spacer(Modifier.height(if (shown == Step.Welcome) 290.dp else if (density.fontScale > 1.3f) 60.dp else 160.dp))
                    panel(Modifier.fillMaxWidth())
                }
            }
        }
    }
}

@Composable private fun Scene(step: Step, w: Dp, h: Dp, wide: Boolean, low: Boolean) {
    val i = step.ordinal; val part = i / 6f
    // The pictures of a sky are opened in the background and only then shown.
    val wanted = Sky.name(i, LocalDark.current)
    var tone by remember { mutableStateOf<String?>(null) }
    LaunchedEffect(wanted) { withContext(Dispatchers.Default) { warm(wanted); Art.picture("concept-welcome-v2.webp") }; tone = wanted }
    val shown = tone
    SkyView(shown ?: wanted)
    Sun(Place(w.value * if (wide) 0.56f + part * 0.3f else 0.2f + part * 0.62f, h.value * if (wide) 0.5f - part * 0.32f else 0.44f - part * 0.28f, if (wide) 110f else 96f), true, shown ?: wanted)
    if (shown != null) {
        val k = if (wide) maxOf(h.value / 790, w.value / 1480) else min(w.value / 540, h.value / 1150); val view = w.value / k
        val camera = min(120f + i * 180, maxOf(Ground.END - view, 0f))
        val lift = animateDpAsState(if (wide) 0.dp else h * if (step == Step.Welcome) 0.16f else 0.3f, if (LocalStill.current) snap() else spring(1f, 60f))
        Box(Modifier.clearAndSetSemantics {}) { Hills(shown, camera, k, lift.value, person = Person("welcome-v2", view * if (low) 0.44f else if (wide) 0.74f else 0.76f, 452f, 0.36f, 1.5f, -4f, true)) }
    }
}

@Composable private fun Heading(model: Model, step: Step, only: Step?, answers: Profile, size: TextUnit, modifier: Modifier, back: () -> Unit) = Column(modifier.padding(horizontal = 8.dp), Arrangement.spacedBy(8.dp)) {
    val words = Questions.all
    if (step == Step.Welcome) Box(Modifier.height(48.dp), Alignment.CenterStart) { Title(AppInfo.sunfold, 22.sp) }
    else Row(Modifier.heightIn(min = 48.dp).clip(RoundedCornerShape(12.dp)).clickable(role = Role.Button, onClick = back).padding(end = 12.dp), Arrangement.spacedBy(4.dp), Alignment.CenterVertically) {
        Icon(Glyph.Back, 18.dp); Words(if (only == null) "Back" else "Cancel", 15.sp, weight = FontWeight.Medium)
    }
    val (title, text) = when (step) {
        Step.Welcome -> words.welcome.title to words.welcome.text
        Step.Goal -> words.goal.title to words.goal.text
        Step.Experience -> words.experience.title to words.experience.text
        Step.About -> words.about.title to words.about.text
        Step.Reminder -> words.reminder.title to words.reminder.text
        Step.Sign -> words.sign.title to words.sign.text
        Step.Plan -> (if (answers.name.isEmpty()) words.plan.title else "${words.plan.title}, ${answers.name}") to ""
    }
    Title(title, size, Modifier.semantics { heading() }, 1.05f)
    if (text.isNotEmpty()) Title(text, 20.sp, if (step == Step.Welcome) Modifier else Modifier.widthIn(max = 210.dp), 1.25f)
}

@Composable private fun Panel(model: Model, step: Step, only: Step?, answers: Profile, refused: Boolean, modifier: Modifier, change: (Profile) -> Unit, next: () -> Unit) {
    val words = Questions.all
    val ready = when (step) {
        Step.Goal -> answers.goal != null
        Step.Experience -> answers.experience != null
        Step.Sign -> answers.name.isNotBlank() && (!answers.mayGiveEmail || answers.emailLooksRight)
        else -> true
    }
    val bare = step == Step.Welcome
    Column(modifier.clip(RoundedCornerShape(if (bare) 0.dp else 30.dp)).background(if (bare) Color.Transparent else SunfoldColor.card).padding(if (bare) 0.dp else 14.dp)) {
        when (step) {
            Step.Welcome -> {}
            Step.Goal -> for (o in words.goal.options) Answer(o.title, o.text, o.id == answers.goal) { change(answers.copy(goal = o.id)) }
            Step.Experience -> for (o in words.experience.options) Answer(o.title, o.text, o.id == answers.experience) { change(answers.copy(experience = o.id)) }
            Step.About -> Column(Modifier.padding(8.dp), Arrangement.spacedBy(18.dp)) {
                Chips(words.about.age, answers.age) { change(answers.copy(age = it)) }
                Chips(words.about.gender, answers.gender) { change(answers.copy(gender = it)) }
            }
            Step.Reminder -> ReminderTimes(answers.reminder, refused) { change(answers.copy(reminder = it)) }
            Step.Sign -> Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                Field(words.sign.name, answers.name, false, !answers.mayGiveEmail, { if (ready) next() }) { change(answers.copy(name = it)) }
                if (answers.mayGiveEmail) {
                    Field(words.sign.email, answers.email, true, true, { if (ready) next() }) { change(answers.copy(email = it)) }
                    if (!answers.emailLooksRight) Words(words.sign.wrong, 15.sp, Modifier.padding(horizontal = 8.dp), color = SunfoldColor.ember)
                }
            }
            Step.Plan -> {
                Title(model.planned(answers), 21.sp, Modifier.padding(8.dp, 10.dp, 8.dp, 0.dp), 1.3f)
                Words(words.plan.care, 14.sp, Modifier.padding(8.dp, 14.dp), color = SunfoldColor.ink2)
            }
        }
        val label = when {
            only != null -> "Save"
            step == Step.Welcome -> words.welcome.button
            step == Step.About && answers.age == null && answers.gender == null -> "Skip"
            step == Step.Sign -> words.sign.button
            step == Step.Plan -> words.plan.button
            else -> "Continue"
        }
        Main(label, Modifier.padding(top = if (bare) 0.dp else 12.dp).fillMaxWidth(), ready, next)
    }
}

@Composable private fun Answer(title: String, text: String?, on: Boolean, pick: () -> Unit) = Row(
    Modifier.fillMaxWidth().heightIn(min = 56.dp).clip(RoundedCornerShape(18.dp)).background(if (on) SunfoldColor.tone else Color.Transparent).clickable(role = Role.RadioButton, onClick = pick).semantics { selected = on }.padding(14.dp, 8.dp),
    Arrangement.spacedBy(12.dp), Alignment.CenterVertically) {
    Column(Modifier.weight(1f), Arrangement.spacedBy(2.dp)) { Words(title, 17.sp, weight = FontWeight.Medium); if (text != null) Words(text, 15.sp, color = SunfoldColor.ink2) }
    Box(Modifier.size(22.dp).clip(CircleShape).then(if (on) Modifier.background(SunfoldColor.ember) else Modifier.border(1.5.dp, SunfoldColor.ink2, CircleShape)), Alignment.Center) { if (on) Icon(Glyph.Tick, 16.dp, SunfoldColor.card) }
}

@Composable private fun Chips(choice: Questions.Choice, value: String?, change: (String?) -> Unit) = Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
    Words(choice.title, 17.sp, weight = FontWeight.SemiBold)
    FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
        for (option in choice.options) { val on = option == value; Pill(option, on, SunfoldColor.button, SunfoldColor.onButton, size = 16.sp, height = 46.dp, weight = if (on) FontWeight.SemiBold else FontWeight.Normal, chosen = on, idle = SunfoldColor.tone) { change(if (on) null else option) } }
    }
}

@Composable private fun ReminderTimes(chosen: Int?, refused: Boolean, change: (Int?) -> Unit) {
    val page = Questions.all.reminder
    val near = chosen?.let { at -> page.options.filter { it.minutes != null }.minBy { abs(it.minutes!! - at) }.id }
    for (o in page.options) { val on = if (o.minutes == null) chosen == null else o.id == near; Answer(o.title, o.minutes?.let { clock(if (on) chosen!! else it) }, on) { change(o.minutes) } }
    if (chosen != null) Row(Modifier.fillMaxWidth().padding(14.dp, 6.dp, 6.dp, 0.dp), Arrangement.spacedBy(6.dp), Alignment.CenterVertically) {
        Words("Exact time", 17.sp, Modifier.weight(1f))
        StepButton("−", "15 minutes earlier") { change((chosen + 1425) % 1440) }
        Words(clock(chosen), 17.sp, Modifier.widthIn(min = 76.dp).semantics { liveRegion = LiveRegionMode.Polite }, weight = FontWeight.Medium, align = androidx.compose.ui.text.style.TextAlign.Center)
        StepButton("+", "15 minutes later") { change((chosen + 15) % 1440) }
    }
    if (refused) Words(page.refused, 15.sp, Modifier.padding(14.dp, 8.dp))
}
@Composable private fun StepButton(sign: String, label: String, click: () -> Unit) = Box(Modifier.size(48.dp).clip(CircleShape).background(SunfoldColor.tone).clickable(role = Role.Button, onClick = click).clearAndSetSemantics { contentDescription = label; role = Role.Button; onClick { click(); true } }, Alignment.Center) { Words(sign, 22.sp) }

@Composable private fun Field(label: String, value: String, email: Boolean, last: Boolean, done: () -> Unit, change: (String) -> Unit) {
    val focus = LocalFocusManager.current
    BasicTextField(value, { change(it.take(120)) }, Modifier.fillMaxWidth().semantics { contentDescription = label }, textStyle = TextStyle(SunfoldColor.ink, 17.sp), singleLine = true, cursorBrush = SolidColor(SunfoldColor.ember),
        keyboardOptions = KeyboardOptions(if (email) KeyboardCapitalization.None else KeyboardCapitalization.Words, autoCorrectEnabled = false, keyboardType = if (email) KeyboardType.Email else KeyboardType.Text, imeAction = if (last) ImeAction.Done else ImeAction.Next),
        keyboardActions = KeyboardActions(onDone = { focus.clearFocus(); done() })) { inner ->
        Box(Modifier.heightIn(min = 54.dp).clip(RoundedCornerShape(18.dp)).background(SunfoldColor.tone).padding(horizontal = 16.dp), Alignment.CenterStart) { if (value.isEmpty()) Words(label, 17.sp, Modifier.clearAndSetSemantics {}, color = SunfoldColor.ink2); inner() }
    }
}

/** Everything the person told us, each line open to change. */
@Composable fun ProfilePage(model: Model, modifier: Modifier = Modifier) {
    val profile = model.profile ?: return
    val words = Questions.all
    var deleting by remember { mutableStateOf(false) }
    Column(modifier.widthIn(max = 620.dp).fillMaxWidth()) {
        Title(profile.name, 52.sp, Modifier.semantics { heading() })
        Title((profile.came?.let { "You came $it. " } ?: "") + lastSevenDays(model.log), 21.sp, Modifier.padding(top = 6.dp, bottom = 26.dp), 1.3f)
        Line("What brings you here", words.goal.options.firstOrNull { it.id == profile.goal }?.title) { model.editing = Step.Goal }
        Line("Experience", words.experience.options.firstOrNull { it.id == profile.experience }?.title) { model.editing = Step.Experience }
        if (model.canRemind) Line("Daily reminder", profile.reminder?.let(::clock) ?: "Off") { model.editing = Step.Reminder }
        SwitchRow("Spoken guidance", "Cues and the countdown, read aloud", model.voice) { model.voice = it }
        Line("Age and gender", listOfNotNull(profile.age, profile.gender).joinToString().ifEmpty { null }) { model.editing = Step.About }
        Line("Name and email", profile.email.ifEmpty { profile.name }) { model.editing = Step.Sign }
        Box(Modifier.fillMaxWidth().height(1.dp).background(SunfoldColor.line))
        model.license?.let { license ->
            Row(Modifier.fillMaxWidth().heightIn(min = 66.dp).padding(vertical = 8.dp), Arrangement.spacedBy(12.dp), Alignment.CenterVertically) {
                Column(Modifier.weight(1f), Arrangement.spacedBy(2.dp)) { Words("Activation", 15.sp, color = SunfoldColor.ink2); Words(license.line, 17.sp, weight = FontWeight.Medium) }
                if (license.access !is Access.Active) Pill("Enter key", false, SunfoldColor.button, SunfoldColor.onButton, size = 16.sp, height = 48.dp, side = 20.dp, idle = SunfoldColor.tone) { license.asking = true }
            }
        }
        Words(words.plan.care, 14.sp, Modifier.padding(vertical = 18.dp), color = SunfoldColor.ink2)
        if (!deleting) Box(Modifier.heightIn(min = 48.dp).clickable(role = Role.Button) { deleting = true }, Alignment.CenterStart) { Words("Delete my profile", 17.sp, weight = FontWeight.Medium, color = SunfoldColor.ember) }
        else {
            Words("Your name, email, answers and reminder are removed from this device. Your practice log stays.", 16.sp, Modifier.padding(bottom = 12.dp))
            Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                Pill("Delete", true, SunfoldColor.ember, SunfoldColor.card, size = 16.sp, height = 48.dp, side = 24.dp, weight = FontWeight.SemiBold) { model.forget() }
                Pill("Keep it", false, SunfoldColor.button, SunfoldColor.onButton, size = 16.sp, height = 48.dp, side = 24.dp, idle = SunfoldColor.tone) { deleting = false }
            }
        }
    }
}

@Composable private fun Line(title: String, value: String?, open: () -> Unit) = Column(Modifier.clickable(role = Role.Button, onClickLabel = "Change", onClick = open)) {
    Box(Modifier.fillMaxWidth().height(1.dp).background(SunfoldColor.line))
    Row(Modifier.fillMaxWidth().heightIn(min = 66.dp).padding(vertical = 8.dp), Arrangement.spacedBy(12.dp), Alignment.CenterVertically) {
        Column(Modifier.weight(1f), Arrangement.spacedBy(2.dp)) { Words(title, 15.sp, color = SunfoldColor.ink2); Words(value ?: "Not given", 17.sp, weight = FontWeight.Medium) }
        Icon(Glyph.Forward, 18.dp, SunfoldColor.ink2)
    }
}
