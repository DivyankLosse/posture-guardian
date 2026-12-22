package keel

import androidx.compose.animation.*
import androidx.compose.animation.core.*
import androidx.compose.foundation.*
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.*
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.*
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.drawscope.rotate
import androidx.compose.ui.semantics.*
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.*
import core.*
import java.text.SimpleDateFormat
import java.util.Date
import kotlin.math.min

@Composable private fun KeelPill(text: String, filled: Boolean = true, chosen: Boolean? = null, click: () -> Unit) = Pill(text, filled, KeelColor.ink, KeelColor.sky, chosen = chosen, click = click)
@Composable private fun Big(text: String, click: () -> Unit) = Pill(text, true, KeelColor.ink, KeelColor.sky, size = 16.sp, height = 50.dp, side = 26.dp, weight = FontWeight.SemiBold, click = click)

@Composable fun MainScreen(model: Model) = CompositionLocalProvider(LocalInk provides KeelColor.ink) {
    Box(Modifier.fillMaxSize()) {
        when (model.tab) {
            Tab.Now -> Now(model)
            Tab.History -> History(model)
            Tab.Setup -> Setup(model)
        }
        CompositionLocalProvider(LocalDark provides (LocalDark.current || model.tab == Tab.History)) { CompositionLocalProvider(LocalInk provides KeelColor.ink) { Toolbar(model) } }
    }
}

/** A solid panel for controls that float over the scene. */
@Composable private fun Modifier.floating() = clip(CircleShape).background(KeelColor.panel.copy(alpha = 0.94f)).border(1.dp, KeelColor.line, CircleShape)

@Composable private fun Toolbar(model: Model) = Box(Modifier.fillMaxWidth().padding(20.dp, 12.dp)) {
    Row(Modifier.align(Alignment.Center).floating().padding(3.dp), Arrangement.spacedBy(2.dp)) {
        for (tab in Tab.entries) KeelPill(tab.label, model.tab == tab, model.tab == tab) { model.tab = tab }
    }
    Row(Modifier.align(Alignment.CenterEnd).floating().height(36.dp).padding(start = 14.dp, end = if (model.canPause) 3.dp else 14.dp), Arrangement.spacedBy(10.dp), Alignment.CenterVertically) {
        Box(Modifier.size(8.dp).clip(CircleShape).background(if (model.cameraOn) KeelColor.live else KeelColor.idle))
        Words(if (model.cameraOn) "Camera on" else "Camera off", 13.sp)
        if (model.canPause) KeelPill(if (model.phase == Phase.Paused) "Resume" else "Pause") { model.togglePause() }
    }
}

@Composable private fun Now(model: Model) = BoxWithConstraints(Modifier.fillMaxSize()) {
    val below = horizonBelow(maxHeight)
    Horizon(model)
    Column(Modifier.padding(start = 48.dp, top = 84.dp).width(400.dp).semantics { liveRegion = LiveRegionMode.Polite }, Arrangement.spacedBy(18.dp)) {
        Words(model.sentence, 25.sp, family = KeelFont, spacing = (-0.4).sp, line = 1.28f)
        when (model.phase) {
            Phase.Welcome -> Big("Turn on the camera") { model.begin() }
            Phase.CalibrationFailed, Phase.EngineStopped -> Big("Try again") { model.begin() }
            Phase.NoCamera -> Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                Big("Try again") { model.begin() }
                Pill("Camera settings", false, KeelColor.ink, KeelColor.sky, size = 16.sp, height = 50.dp, side = 22.dp, idle = KeelColor.ink.copy(alpha = 0.08f)) { openCameraSettings() }
            }
            Phase.Ended -> Big("Start a new session") { model.begin() }
            Phase.Calibrating, Phase.Starting -> {
                val share by animateFloatAsState(model.progress.toFloat())
                Box(Modifier.width(240.dp).height(6.dp).clip(CircleShape).background(KeelColor.ink.copy(alpha = 0.14f)).semantics { contentDescription = "Learning your usual position"; progressBarRangeInfo = ProgressBarRangeInfo(model.progress.toFloat(), 0f..1f) }) {
                    Box(Modifier.fillMaxHeight().fillMaxWidth(share.coerceIn(0f, 1f)).clip(CircleShape).background(KeelColor.ember))
                }
            }
            else -> {}
        }
    }
    if (model.phase == Phase.Watching || model.phase == Phase.Paused) Panels(model, Modifier.align(Alignment.TopEnd).padding(top = 68.dp, end = 24.dp).width(264.dp))
    Row(Modifier.align(Alignment.BottomStart).fillMaxWidth().height(below - 26.dp).padding(start = 48.dp, end = 24.dp, bottom = 24.dp), Arrangement.spacedBy(34.dp), Alignment.Bottom) {
        Column(Modifier.width(200.dp), Arrangement.spacedBy(4.dp)) {
            Words(if (model.phase == Phase.Ended) "Last session" else "This session", 13.sp, color = KeelColor.onGround2)
            Duration(model.session.tracked)
            if (model.canPause) Words("End session", 13.sp, Modifier.clickable(remember { MutableInteractionSource() }, null, role = Role.Button) { model.end() }.padding(vertical = 6.dp), weight = FontWeight.Medium, color = KeelColor.onGround, underline = true)
            else Words("time measured", 13.sp, Modifier.padding(vertical = 6.dp), color = KeelColor.onGround2)
        }
        Lanes(model.session.segments, model.session.start, model.session.end, Modifier.weight(1f))
        Reminders(model.session)
    }
}

@Composable private fun Duration(seconds: Double) {
    val total = Math.round(seconds).toInt(); val m = total / 60; val h = m / 60
    Row(Modifier.clearAndSetSemantics { contentDescription = spell(seconds) }, Arrangement.spacedBy(4.dp)) {
        @Composable fun figure(n: Int, unit: String) {
            Words("$n", 52.sp, Modifier.alignByBaseline(), KeelFont, FontWeight.Light, KeelColor.onGround, (-2).sp, 1.1f)
            Words(unit, 24.sp, Modifier.alignByBaseline(), KeelFont, FontWeight.Light, KeelColor.onGround2)
        }
        if (h > 0) figure(h, "h")
        if (m > 0) figure(m % 60, "m") else figure(total, "s")
    }
}

@Composable private fun Reminders(session: Session) {
    val ink = KeelColor.onEmber
    val glow = listOf(0f to KeelColor.glowA, 0.34f to KeelColor.glowB, 0.74f to KeelColor.ember, 1f to KeelColor.glowC).toTypedArray()
    Column(Modifier.size(236.dp, 172.dp).clip(RoundedCornerShape(20.dp)).drawBehind { drawRect(Brush.radialGradient(*glow, center = Offset(size.width * 0.88f, size.height * 0.04f), radius = 290.dp.toPx())) }
        .padding(18.dp, 15.dp).semantics(mergeDescendants = true) {}, Arrangement.SpaceBetween) {
        Row(Modifier.fillMaxWidth(), Arrangement.SpaceBetween) {
            Words("Reminders", 14.sp, weight = FontWeight.Medium, color = ink)
            Canvas(Modifier.size(32.dp)) {
                drawCircle(ink, size.width / 2 - 1.dp.toPx(), style = Stroke(1.5.dp.toPx()))
                rotate(-17f) { drawLine(ink, Offset(2.dp.toPx(), center.y), Offset(size.width - 2.dp.toPx(), center.y), 1.5.dp.toPx()) }
            }
        }
        Column {
            Words("${session.reminderCount}", 60.sp, family = KeelFont, weight = FontWeight.Light, color = ink, spacing = (-3).sp, line = 1.05f)
            Words(if (session.reminderCount == 0) "None so far. Keel waits 30 seconds before it says anything."
                  else "For ${listed(Part.entries.filter { it.id in session.reminders }.map { it.label.lowercase() })}. Longest ${spell(session.longest)}.", 13.sp, color = ink, line = 1.25f)
        }
    }
}

@Composable private fun Panels(model: Model, modifier: Modifier) {
    var open by remember { mutableStateOf<Part?>(Part.Shoulders) }
    Column(modifier, Arrangement.spacedBy(8.dp)) {
        for (part in Part.entries) PartPanel(part, if (model.isLive) model.checks[part.id] else null, model.isLive, open == part) { open = if (open == part) null else part }
    }
}

@Composable private fun PartPanel(part: Part, check: Check?, live: Boolean, open: Boolean, toggle: () -> Unit) {
    val past = check?.past == true
    val reading = check?.let(part::reading)
    val status = when { !live -> "–"; reading == null -> "not visible"; open -> if (past) "past limit" else "in range"; else -> reading }
    val shape = RoundedCornerShape(18.dp)
    Column((if (open) Modifier.shadow(14.dp, shape, ambientColor = Color.Black.copy(alpha = 0.3f), spotColor = Color.Black.copy(alpha = 0.3f)) else Modifier).clip(shape).background(KeelColor.panel.copy(alpha = if (open) 1f else 0.88f))) {
        Row(Modifier.fillMaxWidth().height(46.dp).clickable(onClick = toggle).semantics { stateDescription = if (open) "Expanded" else "Collapsed" }.padding(horizontal = 18.dp), Arrangement.SpaceBetween, Alignment.CenterVertically) {
            Words(part.label, 15.sp, weight = FontWeight.Medium)
            Words(status, 14.sp, family = KeelFont, weight = if (past) FontWeight.SemiBold else FontWeight.Normal, color = if (past) KeelColor.rust else KeelColor.ink2)
        }
        val still = LocalStill.current
        AnimatedVisibility(open, enter = if (still) EnterTransition.None else expandVertically(spring(0.85f, 420f)) + fadeIn(), exit = if (still) ExitTransition.None else shrinkVertically(spring(0.95f, 520f)) + fadeOut()) {
            Column(Modifier.padding(start = 18.dp, end = 18.dp, bottom = 16.dp), Arrangement.spacedBy(8.dp)) {
                if (check != null && reading != null) {
                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        Words(reading, if (part == Part.Height) 36.sp else 48.sp, Modifier.alignByBaseline(), KeelFont, FontWeight.Light, spacing = (-0.5).sp, line = 1.1f, lines = 1)
                        Words(part.unit, 13.sp, Modifier.alignByBaseline(), color = KeelColor.ink2)
                    }
                    Rail(check.share)
                    Words("Past the mark for 30 seconds, and Keel tells you.", 13.sp, color = KeelColor.ink2)
                } else Words(if (live && part == Part.Trunk) "Your hips are out of frame, so Keel cannot judge this. That is normal at a desk." else "No measurement right now.", 13.sp, color = KeelColor.ink2)
            }
        }
    }
}

/** How close a reading is to its limit. No numbers: the engine's limit is not in the degrees shown above it. */
@Composable private fun Rail(share: Double) {
    val ink = KeelColor.ink; val ember = KeelColor.ember
    val place by animateFloatAsState(min(share / 2, 1.0).toFloat(), if (LocalStill.current) snap() else tween(300))
    Canvas(Modifier.fillMaxWidth().height(26.dp).clearAndSetSemantics { contentDescription = "${(share * 100).toInt()} percent of the way to the limit" }) {
        val u = 1.dp.toPx()
        fun tick(x: Float, top: Float, colour: Color, width: Float) = drawLine(colour, Offset(x, size.height), Offset(x, top * u), width * u)
        for (i in 0..40) tick(2 * u + i / 40f * (size.width - 4 * u), if (i % 10 == 0) 12f else 18f, ink.copy(alpha = if (i > 20) 0.25f else 0.6f), 1f)
        tick(size.width / 2, 2f, ember, 2.5f)
        tick(2 * u + place * (size.width - 4 * u), 0f, ink, 3.5f)
    }
}

@Composable private fun Page(title: String, background: Brush, width: Dp, content: @Composable ColumnScope.() -> Unit) = Box(Modifier.fillMaxSize().background(background)) {
    val scroll = rememberScrollState()
    Column(Modifier.fillMaxSize().verticalScroll(scroll).padding(start = 48.dp, end = 48.dp, top = 84.dp, bottom = 48.dp), horizontalAlignment = Alignment.CenterHorizontally) {
        Column(Modifier.widthIn(max = width).fillMaxWidth()) { Words(title, 64.sp, Modifier.padding(bottom = 22.dp).semantics { heading() }, KeelFont, FontWeight.Medium, spacing = (-2).sp, line = 1.15f); content() }
    }
    VerticalScrollbar(rememberScrollbarAdapter(scroll), Modifier.align(Alignment.CenterEnd).fillMaxHeight().padding(vertical = 4.dp), style = defaultScrollbarStyle().copy(unhoverColor = LocalInk.current.copy(alpha = 0.18f), hoverColor = LocalInk.current.copy(alpha = 0.4f)))
}

@Composable private fun History(model: Model) = CompositionLocalProvider(LocalInk provides KeelColor.onGround) {
    Page("History", SolidColor(KeelColor.ground), 980.dp) {
        if (model.history.isEmpty()) Words("Your sessions will appear here once Keel has measured one.", 20.sp, family = KeelFont, color = KeelColor.onGround2)
        for (row in model.history) {
            Row(Modifier.padding(top = 8.dp, bottom = 18.dp), Arrangement.spacedBy(30.dp), Alignment.CenterVertically) {
                Column(Modifier.width(230.dp), Arrangement.spacedBy(4.dp)) {
                    Words(row.start?.let { SimpleDateFormat("EEEE d MMMM").format(Date((it * 1000).toLong())) } ?: "", 18.sp, family = KeelFont, weight = FontWeight.Medium)
                    Words("${spell(row.trackedSeconds)}, ${row.reminders} reminder${if (row.reminders == 1) "" else "s"}", 14.sp, color = KeelColor.onGround2)
                }
                Lanes(row.segments, row.start, row.end, Modifier.weight(1f), listOf(Part.Shoulders, Part.Head, Part.Height))
            }
            Box(Modifier.fillMaxWidth().padding(bottom = 18.dp).height(1.dp).background(KeelColor.onGround.copy(alpha = 0.14f)))
        }
    }
}

@Composable private fun Setup(model: Model) = Page("Set up", Brush.verticalGradient(listOf(KeelColor.sky, KeelColor.sky2)), 760.dp) {
    @Composable fun row(title: String, text: String, control: @Composable () -> Unit = {}) {
        Box(Modifier.fillMaxWidth().height(1.dp).background(KeelColor.line))
        Row(Modifier.padding(vertical = 20.dp), Arrangement.spacedBy(30.dp), Alignment.CenterVertically) {
            Column(Modifier.weight(1f), Arrangement.spacedBy(5.dp)) { Words(title, 19.sp, family = KeelFont, weight = FontWeight.Medium); Words(text, 14.sp, color = KeelColor.ink2, line = 1.4f) }
            control()
        }
    }
    row("Your usual position", "Keel compares you with how you normally sit. Teach it again if you change your chair or move the camera.") { KeelPill("Teach again") { model.recalibrate() } }
    row("Floating widget", "A small level that stays above your other windows.") { Switch(model.widgetOn, "Floating widget", KeelColor.ember) { model.widgetOn = it } }
    row("Notifications", "A notification when a lean has lasted 30 seconds. The widget changes either way.") { Switch(model.remindersOn, "Notifications", KeelColor.ember) { model.remindersOn = it } }
    row("Privacy", "Pictures from the camera are measured in memory on this computer, then dropped. Keel saves times and angles only, and connects to nothing.")
}
