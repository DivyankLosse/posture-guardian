package sunfold

import androidx.compose.animation.*
import androidx.compose.animation.core.*
import androidx.compose.foundation.*
import androidx.compose.foundation.gestures.*
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyRow
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.lazy.rememberLazyListState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.ExperimentalComposeUiApi
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.*
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.*
import androidx.compose.ui.input.key.*
import androidx.compose.ui.input.pointer.*
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.semantics.*
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.*
import androidx.compose.ui.window.Popup
import core.*
import kotlinx.coroutines.delay
import kotlin.math.abs
import kotlin.math.max
import kotlin.math.min
import kotlin.math.roundToInt

private fun inSky(model: Model) = model.questions != null || model.stage == Stage.Finished || (model.stage == Stage.Off && model.page == Page.Week)
@Composable private fun tone(model: Model) = Sky.name(model.questions?.let { (model.editing ?: model.asking).ordinal } ?: if (model.stage == Stage.Finished) 6 else model.day, LocalDark.current)
@Composable fun barColour(model: Model) = if (inSky(model)) Sky.tones.getValue(tone(model)).let { it.of(it.sk1) } else SunfoldColor.bg

fun keys(event: KeyEvent, model: Model): Boolean {
    if (event.type != KeyEventType.KeyDown) return false
    // With the dialog open everything goes to its field, except Escape.
    if (model.license?.asking == true) return (event.key == Key.Escape).also { if (it) model.license.asking = false }
    val away = model.stage == Stage.Off; val practice = model.practising && model.stage != Stage.Setup
    if (model.questions != null) { if (event.key != Key.Escape || model.editing == null) return false; model.editing = null; return true }
    when {
        event.isCtrlPressed || event.isMetaPressed -> if (away && event.key in listOf(Key.One, Key.Two, Key.Three, Key.Four)) model.page = Page.entries[listOf(Key.One, Key.Two, Key.Three, Key.Four).indexOf(event.key)] else return false
        away && model.page == Page.Week && event.key == Key.DirectionLeft -> model.step(-1)
        away && model.page == Page.Week && event.key == Key.DirectionRight -> model.step(1)
        practice && event.key == Key.Spacebar -> model.togglePause()
        practice && event.key == Key.DirectionRight -> model.advance()
        practice && event.key == Key.S && model.withCamera && drawing(model.poseId) != null -> model.swapped = !model.swapped
        practice && event.key == Key.V -> model.voice = !model.voice
        practice && event.key == Key.Enter && model.stage == Stage.Ready -> model.startCount(if (model.withCamera) 10 else 5, true)
        model.practising && event.key == Key.Escape -> model.stop()
        else -> return false
    }
    return true
}

@Composable fun Root(model: Model) = CompositionLocalProvider(LocalInk provides SunfoldColor.ink) {
    Crossfade(model.questions, animationSpec = tween(if (LocalStill.current) 0 else 500)) { if (it != null) GettingStarted(model, it.takeIf { step -> step != Step.Welcome }) else Screens(model) }
}

@Composable private fun Screens(model: Model) {
    LaunchedEffect(model.practising) { while (model.practising) { delay(100); model.tick() } }
    BoxWithConstraints(Modifier.fillMaxSize()) {
        val w = maxWidth.value; val h = maxHeight.value; val k = max(h / 790, w / 1480)
        val sky = inSky(model); val tone = tone(model); val still = LocalStill.current
        val practice = model.practising && model.stage != Stage.Setup
        Crossfade(sky, animationSpec = tween(if (still) 0 else 500)) { if (it) SkyView(tone) else Plate() }
        val place = when {
            model.stage == Stage.Finished -> Place(w * 0.82f, h * 0.3f, 116 * k)
            sky -> { val t = 0.12f + model.day * 0.13f; val from = abs(t - 0.45f) * 2; Place(w * (0.53f + t * 0.31f), h * (0.19f + from * from * 0.17f), 116 * k) }
            practice -> Place(w * 0.56f, h * 0.43f, min(h * 0.7f, w * 0.46f))
            else -> Place(w * 0.69f, h * 0.4f, min(h * 0.6f, w * 0.38f))
        }
        Sun(place, sky, tone, !(model.stage == Stage.Off && model.page in listOf(Page.Log, Page.You)), if (practice) model else null)
        AnimatedVisibility(sky, enter = fadeIn(tween(500)) + if (still) EnterTransition.None else slideInVertically(spring(0.92f, 60f)) { it / 2 }, exit = fadeOut(tween(350)) + if (still) ExitTransition.None else slideOutVertically(tween(500)) { it / 2 }) {
            if (model.stage == Stage.Finished || (model.stage != Stage.Off && model.completedPoses > 0)) {
                Hills(tone, 820f, k, person = Person("seated-v2", 820 + w / k * 0.72f, 400f, 0.655f, 0.6f, 24f))
            } else {
                val today = min(model.today ?: 0, 6)
                val camera = (Ground.stops[model.day.coerceIn(0, 6)] - w / k * 0.62f).coerceIn(0f, Ground.END - w / k)
                Hills(tone, camera, k, days = model.library?.programme?.days?.map { it.label }, done = model.library?.completed ?: emptyList(), today = model.today,
                    person = Person("welcome-v2", max(Ground.stops[today] + 110, w / k * 0.7f), 452f, 0.36f, 1.5f, -4f)) { model.day = it }
            }
        }
        Crossfade(if (model.stage == Stage.Off) model.page.name else if (model.stage == Stage.Setup || model.stage == Stage.Finished) model.stage.name else "Practice", animationSpec = tween(if (still) 0 else 350)) { view ->
            when (view) {
                Page.Week.name -> Week(model)
                Page.Poses.name -> Poses(model, maxWidth, maxHeight)
                Page.Log.name -> Log(model)
                Page.You.name -> Box(Modifier.fillMaxSize().background(SunfoldColor.bg).verticalScroll(rememberScrollState()).padding(start = side + 42.dp, top = 52.dp, end = 42.dp, bottom = 40.dp)) { ProfilePage(model) }
                Stage.Setup.name -> SetUp(model, maxWidth, maxHeight)
                Stage.Finished.name -> Finish(model)
                else -> PracticeView(model, maxWidth, maxHeight)
            }
        }
        if (model.stage == Stage.Off) Sidebar(model)
    }
}

private val side = 210.dp

@Composable private fun Sidebar(model: Model) = Column(Modifier.padding(8.dp).width(194.dp).fillMaxHeight().floating(RoundedCornerShape(18.dp)).padding(10.dp, 24.dp, 10.dp, 8.dp), Arrangement.spacedBy(4.dp)) {
    Title(AppInfo.sunfold, 28.sp, Modifier.padding(start = 14.dp, bottom = 12.dp))
    for (page in Page.entries) {
        val on = model.page == page
        Box(Modifier.fillMaxWidth().height(40.dp).clip(RoundedCornerShape(12.dp)).background(if (on) SunfoldColor.button else Color.Transparent).clickable(role = Role.Tab) { model.page = page }.semantics { selected = on }.padding(horizontal = 14.dp), Alignment.CenterStart) {
            Words(page.label, 15.sp, color = if (on) SunfoldColor.onButton else SunfoldColor.ink)
        }
    }
    Spacer(Modifier.weight(1f))
    val license = model.license!!
    if (license.access !is Access.Active) Column(Modifier.padding(horizontal = 14.dp), Arrangement.spacedBy(6.dp)) {
        Words(license.line, 13.sp)
        Pill("Enter key", false, SunfoldColor.button, SunfoldColor.onButton, side = 12.dp, idle = SunfoldColor.tone) { license.asking = true }
    }
    Words("A missed day waits here. Nothing resets.", 13.sp, Modifier.padding(14.dp))
}

@OptIn(ExperimentalComposeUiApi::class)
@Composable private fun Week(model: Model) {
    var travelled by remember { mutableStateOf(0f) }
    BoxWithConstraints(Modifier.fillMaxSize()) {
        val small = maxHeight < 780.dp      // keeps the lines above the trees
        // Drag or scroll sideways to move through the week. It lies under the text and beside the numbered stops.
        Column(Modifier.fillMaxSize().padding(start = side + 42.dp, top = if (small) 30.dp else 52.dp)
            .pointerInput(Unit) { detectHorizontalDragGestures(onDragStart = { travelled = 0f }, onDragEnd = { if (abs(travelled) > 60 * density) model.step((if (travelled < 0) 1 else -1) * max(1, (abs(travelled) / density / 360).toInt())) }) { _, x -> travelled += x } }
            .onPointerEvent(PointerEventType.Scroll) { event -> travelled += event.changes.first().scrollDelta.x; if (abs(travelled) > 6) { model.step(if (travelled > 0) 1 else -1); travelled = 0f } }, Arrangement.spacedBy(if (small) 8.dp else 14.dp)) {
            val programme = model.library?.programme; val day = programme?.days?.getOrNull(model.day)
            if (day != null) {
                Title(model.greeting, 26.sp)
                ProgrammeMenu(model, "${programme.title}, day ${model.day + 1} of ${programme.days.size}")
                Title(day.label, if (day.label.split(" ").any { it.length > 9 }) (if (small) 58.sp else 70.sp) else if (small) 64.sp else 80.sp, Modifier.widthIn(max = 430.dp).semantics { heading() }, 0.98f)
                Title(model.detail(day), 23.sp, Modifier.widthIn(max = 340.dp), 1.3f)
                if (model.weekDone) Main("Start the week again", Modifier.padding(top = 8.dp)) { model.again() }
                else if (day.poses.isEmpty()) { if (model.day == model.today) Main("I have rested", Modifier.padding(top = 8.dp)) { model.rested() } }
                else Main(if (model.day == model.today) "Start today’s practice" else "Practise this day", Modifier.padding(top = 8.dp)) { model.begin(day.poses, model.day) }
            } else if (model.trouble == Trouble.Engine) {
                Title("Something did not start", 46.sp, Modifier.widthIn(max = 430.dp))
                Title("The part of ${AppInfo.sunfold} that checks poses closed unexpectedly.", 21.sp, Modifier.widthIn(max = 340.dp), 1.3f)
                Main("Try again") { model.reopenEngine() }
            } else {
                Title("Getting ready", 80.sp, Modifier.widthIn(max = 430.dp), 0.98f)
                Title("The first time can take half a minute.", 23.sp, Modifier.widthIn(max = 340.dp), 1.3f)
            }
        }
    }
}

@Composable private fun ProgrammeMenu(model: Model, text: String) = Box {
    var open by remember { mutableStateOf(false) }
    Row(Modifier.clip(RoundedCornerShape(8.dp)).clickable(role = Role.DropdownList) { open = true }.padding(vertical = 6.dp), Arrangement.spacedBy(6.dp), Alignment.CenterVertically) { Words(text, 15.sp); Icon(Glyph.Down, 14.dp) }
    if (open) Popup(offset = IntOffset(0, with(androidx.compose.ui.platform.LocalDensity.current) { 38.dp.roundToPx() }), onDismissRequest = { open = false }) {
        Column(Modifier.padding(12.dp).width(330.dp).floating(RoundedCornerShape(16.dp)).padding(6.dp)) {
            for (choice in model.library?.programmes ?: emptyList()) Column(Modifier.fillMaxWidth().clip(RoundedCornerShape(11.dp)).background(if (choice.id == model.library?.programme?.id) SunfoldColor.tone else Color.Transparent).clickable { open = false; model.choose(choice.id) }.padding(12.dp, 9.dp), Arrangement.spacedBy(2.dp)) {
                Words(choice.title, 15.sp, weight = FontWeight.Medium); Words(choice.blurb, 13.sp, color = SunfoldColor.ink2)
            }
        }
    }
}

private val categories = listOf("standing" to "Standing", "balance" to "Balance", "strength" to "Strength", "backbend" to "Backbends", "seated" to "Seated", "floor" to "Floor")

@Composable private fun Poses(model: Model, w: Dp, h: Dp) = Box(Modifier.fillMaxSize()) {
    val library = model.library ?: return@Box; val pose = library.poses[model.chosen] ?: return@Box
    var category by remember { mutableStateOf(pose.category) }
    PoseOnFloor(model.chosen, w * 0.69f, h * 0.755f, w * 0.43f, h * 0.62f)
    Column(Modifier.padding(start = side + 42.dp, top = 44.dp).width(290.dp)) {
        Title(pose.title, 56.sp, Modifier.widthIn(max = 350.dp).semantics { heading() }, 1f)
        pose.sanskrit?.let { androidx.compose.foundation.text.BasicText(it, Modifier.padding(top = 4.dp), androidx.compose.ui.text.TextStyle(SunfoldColor.ink, 20.sp, fontFamily = Type.title, fontStyle = androidx.compose.ui.text.font.FontStyle.Italic)) }
        Words(if (pose.view == "side") "Side on to the camera" else "Facing the camera", 14.sp, Modifier.padding(top = 8.dp))
        Row(Modifier.padding(vertical = 14.dp), Arrangement.spacedBy(14.dp), Alignment.CenterVertically) { Title("${pose.hold.toInt()}", 52.sp); Words("seconds to hold,\ncounted in good form", 14.sp) }
        Words("What ${AppInfo.sunfold} watches", 15.sp, Modifier.padding(bottom = 6.dp), weight = FontWeight.SemiBold)
        for (label in pose.checks.values.sorted()) { Box(Modifier.fillMaxWidth().height(1.dp).background(SunfoldColor.line)); Words(label.replaceFirstChar(Char::uppercase), 14.sp, Modifier.padding(vertical = 7.dp)) }
        Main("Practise this pose", Modifier.padding(top = 16.dp)) { model.begin(listOf(model.chosen)) }
    }
    Column(Modifier.align(Alignment.BottomStart).padding(start = side + 28.dp, bottom = 14.dp), Arrangement.spacedBy(8.dp)) {
        Row(horizontalArrangement = Arrangement.spacedBy(4.dp)) { for ((key, name) in categories) Pill(name, category == key, SunfoldColor.button, SunfoldColor.onButton, side = 12.dp, weight = if (category == key) FontWeight.SemiBold else FontWeight.Normal, chosen = category == key) { category = key } }
        val shelf = rememberLazyListState()
        LazyRow(Modifier.fillMaxWidth().height(90.dp).pointerInput(Unit) { detectHorizontalDragGestures { _, x -> shelf.dispatchRawDelta(-x) } }, shelf, PaddingValues(end = 30.dp), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            items(library.poses.entries.filter { it.value.category == category }.sortedWith(compareBy({ it.key !in drawings }, { it.value.title })), { it.key }) { (id, entry) ->
                Column(Modifier.size(126.dp, 88.dp).clip(RoundedCornerShape(14.dp)).background(if (model.chosen == id) SunfoldColor.card else Color.Transparent).clickable { model.chosen = id }.semantics(true) { selected = model.chosen == id }, Arrangement.spacedBy(5.dp, Alignment.CenterVertically), Alignment.CenterHorizontally) {
                    drawing(id)?.let { Image(it, null, Modifier.height(46.dp).widthIn(max = 110.dp), contentScale = ContentScale.Fit) }
                    Words(entry.title, 13.sp, Modifier.padding(horizontal = 4.dp), align = androidx.compose.ui.text.style.TextAlign.Center, lines = 2, line = 1.15f)
                }
            }
        }
        HorizontalScrollbar(rememberScrollbarAdapter(shelf), Modifier.fillMaxWidth().padding(end = 30.dp).height(6.dp), style = defaultScrollbarStyle().copy(unhoverColor = LocalInk.current.copy(alpha = 0.2f), hoverColor = LocalInk.current.copy(alpha = 0.45f)))
    }
    MissingDrawing(model.chosen, Modifier.align(Alignment.TopEnd).padding(18.dp))
}

@Composable private fun Log(model: Model) = Box(Modifier.fillMaxSize().background(SunfoldColor.bg)) {
    val scroll = rememberScrollState()
    Column(Modifier.fillMaxSize().verticalScroll(scroll).padding(start = side + 42.dp, top = 44.dp, end = 42.dp, bottom = 40.dp)) {
        Column(Modifier.widthIn(max = 720.dp)) {
            Title("Practice log", 60.sp, Modifier.padding(bottom = 20.dp).semantics { heading() })
            if (model.log.isEmpty()) Title("Poses you hold will be listed here.", 23.sp)
            for ((day, rows) in byDay(model.log)) {
                Title(day, 25.sp, Modifier.padding(top = 22.dp, bottom = 8.dp))
                for (row in rows) {
                    Box(Modifier.fillMaxWidth().height(1.dp).background(SunfoldColor.line))
                    Row(Modifier.fillMaxWidth().height(46.dp), Arrangement.SpaceBetween, Alignment.CenterVertically) { Words(row.displayName.substringBefore(" ("), 16.sp, weight = FontWeight.Medium); Words(said(row), 15.sp, color = SunfoldColor.ink2) }
                }
            }
        }
    }
    VerticalScrollbar(rememberScrollbarAdapter(scroll), Modifier.align(Alignment.CenterEnd).fillMaxHeight(), style = defaultScrollbarStyle().copy(unhoverColor = LocalInk.current.copy(alpha = 0.18f), hoverColor = LocalInk.current.copy(alpha = 0.4f)))
}

@Composable private fun Finish(model: Model) = Box(Modifier.fillMaxSize()) {
    Column(Modifier.padding(start = 84.dp, top = 64.dp), Arrangement.spacedBy(14.dp)) {
        Title(model.wellDone, 84.sp, Modifier.widthIn(max = 620.dp).semantics { heading() }, 0.98f)
        Title(model.summary, 24.sp, Modifier.widthIn(max = 600.dp), 1.3f)
        Main("Back to the week", Modifier.padding(top = 10.dp)) { model.backToWeek() }
    }
}

@Composable private fun SetUp(model: Model, w: Dp, h: Dp) = Box(Modifier.fillMaxSize()) {
    PoseOnFloor(model.poseId, w * 0.69f, h * 0.755f, w * 0.43f, h * 0.62f)
    Column(Modifier.padding(start = 64.dp, top = 36.dp).width(430.dp)) {
        Row(Modifier.clip(RoundedCornerShape(10.dp)).clickable(role = Role.Button) { model.stop() }.padding(vertical = 8.dp).padding(end = 12.dp), Arrangement.spacedBy(4.dp), Alignment.CenterVertically) { Icon(Glyph.Back, 18.dp); Words("Back", 15.sp) }
        Title("Make some room", 62.sp, Modifier.padding(top = 14.dp).wrapContentWidth(Alignment.Start, true).semantics { heading() }, lines = 1)
        Title("First is ${model.pose?.title ?: ""}. ${if (model.withCamera) model.pose?.hint ?: model.wholeBody else "${AppInfo.sunfold} keeps time. It will not check your pose."}", 23.sp, Modifier.padding(top = 10.dp, bottom = 26.dp), 1.3f)
        SwitchRow("Check my pose with the camera", "Pictures stay on this computer and are never saved.", model.withCamera) { model.withCamera = it }
        SwitchRow("Speak to me", "Pose names, corrections and the last seconds, aloud.", model.voice) { model.voice = it }
        model.trouble?.let { trouble ->
            Column(Modifier.padding(top = 18.dp).fillMaxWidth().clip(RoundedCornerShape(14.dp)).background(SunfoldColor.card).padding(14.dp), Arrangement.spacedBy(8.dp)) {
                val (text, action) = if (trouble == Trouble.NoCamera) "No camera answered. Connect one, close the app that is using it, or turn the camera off above and follow the timer. Windows may also be blocking it." to "Open camera settings"
                                     else "The part of ${AppInfo.sunfold} that checks poses closed unexpectedly. Poses you finished are saved." to "Restart it"
                Words(text, 14.sp, line = 1.4f)
                Pill(action, false, SunfoldColor.button, SunfoldColor.onButton, idle = SunfoldColor.tone) { if (trouble == Trouble.NoCamera) openCameraSettings() else model.reopenEngine() }
            }
        }
        Main(if (model.opening) "Turning on the camera" else if (model.withCamera) "Turn on the camera and start" else "Start", Modifier.padding(top = 28.dp), model.trouble != Trouble.Engine && !model.opening) { model.start() }
    }
    MissingDrawing(model.poseId, Modifier.align(Alignment.TopEnd).padding(18.dp))
}

@Composable private fun PracticeView(model: Model, w: Dp, h: Dp) = Box(Modifier.fillMaxSize()) {
    val id = model.poseId; val drawn = drawing(id) != null
    val d = min(h.value * 0.7f, w.value * 0.46f).dp; val x = w * 0.56f
    // With no drawing to follow, the camera picture takes the large place.
    val large = model.withCamera && (model.swapped || !drawn)
    var size by remember { mutableStateOf(1) }
    if (large) { val high = d * 1.12f / model.aspect; CameraPicture(model, Modifier.offset(x - d * 0.56f, h * 0.43f - high / 2).size(d * 1.12f, high).clip(RoundedCornerShape(26.dp))) }
    else PoseOnFloor(id, x, h * 0.775f, d * 1.2f, d * 0.98f)

    Column(Modifier.align(Alignment.CenterStart).offset(y = -h * 0.04f).padding(start = 56.dp).width(max((x - d / 2 - if (large) 140.dp else 100.dp).value, 270f).dp).semantics { liveRegion = LiveRegionMode.Polite }, Arrangement.spacedBy(6.dp)) {
        Title((model.pose?.title ?: "") + if (model.plan.size > 1) ", ${model.index + 1} of ${model.plan.size}" else "", 25.sp)
        model.number?.let { Title(it, min(h.value * 0.26f, 210f).sp, Modifier.clearAndSetSemantics { contentDescription = if (model.stage == Stage.Countdown) "Starting in $it" else "$it seconds left" }, 0.9f, lines = 1) }
        Title(model.cue, if (h > 900.dp) 54.sp else 44.sp, line = 1.08f, color = if (model.correcting) SunfoldColor.ember else LocalInk.current)
        if (model.stage == Stage.Ready) {
            Words(if (model.withCamera) "Counting starts by itself once your whole body is in view." else "Take your time.", 17.sp, Modifier.padding(top = 8.dp))
            Main(if (model.withCamera) "Start in 10 seconds" else "Start", Modifier.padding(top = 12.dp)) { model.startCount(if (model.withCamera) 10 else 5, true) }
        }
    }
    if (model.withCamera && drawn) Small(model, large, size, w, h)
    Row(Modifier.align(Alignment.BottomCenter).padding(bottom = 26.dp).floating().padding(6.dp), Arrangement.spacedBy(4.dp)) {
        Control(if (model.stage == Stage.Paused) "Resume" else "Pause", if (model.stage == Stage.Paused) Glyph.Play else Glyph.Pause) { model.togglePause() }
        Control(if (model.index + 1 < model.plan.size) "Next pose" else "Finish", Glyph.Next) { model.advance() }
        if (model.withCamera && drawn) { Control("Swap pictures", Glyph.Swap) { model.swapped = !model.swapped }; Control("Preview size", Glyph.Size) { size = (size + 1) % 3 } }
        Control(if (model.voice) "Voice on" else "Voice off", if (model.voice) Glyph.Sound else Glyph.Mute) { model.voice = !model.voice }
        Control("End", Glyph.Close) { model.stop() }
    }
    MissingDrawing(id, Modifier.padding(start = 56.dp, top = 16.dp))
}

@Composable private fun Control(title: String, glyph: Glyph, click: () -> Unit) = Row(Modifier.clip(RoundedCornerShape(22.dp)).clickable(role = Role.Button, onClick = click).height(44.dp).padding(horizontal = 14.dp), Arrangement.spacedBy(8.dp), Alignment.CenterVertically) { Icon(glyph, 18.dp); Words(title, 14.sp, weight = FontWeight.Medium, lines = 1) }

/** The smaller of the two pictures. Drag it to any corner; click it to exchange the pictures. */
@Composable private fun Small(model: Model, large: Boolean, size: Int, w: Dp, h: Dp) {
    var corner by remember { mutableStateOf(1) }; var drag by remember { mutableStateOf(Offset.Zero) }; var held by remember { mutableStateOf(false) }
    val wide by animateDpAsState(listOf(200.dp, 270.dp, 360.dp)[size]); val high = wide / model.aspect; val edge = 24.dp
    val homeX = if (corner % 2 == 0) edge else w - edge - wide; val homeY = if (corner < 2) 52.dp else h - edge - high
    val density = androidx.compose.ui.platform.LocalDensity.current.density
    val at by animateOffsetAsState(Offset(homeX.value, homeY.value) * density + drag, if (held || LocalStill.current) snap() else spring(0.85f, 260f))
    val shape = RoundedCornerShape(18.dp)
    Box(Modifier.offset { IntOffset(at.x.roundToInt(), at.y.roundToInt()) }.size(wide, high).shadow(12.dp, shape).clip(shape)
        .pointerInput(w, h, wide) { detectDragGestures({ held = true }, { held = false; val c = Offset(homeX.toPx() + wide.toPx() / 2, homeY.toPx() + high.toPx() / 2) + drag; corner = (if (c.x < w.toPx() / 2) 0 else 1) + if (c.y < h.toPx() / 2) 0 else 2; drag = Offset.Zero }, { held = false; drag = Offset.Zero }) { _, by -> drag += by } }
        .clickable(remember { MutableInteractionSource() }, null, role = Role.Button, onClickLabel = "Swap pictures") { model.swapped = !model.swapped }.semantics { contentDescription = if (large) "Instructor, small" else "Your camera, small" }
        .border(2.dp, SunfoldColor.card.copy(alpha = 0.9f), shape)) {
        val picture = drawing(model.poseId)
        if (large && picture != null) Image(picture, null, Modifier.fillMaxSize().background(SunfoldColor.sunB).padding(12.dp), contentScale = ContentScale.Fit) else CameraPicture(model, Modifier.fillMaxSize())
    }
}
