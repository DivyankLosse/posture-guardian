package sunfold

import androidx.compose.animation.*
import androidx.compose.animation.core.*
import androidx.compose.foundation.*
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.*
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.*
import androidx.compose.ui.graphics.drawscope.*
import androidx.compose.ui.graphics.vector.PathParser
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.semantics.*
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.*
import core.*
import kotlin.math.max
import kotlin.math.min

@Composable fun activationLook() = ActivationLook(SunfoldColor.card, SunfoldColor.ink, SunfoldColor.ink2, SunfoldColor.button, SunfoldColor.onButton, SunfoldColor.tone, SunfoldColor.ember, Type.title)

/** The title typeface, set by each platform because they load fonts differently. */
object Type { var title: FontFamily = FontFamily.Serif }

fun drawing(pose: String?): ImageBitmap? = pose?.let { drawings[it] }?.let { Art.picture("concept-$it.webp") }

@Composable fun Title(text: String, size: TextUnit, modifier: Modifier = Modifier, line: Float = 1.12f, color: Color = LocalInk.current, lines: Int = Int.MAX_VALUE) = Words(text, size, modifier, Type.title, line = line, color = color, lines = lines, features = "lnum")
@Composable fun Main(text: String, modifier: Modifier = Modifier, enabled: Boolean = true, click: () -> Unit) = Pill(text, true, SunfoldColor.button, SunfoldColor.onButton, modifier, 17.sp, 52.dp, 28.dp, weight = FontWeight.SemiBold, enabled = enabled, click = click)
/** Shown only where a pose has no drawing yet. */
@Composable fun MissingDrawing(pose: String?, modifier: Modifier = Modifier) { if (drawing(pose) == null) Words("No drawing for this pose yet", 12.sp, modifier.clip(RoundedCornerShape(6.dp)).background(SunfoldColor.card).padding(9.dp, 4.dp), color = SunfoldColor.ink) }

/** The wall and the floor behind a pose. */
@Composable fun Plate(floor: Float = 0.28f) = Column(Modifier.fillMaxSize().background(SunfoldColor.bg)) {
    Spacer(Modifier.weight(1 - floor))
    Box(Modifier.weight(floor).fillMaxWidth().background(Brush.verticalGradient(listOf(SunfoldColor.floor, SunfoldColor.floor2))))
}

/** Where the sun is. It belongs to no screen: it crosses the sky on the week, stands behind the pose and becomes the timer. */
class Place(val x: Float, val y: Float, val d: Float)

@Composable fun Sun(place: Place, inSky: Boolean, tone: String, visible: Boolean = true, timer: Model? = null, stroke: Dp = 12.dp) {
    val spec: AnimationSpec<Float> = if (LocalStill.current) snap() else spring(0.9f, 60f)
    val x by animateFloatAsState(place.x, spec); val y by animateFloatAsState(place.y, spec); val d by animateFloatAsState(place.d, spec)
    val shown by animateFloatAsState(if (visible) 1f else 0f, tween(400)); val halo by animateFloatAsState(if (inSky) 0.9f else 0f, tween(600)); val ring by animateFloatAsState(if (timer != null) 1f else 0f, tween(500))
    val a = SunfoldColor.sunA; val b by animateColorAsState(if (inSky) a else SunfoldColor.sunB, tween(700)); val c by animateColorAsState(if (inSky) a else SunfoldColor.sunC, tween(700))
    val glow = Sky.tones.getValue(tone).let { it.of(it.glow) }
    val track = SunfoldColor.ring; val ember = SunfoldColor.ember
    Canvas(Modifier.fillMaxSize().clearAndSetSemantics {}) {
        val centre = Offset(x, y) * density; val r = d / 2 * density
        if (shown == 0f) return@Canvas
        if (halo > 0) drawCircle(Brush.radialGradient(listOf(glow.copy(alpha = halo), glow.copy(alpha = 0f)), centre, r * 5.2f), r * 5.2f, centre, shown)
        drawCircle(Brush.radialGradient(0f to a, 0.7f to b, 1f to c, center = centre + Offset(-0.32f * r, -0.4f * r), radius = r * 1.6f), r, centre, shown)
        if (timer != null && ring > 0) {
            // Full when the hold is done; dashed while the timer waits for the person.
            val waiting = timer.stage != Stage.Hold || (timer.withCamera && timer.live?.good != true)
            val w = stroke.toPx(); val o = r + w * 1.4f; val box = Size(o * 2, o * 2); val corner = centre - Offset(o, o)
            drawArc(track, 0f, 360f, false, corner, box, ring, Stroke(w, cap = StrokeCap.Round, pathEffect = if (waiting) PathEffect.dashPathEffect(floatArrayOf(2.dp.toPx(), w * 1.7f)) else null))
            val share = min(timer.held / (timer.pose?.hold ?: 1.0), 1.0).toFloat()
            if (share > 0) drawArc(ember, -90f, 360 * share, false, corner, box, ring, Stroke(w, cap = StrokeCap.Round))
        }
    }
}

/** The instructor on the floor in front of the sun, with a shadow under the points that touch it. */
@Composable fun PoseOnFloor(pose: String?, centre: Dp, floor: Dp, width: Dp, height: Dp) {
    val shade = SunfoldColor.shade
    Crossfade(pose, animationSpec = tween(if (LocalStill.current) 0 else 400)) { id ->
        val image = drawing(id) ?: return@Crossfade
        Canvas(Modifier.fillMaxSize()) {
            val ratio = image.width / image.height.toFloat(); val room = height.toPx()
            val tall = min(room, width.toPx() / ratio)
            val full = if (ratio < 0.6f) tall else min(tall, room * if (ratio > 2) 0.46f else 0.86f)
            val w = full * ratio; val bottom = floor.toPx() + 22.dp.toPx(); val wide = w * if (ratio < 0.6f) 1.1f else 1.14f
            shadow(shade, centre.toPx() - wide / 2, bottom - 26.dp.toPx(), wide, 44.dp.toPx())
            translate(centre.toPx() - w / 2, bottom - full) { scale(w / image.width, full / image.height, Offset.Zero) { drawImage(image, dstSize = IntSize(image.width, image.height), filterQuality = FilterQuality.High) } }
        }
    }
}

/** The person's own picture with the joints the checks read. */
@Composable fun CameraPicture(model: Model, modifier: Modifier = Modifier) = Box(modifier.background(Color.Black), Alignment.Center) {
    val picture = model.preview
    if (!model.cameraOn || picture == null) { Words(if (model.cameraOn) "One moment" else "Camera off", 14.sp, color = Color.White); return@Box }
    Image(picture, null, Modifier.fillMaxSize().graphicsLayer { scaleX = -1f }, contentScale = ContentScale.Crop)
    val off = SunfoldColor.jointOff
    Canvas(Modifier.fillMaxSize()) {
        val points = model.live?.points ?: return@Canvas
        if (!model.tracking) return@Canvas
        fun at(name: String) = points[name]?.let { Offset((1 - it[0]) * size.width, it[1] * size.height) }
        val tint = if (model.live?.good == true) Color.White else off; val w = max(2.dp.toPx(), size.width / 130)
        fun link(a: String, b: String) { drawLine(tint, at(a) ?: return, at(b) ?: return, w, StrokeCap.Round) }
        for (side in listOf("left", "right")) listOf("wrist", "elbow", "shoulder", "hip", "knee", "ankle").zipWithNext { a, b -> link("${side}_$a", "${side}_$b") }
        link("left_shoulder", "right_shoulder"); link("left_hip", "right_hip")
    }
}

enum class Glyph(path: String) {
    Pause("M7 5H10V19H7ZM14 5H17V19H14Z"), Play("M8 5L19 12L8 19Z"), Next("M6 5L15 12L6 19ZM16 5H18.5V19H16Z"), Close("M6.4 5L12 10.6L17.6 5L19 6.4L13.4 12L19 17.6L17.6 19L12 13.4L6.4 19L5 17.6L10.6 12L5 6.4Z"),
    Back("M15 4.6L16.4 6L10.4 12L16.4 18L15 19.4L7.6 12Z"), Swap("M3 6H15V14H13V8H5V14H9V16H3ZM11 12H21V19H11Z"), Size("M13 4H20V11H18V7.4L7.4 18H11V20H4V13H6V16.6L16.6 6H13Z"),
    Sound("M4 9H8L13 5V19L8 15H4ZM15.5 8.5C17.6 10.3 17.6 13.7 15.5 15.5L14.4 14.2C15.6 13 15.6 11 14.4 9.8Z"), Mute("M4 9H8L13 5V19L8 15H4ZM15 9.7L16 8.7L18 10.7L20 8.7L21 9.7L19 11.7L21 13.7L20 14.7L18 12.7L16 14.7L15 13.7L17 11.7Z"),
    Week("M12 4A8 8 0 0 1 20 12H4A8 8 0 0 1 12 4ZM3 14H21V16H3ZM6 18H18V20H6Z"), Poses("M12 3A2.2 2.2 0 1 1 12 7.4A2.2 2.2 0 1 1 12 3ZM4 9H20V11H14.5V21H12.8V16H11.2V21H9.5V11H4Z"), Log("M5 5H19V7H5ZM5 11H19V13H5ZM5 17H14V19H5Z"),
    Down("M6 8.6L12 14.6L18 8.6L19.4 10L12 17.4L4.6 10Z"), You("M12 3.5A4.2 4.2 0 1 1 12 11.9A4.2 4.2 0 1 1 12 3.5ZM4 20.5C4 16 7.5 13.6 12 13.6C16.5 13.6 20 16 20 20.5Z"),
    Tick("M9.6 16.2L5.4 12L4 13.4L9.6 19L20 8.6L18.6 7.2Z"), Forward("M9 4.6L7.6 6L13.6 12L7.6 18L9 19.4L16.4 12Z");
    val shape by lazy { PathParser().parsePathString(path).toPath() }
}
@Composable fun Icon(glyph: Glyph, size: Dp = 20.dp, color: Color = LocalInk.current) = Canvas(Modifier.size(size)) { scale(this.size.width / 24, this.size.width / 24, Offset.Zero) { drawPath(glyph.shape, color) } }

/** A line of setting with a switch, the whole row of which can be pressed. */
@Composable fun SwitchRow(title: String, text: String, on: Boolean, modifier: Modifier = Modifier, change: (Boolean) -> Unit) = Column(modifier) {
    Box(Modifier.fillMaxWidth().height(1.dp).background(SunfoldColor.line))
    Row(Modifier.heightIn(min = 64.dp).padding(vertical = 10.dp), Arrangement.spacedBy(16.dp), Alignment.CenterVertically) {
        Column(Modifier.weight(1f), Arrangement.spacedBy(3.dp)) { Words(title, 16.sp, weight = FontWeight.Medium); Words(text, 13.sp, color = SunfoldColor.ink2) }
        Switch(on, title, SunfoldColor.ember, change)
    }
}

/** Controls floating over the scene sit on a solid panel. */
@Composable fun Modifier.floating(shape: Shape = CircleShape) = shadow(10.dp, shape, ambientColor = Color.Black.copy(alpha = 0.25f), spotColor = Color.Black.copy(alpha = 0.25f)).clip(shape).background(SunfoldColor.card)
