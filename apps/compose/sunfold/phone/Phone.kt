package sunfold

import androidx.compose.animation.*
import androidx.compose.animation.core.*
import androidx.compose.foundation.*
import androidx.compose.foundation.gestures.detectHorizontalDragGestures
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.LazyRow
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.BasicText
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.drawBehind
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.*
import androidx.compose.ui.graphics.drawscope.scale
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.semantics.*
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.*
import core.*
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.delay
import kotlinx.coroutines.withContext
import kotlin.math.abs
import kotlin.math.roundToInt
import kotlin.math.min

/** The phone screens. They use nothing that only exists on Android, so they can also be drawn on a computer for checking. */

private val edge = 24.dp
private val bar = 72.dp
private val lowBar = 48.dp   // sideways, where height is scarce

/** Display sizes follow the screen, not the text setting: they are already as large as they can be. */
@Composable private fun Dp.fixed() = with(LocalDensity.current) { toSp() }

/** Text that stands on the drawing has no room to scroll, so it follows the text setting only so far. */
@Composable private fun Capped(most: Float, content: @Composable () -> Unit) { val d = LocalDensity.current; CompositionLocalProvider(LocalDensity provides Density(d.density, min(d.fontScale, most)), content = content) }

@Composable fun PhoneRoot(model: Model, onBack: @Composable (Boolean, () -> Unit) -> Unit) = CompositionLocalProvider(LocalInk provides SunfoldColor.ink) {
    Crossfade(model.questions, animationSpec = tween(if (LocalStill.current) 0 else 450)) { if (it != null) GettingStarted(model, it.takeIf { step -> step != Step.Welcome }, onBack) else Places(model, onBack) }
}

@Composable private fun Places(model: Model, onBack: @Composable (Boolean, () -> Unit) -> Unit) {
    LaunchedEffect(model.practising) { while (model.practising) { delay(100); model.tick() } }
    var detail by remember { mutableStateOf<String?>(null) }
    var programmes by remember { mutableStateOf(false) }
    onBack(model.stage != Stage.Off || model.page != Page.Week || detail != null || programmes) {
        when {
            programmes -> programmes = false
            model.stage == Stage.Finished -> model.backToWeek()
            model.stage == Stage.Setup || model.stage == Stage.Paused -> model.stop()
            model.practising -> model.togglePause()            // one step back pauses, a second one ends
            detail != null -> detail = null
            else -> model.page = Page.Week
        }
    }
    BoxWithConstraints(Modifier.fillMaxSize().background(SunfoldColor.bg)) {
        val w = maxWidth; val h = maxHeight; val wide = w > h
        val finished = model.stage == Stage.Finished
        val sky = finished || (model.stage == Stage.Off && model.page == Page.Week && detail == null)
        val practice = model.practising && model.stage != Stage.Setup
        val still = LocalStill.current

        // The pictures of a sky are opened in the background and only then shown.
        val wanted = Sky.name(if (finished) 6 else model.day, LocalDark.current)
        var tone by remember { mutableStateOf<String?>(null) }
        LaunchedEffect(wanted) { withContext(Dispatchers.Default) { warm(wanted); Art.picture("concept-welcome-v2.webp") }; tone = wanted }

        // In portrait the floor takes the lower half, under the number.
        val floor = if (wide) 0.26f else if (practice) 0.5f else 0.4f
        Crossfade(sky, animationSpec = tween(if (still) 0 else 450)) { if (it) SkyView(tone ?: wanted) else Plate(floor) }
        val place = when {
            finished -> Place(w.value * 0.8f, h.value * if (wide) 0.25f else 0.31f, 78f)
            sky -> Place(w.value * (if (wide) 0.56f else 0.79f), h.value * (0.2f + abs(model.day - 2.5f) * 0.012f), if (wide) 84f else 96f)
            practice -> practiceSun(w, h)
            else -> if (wide) Place(w.value * 0.75f, h.value * 0.42f, h.value * 0.62f) else Place(w.value * 0.5f, h.value * 0.27f, min(w.value * 0.68f, h.value * 0.34f))
        }
        val shelf = model.stage == Stage.Off && model.page != Page.Week && detail == null
        Sun(place, sky, tone ?: wanted, !shelf, if (practice) model else null, 8.dp)

        AnimatedVisibility(sky && tone != null, enter = fadeIn(tween(450)) + if (still) EnterTransition.None else slideInVertically(spring(0.95f, 70f)) { it / 4 }, exit = fadeOut(tween(300))) {
            val shown = tone ?: wanted
            // Sized so the next day's stop just shows at the edge, which says there is more to the side.
            val k = if (wide) h.value / (if (finished) 760 else 880) else min(w.value / 540, h.value / 1150)
            val lift = if (finished) h * 0.13f else if (wide) WindowInsets.safeDrawing.asPaddingValues().calculateBottomPadding() + 58.dp else h * 0.21f
            if (finished) Hills(shown, 820f, k, lift, person = Person("seated-v2", 820 + w.value / k * if (wide) 0.72f else 0.54f, 400f, 0.655f, 0.6f, 24f))
            else {
                val view = w.value / k
                val camera = (Ground.stops[model.day.coerceIn(0, 6)] - view * if (wide) 0.4f else 0.24f).coerceIn(min(120f, Ground.END - view), Ground.END - view)
                // Sideways the instructor walks along, always in a gap between two stops and clear of the words.
                val stands = if (wide) 150 + 360 * ((camera + view * 0.54f - 150) / 360).roundToInt() else Ground.stops[min(model.today ?: 0, 6)].toInt() + 205
                Hills(shown, camera, k, lift, model.library?.programme?.days?.map { it.label }, model.library?.completed ?: emptyList(), model.today,
                    Person("welcome-v2", stands.toFloat(), 452f, 0.36f, 1.5f, -4f)) { model.day = it }
            }
        }

        val view = if (model.stage == Stage.Off) (if (detail != null) "Detail" else model.page.name) else if (practice) "Practice" else model.stage.name
        Crossfade(view, animationSpec = tween(if (still) 0 else 300)) {
            when (it) {
                Page.Week.name -> Capped(1.25f) { Week(model, w, h) { programmes = true } }
                Page.Poses.name -> Shelves(model) { id -> model.chosen = id; detail = id }
                Page.Log.name -> Log(model)
                Page.You.name -> Box(Modifier.fillMaxSize().background(SunfoldColor.bg).safe(false).verticalScroll(rememberScrollState()).padding(edge, 20.dp, edge, bar + 60.dp)) { ProfilePage(model) }
                "Detail" -> Detail(model, w, h) { detail = null }
                Stage.Setup.name -> SetUp(model, w, h)
                Stage.Finished.name -> Capped(1.25f) { Finish(model) }
                else -> PracticeView(model, w, h)
            }
        }
        if (model.stage == Stage.Off && detail == null) Navigation(model, wide, Modifier.align(Alignment.BottomCenter))
        Programmes(model, programmes) { programmes = false }
    }
}

/** Solid bar with four places, as Android does it. */
@Composable private fun Navigation(model: Model, wide: Boolean, modifier: Modifier) = Box(modifier.fillMaxWidth().background(SunfoldColor.card).windowInsetsPadding(WindowInsets.safeDrawing.only(WindowInsetsSides.Bottom + WindowInsetsSides.Horizontal)), Alignment.Center) {
    Row(Modifier.widthIn(max = 460.dp).fillMaxWidth().height(if (wide) lowBar else bar)) {
        for (page in Page.entries) {
            val on = model.page == page
            val back by animateColorAsState(if (on) SunfoldColor.tone else SunfoldColor.tone.copy(alpha = 0f))
            val place = Modifier.weight(1f).fillMaxHeight().clickable(remember { MutableInteractionSource() }, null, role = Role.Tab) { model.page = page }.semantics(true) { selected = on }
            val inside = @Composable {
                Box(Modifier.size(60.dp, 30.dp).clip(CircleShape).background(back), Alignment.Center) { Icon(when (page) { Page.Week -> Glyph.Week; Page.Poses -> Glyph.Poses; Page.Log -> Glyph.Log; Page.You -> Glyph.You }, 22.dp) }
                Words(page.short, 13.sp, weight = if (on) FontWeight.SemiBold else FontWeight.Medium, lines = 1)
            }
            if (wide) Row(place, Arrangement.spacedBy(6.dp, Alignment.CenterHorizontally), Alignment.CenterVertically) { inside() }
            else Column(place, Arrangement.spacedBy(4.dp, Alignment.CenterVertically), Alignment.CenterHorizontally) { inside() }
        }
    }
}

@Composable private fun Modifier.safe(bottom: Boolean = true) = windowInsetsPadding(if (bottom) WindowInsets.safeDrawing else WindowInsets.safeDrawing.only(WindowInsetsSides.Top + WindowInsetsSides.Horizontal))

@Composable private fun Week(model: Model, w: Dp, h: Dp, choose: () -> Unit) {
    var travelled by remember { mutableStateOf(0f) }
    val wide = w > h
    val haze = Sky.tones.getValue(Sky.name(model.day, LocalDark.current)).let { it.of(it.sk2) }
    // Sideways the words stand in front of the hills, so a haze of the day's own sky lies behind them.
    if (wide) Canvas(Modifier.fillMaxSize()) {
        val centre = Offset(size.width * 0.17f, size.height * 0.36f); val reach = size.width * 0.34f
        scale(1f, size.height * 0.31f / reach, centre) { drawCircle(Brush.radialGradient(0f to haze.copy(alpha = 0.9f), 0.6f to haze.copy(alpha = 0.78f), 1f to haze.copy(alpha = 0f), center = centre, radius = reach), reach, centre) }
    }
    Box(Modifier.fillMaxSize().safe()) {
        // Swiping anywhere above the stops moves through the week.
        Box(Modifier.fillMaxWidth().fillMaxHeight(0.66f).pointerInput(Unit) { detectHorizontalDragGestures({ travelled = 0f }, { if (abs(travelled) > 40.dp.toPx()) model.step(if (travelled < 0) 1 else -1) }) { _, x -> travelled += x } })
        val programme = model.library?.programme; val day = programme?.days?.getOrNull(model.day) ?: return@Box
        Column(Modifier.padding(start = edge, end = edge, top = 12.dp)) {
            if (!wide) Title(model.greeting, 22.sp)
            Row(Modifier.heightIn(min = 48.dp).clip(RoundedCornerShape(10.dp)).clickable(role = Role.DropdownList, onClickLabel = "Choose another week", onClick = choose), Arrangement.spacedBy(6.dp), Alignment.CenterVertically) {
                Words("${programme.title}, day ${model.day + 1} of ${programme.days.size}", 15.sp); Icon(Glyph.Down, 14.dp)
            }
            Title(day.label, if (wide) 38.dp.fixed() else if (day.label.length > 12 || day.label.split(" ").any { it.length > 9 }) 46.dp.fixed() else 56.dp.fixed(), Modifier.widthIn(max = if (wide) w * 0.4f else w * 0.62f).semantics { heading() }, 1f)
            Title(model.detail(day), 20.sp, Modifier.padding(top = 10.dp).widthIn(max = if (wide) w * 0.34f else w * 0.5f), 1.3f)
        }
        Column(Modifier.align(if (wide) Alignment.BottomEnd else Alignment.BottomCenter).padding(start = 20.dp, end = 20.dp, bottom = if (wide) lowBar + h * 0.3f else bar + 14.dp).widthIn(max = if (wide) 280.dp else 460.dp), Arrangement.spacedBy(12.dp), Alignment.End) {
            val wideButton = Modifier.fillMaxWidth()
            if (model.weekDone) Main("Start the week again", wideButton) { model.again() }
            else if (day.poses.isEmpty()) { if (model.day == model.today) Main("I have rested", wideButton) { model.rested() } }
            else Main(if (model.day == model.today) "Start today’s practice" else "Practise this day", wideButton) { model.begin(day.poses, model.day) }
        }
    }
}

/** A panel from the bottom with the weeks to choose from. */
@Composable private fun Programmes(model: Model, open: Boolean, close: () -> Unit) {
    AnimatedVisibility(open, enter = fadeIn(), exit = fadeOut()) { Box(Modifier.fillMaxSize().background(Color.Black.copy(alpha = 0.4f)).clickable(remember { MutableInteractionSource() }, null, onClickLabel = "Close", onClick = close)) }
    Box(Modifier.fillMaxSize(), Alignment.BottomCenter) {
        AnimatedVisibility(open, enter = if (LocalStill.current) fadeIn() else slideInVertically(spring(0.95f, 400f)) { it }, exit = if (LocalStill.current) fadeOut() else slideOutVertically(tween(220)) { it }) {
            Column(Modifier.widthIn(max = 560.dp).fillMaxWidth().clip(RoundedCornerShape(topStart = 28.dp, topEnd = 28.dp)).background(SunfoldColor.card).clickable(remember { MutableInteractionSource() }, null) {}.verticalScroll(rememberScrollState())
                .windowInsetsPadding(WindowInsets.safeDrawing.only(WindowInsetsSides.Bottom)).padding(16.dp, 24.dp, 16.dp, 16.dp)) {
                Title("Choose a week", 32.sp, Modifier.padding(8.dp, 0.dp, 8.dp, 4.dp).semantics { heading() })
                Words("Changing starts the new week from its first day. Your log stays.", 15.sp, Modifier.padding(8.dp, 0.dp, 8.dp, 12.dp), color = SunfoldColor.ink2)
                for (choice in model.library?.programmes ?: emptyList()) {
                    val on = choice.id == model.library?.programme?.id
                    Column(Modifier.fillMaxWidth().clip(RoundedCornerShape(18.dp)).background(if (on) SunfoldColor.tone else Color.Transparent).clickable(role = Role.RadioButton) { if (!on) model.choose(choice.id); close() }.semantics { selected = on }.padding(14.dp, 12.dp), Arrangement.spacedBy(3.dp)) {
                        Words(choice.title, 17.sp, weight = FontWeight.SemiBold); Words(choice.blurb, 15.sp, color = SunfoldColor.ink2)
                    }
                }
            }
        }
    }
}

private val kinds = listOf("standing" to "Standing", "balance" to "Balance", "strength" to "Strength", "backbend" to "Backbends", "seated" to "Seated", "floor" to "Floor")

/** Each kind of pose is one strip of ground with the instructor standing on it. */
@Composable private fun Shelves(model: Model, open: (String) -> Unit) {
    val library = model.library ?: return
    LazyColumn(Modifier.fillMaxSize().background(SunfoldColor.bg).safe(false), contentPadding = PaddingValues(top = 20.dp, bottom = bar + 60.dp)) {
        item { Title("Poses", 48.sp, Modifier.padding(horizontal = edge).semantics { heading() }) }
        for ((kind, name) in kinds) {
            val poses = library.poses.entries.filter { it.value.category == kind }.sortedWith(compareBy({ it.key !in drawings }, { it.value.title }))
            if (poses.isNotEmpty()) item {
                Title(name, 26.sp, Modifier.padding(edge, 26.dp, edge, 0.dp).semantics { heading() })
                val ground = Brush.verticalGradient(listOf(SunfoldColor.floor, SunfoldColor.floor2)); val shade = SunfoldColor.shade
                LazyRow(Modifier.fillMaxWidth().drawBehind { drawRect(ground, Offset(0f, 122.dp.toPx()), Size(size.width, size.height - 122.dp.toPx())) }, contentPadding = PaddingValues(horizontal = 12.dp)) {
                    items(poses, { it.key }) { (id, pose) ->
                        val picture = drawings[id]?.let { Art.thumbnail("concept-$it.webp") }
                        Column(Modifier.width(if (picture != null && picture.width > picture.height) 176.dp else 132.dp).clickable(role = Role.Button) { open(id) }.semantics(true) {}.padding(horizontal = 10.dp), horizontalAlignment = Alignment.CenterHorizontally) {
                            Box(Modifier.height(140.dp).fillMaxWidth().drawBehind { if (picture != null) { val wide = min(size.width, 124.dp.toPx() * picture.width / picture.height) * 1.1f; shadow(shade.copy(alpha = 0.7f), (size.width - wide) / 2, size.height - 13.dp.toPx(), wide, 18.dp.toPx()) } }, Alignment.BottomCenter) {
                                if (picture != null) Image(picture, null, Modifier.padding(bottom = 4.dp).heightIn(max = 124.dp), contentScale = ContentScale.Fit)
                                else Box(Modifier.padding(bottom = 34.dp).size(64.dp).clip(CircleShape).background(Brush.radialGradient(listOf(SunfoldColor.sunA, SunfoldColor.sunB))))
                            }
                            Words(pose.title, 15.sp, Modifier.padding(top = 4.dp), weight = FontWeight.SemiBold, align = androidx.compose.ui.text.style.TextAlign.Center, lines = 2, line = 1.2f)
                            Words("${pose.hold.toInt()} seconds", 13.sp, Modifier.padding(top = 2.dp, bottom = 14.dp))
                        }
                    }
                }
            }
        }
    }
}

@Composable private fun Round(glyph: Glyph, label: String, modifier: Modifier = Modifier, size: Dp = 48.dp, click: () -> Unit) =
    Box(modifier.size(size).clip(RoundedCornerShape(size * 0.32f)).background(SunfoldColor.tone).clickable(role = Role.Button, onClick = click).spoken(label), Alignment.Center) { Icon(glyph, size * 0.44f) }

/** The pose stands above a panel with its text; sideways, the panel moves beside it. */
@Composable private fun Panel(w: Dp, h: Dp, pose: String?, back: () -> Unit, action: @Composable () -> Unit, text: @Composable ColumnScope.() -> Unit) = Box(Modifier.fillMaxSize()) {
    val wide = w > h; val top = if (wide) 0.dp else h * 0.46f
    PoseOnFloor(pose, if (wide) w * 0.75f else w / 2, if (wide) h * 0.8f else top - 54.dp, if (wide) w * 0.42f else w * 0.84f, if (wide) h * 0.7f else top * 0.72f)
    Column(Modifier.padding(top = top).fillMaxHeight().then(if (wide) Modifier.width(w * 0.54f) else Modifier.fillMaxWidth()).background(SunfoldColor.card).windowInsetsPadding(WindowInsets.safeDrawing.only(if (wide) WindowInsetsSides.Vertical + WindowInsetsSides.Start else WindowInsetsSides.Bottom + WindowInsetsSides.Horizontal))) {
        Column(Modifier.weight(1f).verticalScroll(rememberScrollState()).padding(edge, if (wide) 72.dp else 24.dp, edge, 16.dp), content = text)
        Box(Modifier.padding(20.dp, 8.dp, 20.dp, 16.dp)) { action() }
    }
    MissingDrawing(pose, if (wide) Modifier.align(Alignment.BottomEnd).safe().padding(16.dp) else Modifier.align(Alignment.TopEnd).padding(end = 16.dp).offset(y = top - 36.dp))
    Round(Glyph.Back, "Back", Modifier.safe().padding(16.dp, 12.dp), click = back)
}

@Composable private fun Detail(model: Model, w: Dp, h: Dp, back: () -> Unit) {
    val pose = model.library?.poses?.get(model.chosen) ?: return
    Panel(w, h, model.chosen, back, { Main("Practise this pose", Modifier.fillMaxWidth()) { model.begin(listOf(model.chosen)) } }) {
        Title(pose.title, 38.sp, Modifier.semantics { heading() })
        pose.sanskrit?.let { BasicText(it, Modifier.padding(top = 2.dp), TextStyle(SunfoldColor.ink, 19.sp, fontFamily = Type.title, fontStyle = FontStyle.Italic)) }
        Title("Hold for ${spoken(pose.hold)}.", 21.sp, Modifier.padding(top = 14.dp, bottom = 18.dp))
        Words("What makes the shape", 16.sp, Modifier.padding(bottom = 6.dp), weight = FontWeight.SemiBold)
        for (label in pose.checks.values.sorted()) { Box(Modifier.fillMaxWidth().height(1.dp).background(SunfoldColor.line)); Words(label.replaceFirstChar(Char::uppercase), 16.sp, Modifier.padding(vertical = 11.dp)) }
    }
}

@Composable private fun SetUp(model: Model, w: Dp, h: Dp) = Panel(w, h, model.poseId, { model.stop() }, { Main("Start", Modifier.fillMaxWidth(), model.trouble != Trouble.Engine) { model.start() } }) {
    Title("Place your phone", 38.sp, Modifier.semantics { heading() })
    Words("Lean it on a wall or something heavy, where you can see it from your mat and your hands and feet can’t reach it. Upright or sideways both work.", 16.sp, Modifier.padding(top = 10.dp, bottom = 18.dp), line = 1.45f)
    SwitchRow("Speak to me", "Pose names and the last seconds, aloud.", model.voice) { model.voice = it }
    Box(Modifier.fillMaxWidth().height(1.dp).background(SunfoldColor.line))
    // Says plainly what is missing until the pose checks run on phones.
    Words("Camera checks are not ready on phones yet", 16.sp, Modifier.padding(top = 14.dp), weight = FontWeight.Medium)
    Words("${AppInfo.sunfold} keeps time and does not check your pose. The camera stays off.", 14.sp, Modifier.padding(top = 3.dp), color = SunfoldColor.ink2, line = 1.4f)
}

private fun practiceSun(w: Dp, h: Dp) = if (w > h) Place(w.value * 0.4f, h.value * 0.47f, h.value * 0.74f) else Place(w.value * 0.5f, h.value * 0.335f, min(w.value * 0.78f, h.value * 0.4f))

@Composable private fun PracticeView(model: Model, w: Dp, h: Dp) {
    val wide = w > h; val sun = practiceSun(w, h)
    Box(Modifier.fillMaxSize()) {
        PoseOnFloor(model.poseId, sun.x.dp, if (wide) h * 0.79f else (sun.y + sun.d * 0.42f).dp, if (wide) (sun.d * 1.3f).dp else w * 0.88f, (sun.d * 0.94f).dp)
        Column(Modifier.safe().padding(edge, 14.dp).widthIn(max = if (wide) w * 0.2f else w)) {
            Title(model.pose?.title ?: "", 27.sp, Modifier.semantics { heading() })
            if (model.plan.size > 1) Words("${model.index + 1} of ${model.plan.size}", 16.sp, weight = FontWeight.Medium)
        }
        // The number takes what room is left, so it is as large as the phone allows.
        val middle: @Composable ColumnScope.() -> Unit = {
            BoxWithConstraints(Modifier.weight(1f), Alignment.Center) {
                val room = maxHeight.value
                val size = min(room * 0.52f, w.value * if (wide) 0.2f else 0.4f).dp
                Column(horizontalAlignment = Alignment.CenterHorizontally) {
                    model.number?.let { Title(it, size.fixed(), Modifier.clearAndSetSemantics { contentDescription = if (model.stage == Stage.Countdown) "Starting in $it" else "$it seconds left" }, 0.95f, lines = 1) }
                    Title(model.cue, (if (model.number == null) min(46f, room * 0.3f) else min(32f, room * 0.18f)).dp.fixed(), Modifier.semantics { liveRegion = LiveRegionMode.Polite }, 1.1f, lines = 1)
                    if (model.stage == Stage.Ready) Main("Start", Modifier.padding(top = 14.dp).widthIn(min = 180.dp)) { model.startCount(5, true) }
                }
            }
        }
        val controls: @Composable () -> Unit = {
            Row(horizontalArrangement = Arrangement.spacedBy(14.dp)) {
                Round(if (model.voice) Glyph.Sound else Glyph.Mute, if (model.voice) "Turn the voice off" else "Turn the voice on", size = 60.dp) { model.voice = !model.voice }
                Round(if (model.stage == Stage.Paused) Glyph.Play else Glyph.Pause, if (model.stage == Stage.Paused) "Resume" else "Pause", size = 60.dp) { model.togglePause() }
                Round(Glyph.Next, if (model.index + 1 < model.plan.size) "Next pose" else "Finish", size = 60.dp) { model.advance() }
                if (model.stage == Stage.Paused) Round(Glyph.Close, "End here and keep what I did", size = 60.dp) { model.stop() }
            }
        }
        if (wide) Column(Modifier.align(Alignment.CenterEnd).width(w * 0.36f).fillMaxHeight().safe().padding(end = 16.dp, top = 12.dp, bottom = 12.dp), Arrangement.SpaceBetween, Alignment.CenterHorizontally) {
            middle(); controls()
        } else Column(Modifier.padding(top = (sun.y + sun.d * 0.62f).dp + 36.dp).fillMaxSize().safe().padding(bottom = 18.dp), horizontalAlignment = Alignment.CenterHorizontally) {
            middle(); controls()
        }
        MissingDrawing(model.poseId, if (wide) Modifier.align(Alignment.BottomStart).safe().padding(16.dp) else Modifier.align(Alignment.TopCenter).offset(y = (sun.y + sun.d * 0.62f).dp))
    }
}

@Composable private fun Finish(model: Model) = Box(Modifier.fillMaxSize().safe()) {
    Column(Modifier.padding(edge, 24.dp)) {
        Title(model.wellDone, 54.dp.fixed(), Modifier.widthIn(max = 300.dp).semantics { heading() }, 1f)
        Title(model.summary, 20.sp, Modifier.padding(top = 12.dp).widthIn(max = 250.dp), 1.3f)
    }
    Column(Modifier.align(Alignment.BottomCenter).padding(20.dp).widthIn(max = 460.dp), Arrangement.spacedBy(12.dp), Alignment.End) {
        Main("Back to the week", Modifier.fillMaxWidth()) { model.backToWeek() }
    }
}

@Composable private fun Log(model: Model) = LazyColumn(Modifier.fillMaxSize().background(SunfoldColor.bg).safe(false), contentPadding = PaddingValues(edge, 20.dp, edge, bar + 60.dp)) {
    item {
        Title("Practice log", 48.sp, Modifier.semantics { heading() })
        Title(if (model.log.isEmpty()) "Poses you hold will be listed here." else lastSevenDays(model.log), 21.sp, Modifier.padding(top = 8.dp), 1.3f)
    }
    for ((day, rows) in byDay(model.log)) {
        item { Title(day, 25.sp, Modifier.padding(top = 28.dp, bottom = 8.dp).semantics { heading() }) }
        items(rows) { row ->
            Box(Modifier.fillMaxWidth().height(1.dp).background(SunfoldColor.line))
            Row(Modifier.fillMaxWidth().heightIn(min = 64.dp).padding(vertical = 8.dp).semantics(true) {}, Arrangement.spacedBy(14.dp), Alignment.CenterVertically) {
                val picture = drawings.entries.firstOrNull { model.library?.poses?.get(it.key)?.name == row.displayName }?.let { Art.thumbnail("concept-${it.value}.webp") }
                Box(Modifier.size(56.dp, 48.dp), Alignment.Center) { if (picture != null) Image(picture, null, Modifier.fillMaxSize(), contentScale = ContentScale.Fit) }
                Column(verticalArrangement = Arrangement.spacedBy(2.dp)) { Words(row.displayName.substringBefore(" ("), 17.sp, weight = FontWeight.Medium); Words(said(row), 15.sp, color = SunfoldColor.ink2) }
            }
        }
    }
}
