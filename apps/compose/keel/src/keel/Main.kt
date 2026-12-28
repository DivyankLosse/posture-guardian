package keel

import androidx.compose.animation.core.*
import androidx.compose.foundation.*
import androidx.compose.foundation.gestures.*
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.awt.ComposeDialog
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.shadow
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.*
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.drawscope.clipPath
import androidx.compose.ui.graphics.drawscope.rotate
import androidx.compose.ui.graphics.painter.BitmapPainter
import androidx.compose.ui.input.key.*
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.semantics.*
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.*
import androidx.compose.ui.window.*
import core.*
import kotlinx.coroutines.delay
import java.awt.Dimension
import java.awt.GraphicsEnvironment
import java.awt.MouseInfo
import java.awt.Point
import java.awt.Window as AwtWindow

fun main() {
    setUpArt()
    val state = mutableStateOf(true)
    var forward by mutableStateOf(0)
    if (!Single("Keel") { state.value = true; forward++ }.first) return
    application(exitProcessOnExit = true) {
        val tray = rememberTrayState()
        val model = remember { Model(desktopLicense("keel")) { title, text -> tray.sendNotification(Notification(title, text)) } }
        var shown by state
        val icon = remember { BitmapPainter(Art.picture("icon.png")!!) }
        fun quit() { model.quit(); exitApplication() }
        fun open() { shown = true; forward++ }

        Tray(icon, tray, "${AppInfo.keel}: ${model.word}", onAction = ::open) {
            Item("Open ${AppInfo.keel}", onClick = ::open)
            if (model.canPause) Item(if (model.phase == Phase.Paused) "Resume" else "Pause") { model.togglePause() }
            CheckboxItem("Widget while minimized", model.widgetWanted) { model.widgetWanted = it }
            Separator()
            Item("Quit ${AppInfo.keel}", onClick = ::quit)
        }

        val place = rememberWindowState(size = DpSize(1240.dp, 820.dp), position = WindowPosition(Alignment.Center))
        // Closing the window keeps a running session going in the tray; with nothing running it quits.
        Window({ if (model.canPause) { shown = false; tray.sendNotification(Notification("${AppInfo.keel} is still watching", "Open it or quit it from the icon by the clock.")) } else quit() }, place, shown, AppInfo.keel, icon, onPreviewKeyEvent = { keys(it, model) }) {
            LaunchedEffect(Unit) { window.minimumSize = Dimension(1020, 730) }
            LaunchedEffect(forward) { if (forward > 0) { place.isMinimized = false; window.toFront() } }
            Look {
                val dark = LocalDark.current
                val top = if (model.tab == Tab.History) KeelColor.ground else KeelColor.sky
                LaunchedEffect(top, dark, shown) { paintTitleBar(window, top, dark || model.tab == Tab.History) }
                Activation(model.license, ActivationLook(KeelColor.panel, KeelColor.ink, KeelColor.ink2, KeelColor.ink, KeelColor.sky, KeelColor.ink.copy(alpha = 0.08f), KeelColor.rust, KeelFont)) { MainScreen(model) }
            }
        }
        // The widget stands in for the main window, so only one of them is on screen.
        val away = !shown || place.isMinimized
        LaunchedEffect(away) { if (!away) model.widgetAway = false }
        if (away && model.widgetWanted) Widget(model, ::open)
    }
}

private fun keys(event: KeyEvent, model: Model): Boolean {
    // With the dialog open everything goes to its field, except Escape.
    if (model.license.asking) return (event.type == KeyEventType.KeyDown && event.key == Key.Escape).also { if (it) model.license.asking = false }
    if (event.type != KeyEventType.KeyDown || !(event.isCtrlPressed || event.isMetaPressed)) return false
    when {
        event.key == Key.One -> model.tab = Tab.Now
        event.key == Key.Two -> model.tab = Tab.History
        event.key == Key.Three -> model.tab = Tab.Report
        event.key == Key.Four -> model.tab = Tab.Setup
        event.key == Key.P && event.isShiftPressed && model.canPause -> model.togglePause()
        event.key == Key.R && model.canPause -> model.recalibrate()
        event.key == Key.E && model.canPause -> model.end()
        else -> return false
    }
    return true
}

private val screens get() = GraphicsEnvironment.getLocalGraphicsEnvironment().screenDevices.map { it.defaultConfiguration }
private fun area(point: Point) = (screens.find { it.bounds.contains(point) } ?: GraphicsEnvironment.getLocalGraphicsEnvironment().defaultScreenDevice.defaultConfiguration).let {
    val edge = java.awt.Toolkit.getDefaultToolkit().getScreenInsets(it)
    java.awt.Rectangle(it.bounds.x + edge.left, it.bounds.y + edge.top, it.bounds.width - edge.left - edge.right, it.bounds.height - edge.top - edge.bottom)
}

/** Follows the pointer with the window. A press that does not travel counts as a click. */
private fun Modifier.movesWindow(window: AwtWindow, moved: () -> Unit, click: (() -> Unit)? = null) = pointerInput(window, click) {
    awaitEachGesture {
        awaitFirstDown().consume()
        val grab = MouseInfo.getPointerInfo().location; val home = window.location
        var travelled = false
        do {
            val event = awaitPointerEvent()
            val now = MouseInfo.getPointerInfo().location
            if (travelled || now.distance(grab) > 4) { travelled = true; window.setLocation(home.x + now.x - grab.x, home.y + now.y - grab.y) }
        } while (event.changes.any { it.pressed })
        if (travelled) moved() else click?.invoke()
    }
}

private val closed = Dimension(92, 92)
private val opened = Dimension(348, 178)

/** Floats above other windows without taking the keyboard from them when it appears. */
@Composable private fun Widget(model: Model, openMain: () -> Unit) {
    val store = remember { Store("keel") }
    val home = remember {
        val first = area(Point(0, 0)); val saved = Point(store.get("widgetX", -1), store.get("widgetY", -1))
        if (screens.any { it.bounds.contains(saved.x + 46, saved.y + 46) } && saved.x >= 0) saved else Point(first.x + first.width - 110, first.y + 18)
    }
    DialogWindow(create = {
        ComposeDialog().apply {
            isUndecorated = true; isTransparent = true; isAlwaysOnTop = true; isResizable = false; isAutoRequestFocus = false; title = "${AppInfo.keel} widget"
            size = closed; location = home
        }
    }, dispose = { it.dispose() }) {
        var open by remember { mutableStateOf(false) }
        fun remember() { if (!open) { home.location = window.location; store.set("widgetX", home.x); store.set("widgetY", home.y) } }
        var byHand by remember { mutableStateOf(false) }
        val still = LocalStill.current
        LaunchedEffect(open) {
            if (open) {
                val room = area(home)
                window.setBounds(home.x.coerceIn(room.x + 4, room.x + room.width - opened.width - 4), home.y.coerceIn(room.y + 4, room.y + room.height - opened.height - 4), opened.width, opened.height)
                byHand = false
            } else if (window.width > closed.width) {
                if (!still) delay(260)
                val at = if (byHand) window.location else home
                window.setBounds(at.x, at.y, closed.width, closed.height); remember()
            }
        }
        Look {
            CompositionLocalProvider(LocalInk provides KeelColor.ink) {
                WidgetFace(model, open, Modifier.movesWindow(window, { if (open) byHand = true else remember() }), Modifier.movesWindow(window, { if (open) byHand = true else remember() }) { open = !open }, { open = !open }, openMain)
            }
        }
    }
}

@Composable private fun WidgetFace(model: Model, open: Boolean, drag: Modifier, dragOrClick: Modifier, toggle: () -> Unit, openMain: () -> Unit) {
    val change: FiniteAnimationSpec<Dp> = if (LocalStill.current) snap() else spring(0.88f, 480f)
    val w by animateDpAsState(if (open) 332.dp else 80.dp, change); val h by animateDpAsState(if (open) 162.dp else 80.dp, change)
    val shape = RoundedCornerShape(if (open) 30.dp else 40.dp)
    Box(Modifier.padding(6.dp)) {
        Column(Modifier.size(w, h).shadow(5.dp, shape).clip(shape).background(KeelColor.panel).border(1.dp, KeelColor.line, shape).then(drag).padding(if (open) 14.dp else 8.dp)
            .onKeyEvent { if (open && it.key == Key.Escape && it.type == KeyEventType.KeyDown) { toggle(); true } else false }, Arrangement.SpaceBetween) {
            Row(horizontalArrangement = Arrangement.spacedBy(12.dp), verticalAlignment = Alignment.CenterVertically) {
                Dial(settled(model.lean), model.isLive, dragOrClick.size(64.dp).semantics { contentDescription = "${model.word}. ${if (open) "Close" else "Open"} controls"; role = Role.Button; onClick { toggle(); true } })
                if (open) Column(Modifier.weight(1f)) {
                    Words(model.word, if (model.word.length > 9) 20.sp else 24.sp, family = KeelFont, weight = FontWeight.Medium, spacing = (-0.5).sp, lines = 1)
                    Words(model.widgetLine, 13.sp, color = KeelColor.ink2, lines = 2, line = 1.2f)
                }
                if (open) Row(Modifier.align(Alignment.Top), Arrangement.spacedBy(4.dp)) { Away(model); Off(model) }
            }
            if (open) Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                @Composable fun wide(text: String, filled: Boolean, click: () -> Unit) = Pill(text, filled, KeelColor.ink, KeelColor.sky, Modifier.weight(1f), 14.sp, 40.dp, 8.dp, 16.dp, FontWeight.SemiBold, idle = KeelColor.ink.copy(alpha = 0.1f), click = click)
                if (model.canPause) wide(if (model.phase == Phase.Paused) "Resume" else "Pause", true) { model.togglePause() }
                wide("Open ${AppInfo.keel}", !model.canPause) { openMain(); toggle() }
            }
        }
        if (!open) { Box(Modifier.align(Alignment.TopStart).offset((-6).dp, (-6).dp)) { Off(model) }; Box(Modifier.align(Alignment.TopEnd).offset(6.dp, (-6).dp)) { Away(model) } }
    }
}

@Composable private fun Away(model: Model) = Corner("Put the widget away into the tray", false) { model.widgetAway = true }
@Composable private fun Off(model: Model) = Corner("Turn the widget off", true) { model.widgetOn = false }

@Composable private fun Corner(label: String, cross: Boolean, click: () -> Unit) {
    val ink = KeelColor.ink
    Canvas(Modifier.size(24.dp).clip(CircleShape).background(KeelColor.panel).border(1.dp, KeelColor.line, CircleShape).clickable(role = Role.Button, onClick = click).semantics { contentDescription = label }) {
        val r = 4.dp.toPx(); val c = center
        if (cross) { drawLine(ink, c + Offset(-r, -r), c + Offset(r, r), 1.6.dp.toPx(), StrokeCap.Round); drawLine(ink, c + Offset(-r, r), c + Offset(r, -r), 1.6.dp.toPx(), StrokeCap.Round) }
        else drawLine(ink, c + Offset(-r, 0f), c + Offset(r, 0f), 1.6.dp.toPx(), StrokeCap.Round)
    }
}

/** The horizon in miniature: ground, sun and the same tilt, exaggerated so it reads at this size. */
@Composable private fun Dial(lean: Float, live: Boolean, modifier: Modifier) {
    val sky = KeelColor.sky; val ember = KeelColor.ember; val ground = KeelColor.ground; val ink = KeelColor.ink
    Canvas(modifier.clip(CircleShape)) {
        val u = size.width / 64
        drawRect(sky)
        drawCircle(ember, 13.5f * u, center + Offset((3 + lean * 0.5f) * u, 0f), if (live) 1f else 0.2f)
        rotate(lean * 1.5f, center) { drawRect(ground, Offset(-28 * u, center.y + 2 * u), Size(120 * u, 60 * u)) }
        drawCircle(ink.copy(alpha = 0.35f), size.width / 2 - 0.5f * u, style = Stroke(u))
    }
}
