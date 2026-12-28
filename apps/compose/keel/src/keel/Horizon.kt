package keel

import androidx.compose.animation.core.*
import androidx.compose.foundation.*
import androidx.compose.foundation.layout.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.*
import androidx.compose.ui.graphics.drawscope.*
import androidx.compose.ui.semantics.clearAndSetSemantics
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.text.*
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.platform.Font
import androidx.compose.ui.unit.*
import core.*
import java.text.DateFormat
import java.util.Date
import kotlin.math.abs
import kotlin.math.max
import kotlin.math.min

val KeelFont = FontFamily(Font("keel-light.ttf", FontWeight.Light), Font("keel-regular.ttf", FontWeight.Normal), Font("keel-medium.ttf", FontWeight.Medium), Font("keel-semibold.ttf", FontWeight.SemiBold))

@Composable fun settled(value: Double): Float {
    val spec: AnimationSpec<Float> = if (LocalStill.current) snap() else spring(dampingRatio = 0.84f, stiffness = 60f)
    return animateFloatAsState(value.toFloat(), spec).value
}
@Composable private fun faded(value: Float) = animateFloatAsState(value, if (LocalStill.current) snap() else tween(350)).value

fun horizonBelow(height: Dp) = max(236f, height.value * 0.306f).dp

/** The scene: a horizon that tilts with the shoulders, the word standing on it and the figure rising behind it. */
@Composable fun Horizon(model: Model) {
    val lean = settled(model.lean); val headLean = settled(model.headLean)
    val live = model.isLive
    val glow = faded(if (live) (if (model.flagged != null) 1f else 0.72f) else 0.2f)
    val figure = faded(if (model.phase == Phase.Watching && !live) 0.35f else 1f)
    val colourful = live || model.phase in listOf(Phase.Welcome, Phase.Starting, Phase.Calibrating)
    val saturation = faded(if (colourful) 1f else 0.55f)
    val dark = LocalDark.current
    val ember = KeelColor.ember; val gold = KeelColor.gold; val ink = KeelColor.ink; val ground = KeelColor.ground
    val body = Art.picture("portrait-body.png")!!; val head = Art.picture("portrait-head.png")!!; val contour = Art.picture("portrait-contour.png")!!
    val measurer = rememberTextMeasurer()
    // The old word leaves before the next arrives, so two never overlap.
    var shown by remember { mutableStateOf(model.word) }
    val present = remember { Animatable(1f) }
    val still = LocalStill.current
    LaunchedEffect(model.word) {
        if (shown != model.word) {
            if (!still) present.animateTo(0f, tween(120))
            shown = model.word
            present.animateTo(1f, if (still) snap() else tween(240))
        }
    }

    Box(Modifier.fillMaxSize().background(Brush.verticalGradient(listOf(KeelColor.sky, KeelColor.sky2))).clearAndSetSemantics {}) {
        Canvas(Modifier.fillMaxSize()) {
            val w = size.width / density; val h = size.height / density
            val k = h / 790; val x = w * 0.6f; val y = h - max(236f, h * 0.306f)
            scale(density, density, Offset.Zero) {
                val sun = Offset(x + lean * 9, y - 192 * k + abs(lean) * 5)
                drawCircle(Brush.radialGradient(0f to ember.copy(alpha = if (dark) 0.95f else 0.75f), 0.42f to gold.copy(alpha = if (dark) 0.75f else 0.6f), 0.68f to gold.copy(alpha = if (dark) 0.2f else 0.3f), 1f to gold.copy(alpha = 0f), center = sun, radius = 330 * k), 330 * k, sun, glow)

                // The drawing is 400 x 580 units starting at y = 40. Pivots are the neck and the waist.
                translate(x - 200 * k, y - 190 * k - 290 * k + 24 * k) {
                    scale(k, k, Offset.Zero) {
                        val filter = if (saturation < 0.999f) ColorFilter.colorMatrix(ColorMatrix().apply { setToSaturation(saturation) }) else null
                        fun picture(image: ImageBitmap, alpha: Float) = drawImage(image, dstSize = IntSize(400, 580), alpha = alpha * figure, colorFilter = filter, filterQuality = FilterQuality.High)
                        rotate(lean * 0.9f, Offset(200f, 396f)) {
                            picture(body, 1f)
                            if (live) { picture(contour, min(abs(lean) / 8, 1f) * 0.75f); measure(Offset(62f, 384f), Offset(338f, 384f), k) }
                        }
                        rotate(headLean * 0.8f, Offset(200f, 340f)) {
                            picture(head, 1f)
                            if (live) measure(Offset(106f, 200f), Offset(294f, 200f), k)
                        }
                    }
                }

                rotate(lean * 0.3f, Offset(x, y)) {
                    drawRect(ground, Offset(-w * 0.3f, y), Size(w * 1.6f, h))
                    for (i in -60..60) {
                        val tx = x + i * 22
                        if (abs(tx - x) > 206 * k) drawLine(ink.copy(alpha = 0.42f), Offset(tx, y - 2), Offset(tx, y - if (i % 5 == 0) 19 else 10), 1f)
                    }
                    drawRect(ember, Offset(-w * 0.3f, y - 1), Size(w * 1.6f, 2.5f))
                }
            }
            // Text is measured in real pixels, so it is placed outside the scaled part.
            rotate(lean * 0.3f, Offset(x * density, y * density)) {
                val long = shown.length > 7; val name = shown == AppInfo.keel
                val points = min(148f, w * 0.098f) * if (long) 0.56f else if (name) 0.86f else 1f     // the app name is longer and has a descender
                val style = TextStyle(ink, (points / fontScale).sp, FontWeight.Medium, fontFamily = KeelFont, letterSpacing = (-3 / fontScale).sp)
                val text = measurer.measure(shown, style, softWrap = false, maxLines = 1)
                drawText(text, topLeft = Offset(44 * density, (y - points * if (name) 0.24f else 0.13f) * density - text.firstBaseline), alpha = present.value)
            }
        }
    }
}

/** A line between the two points the engine measured, drawn on the figure. */
private fun DrawScope.measure(a: Offset, b: Offset, k: Float) {
    drawLine(Color.White, a, b, 2.2f / k)
    for (p in listOf(a, b)) { drawCircle(Color.Black, 5.5f / k, p); drawCircle(Color.White, 5.5f / k, p, style = Stroke(2.2f / k)) }
}

private fun clock(t: Double) = DateFormat.getTimeInstance(DateFormat.SHORT).format(Date((t * 1000).toLong()))

/** When each part was past its limit, drawn along the session. */
@Composable fun Lanes(segments: List<Segment>, start: Double?, end: Double?, modifier: Modifier = Modifier, parts: List<Part> = Part.entries) {
    val quiet = KeelColor.onGround2; val plain = KeelColor.onGround; val drift = KeelColor.drift
    Column(modifier, Arrangement.spacedBy(11.dp)) {
        for (part in parts) {
            val own = segments.filter { it.check == part.id }
            val past = own.filter { it.state == "drifting" }
            Row(Modifier.height(17.dp).clearAndSetSemantics { contentDescription = "${part.label}: " + if (past.isEmpty()) "no long drift" else "past the limit ${past.size} times, ${spell(past.sumOf { it.end - it.start })} in all" }, Arrangement.spacedBy(12.dp), Alignment.CenterVertically) {
                Words(part.label, 13.sp, Modifier.width(74.dp), color = quiet, lines = 1)
                Canvas(Modifier.weight(1f).height(16.dp)) {
                    val mid = size.height / 2
                    fun line(a: Float, b: Float, colour: Color, width: Dp, dash: PathEffect? = null) = drawLine(colour, Offset(a, mid), Offset(b, mid), width.toPx(), StrokeCap.Round, dash)
                    if (start == null || end == null || end <= start || own.none { it.state != "unavailable" }) {
                        line(2f, size.width - 2, quiet.copy(alpha = 0.55f), 2.dp, PathEffect.dashPathEffect(floatArrayOf(1f, 6.dp.toPx())))
                    } else {
                        val edge = 7.dp.toPx()
                        fun place(t: Double) = edge + ((t - start) / (end - start)).toFloat() * (size.width - 2 * edge)
                        for (s in own) if (s.state != "unavailable") line(place(s.start), place(s.end), plain.copy(alpha = 0.36f), 3.dp)
                        for (s in past) line(place(s.start), max(place(s.end), place(s.start) + 1), drift, 12.dp)
                    }
                }
            }
        }
        if (start != null && end != null) Row(Modifier.fillMaxWidth().padding(start = 86.dp), Arrangement.SpaceBetween) { Words(clock(start), 13.sp, color = quiet); Words(clock(end), 13.sp, color = quiet) }
    }
}
