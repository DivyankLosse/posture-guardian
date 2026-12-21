package sunfold

import androidx.compose.animation.Crossfade
import androidx.compose.animation.core.*
import androidx.compose.foundation.*
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.layout.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clipToBounds
import androidx.compose.ui.draw.drawBehind
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.*
import androidx.compose.ui.graphics.drawscope.*
import androidx.compose.ui.platform.LocalWindowInfo
import androidx.compose.ui.semantics.*
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.*
import core.*
import kotlinx.serialization.Serializable
import kotlinx.serialization.json.Json
import kotlin.math.max
import kotlin.math.min
import kotlin.math.sin

/** Opens every picture of one sky ahead of time, so the week never stutters. Not for the main thread. */
fun warm(tone: String) { for (part in listOf("cloud", "far-hills", "middle-hills", "near-hills", "path", "bloom", "frond", "grass")) Art.picture("$tone-$part.webp") }

/** Colours of the sky for each of the seven days and for night, taken from the drawing itself. */
object Sky {
    @Serializable data class Tone(val sk1: String, val sk2: String, val sk3: String, val sun: String, val glow: String, val nearS: String, val ground: String) { fun of(hex: String) = Color(0xFF000000 or hex.drop(1).toLong(16)) }
    val tones: Map<String, Tone> by lazy { Json { ignoreUnknownKeys = true }.decodeFromString(Art.read("sky.json")!!.decodeToString()) }
    fun name(day: Int, dark: Boolean) = if (dark) "night" else "day${day.coerceIn(0, 6) + 1}"
}

/** The shape of the path, in the drawing's own units (2900 wide, 790 high). */
object Ground {
    const val WIDTH = 2900f
    /** Where the drawn path stops. The view never goes past it. */
    const val END = 2740f
    val stops = listOf(330f, 690f, 1050f, 1410f, 1770f, 2130f, 2490f)
    fun path(x: Float) = 604 + sin(x / 270 + 0.6f) * 24 + sin(x / 121 + 2) * 6 + 92 + sin(x / 115) * 17
}

@Composable private fun moving() = !LocalStill.current && LocalWindowInfo.current.isWindowFocused
/** Swings between -1 and 1 while the window is in use and motion is allowed. Read it only while drawing. */
@Composable private fun swing(period: Int): State<Float> = if (moving()) rememberInfiniteTransition().animateFloat(-1f, 1f, infiniteRepeatable(tween(period, easing = FastOutSlowInEasing), RepeatMode.Reverse)) else remember { mutableStateOf(0f) }

private class Layer(val name: String, val depth: Float, val x: Float, val y: Float, val w: Float, val h: Float)
private val layers = listOf(Layer("far-hills", 0.22f, 0f, 290f, 1800f, 350f), Layer("middle-hills", 0.4f, 0f, 330f, 2040f, 390f), Layer("near-hills", 0.66f, 0f, 340f, 2400f, 460f), Layer("path", 1f, 0f, 320f, 2900f, 620f))
private val clouds = listOf(Triple(180f, 120f, 1f), Triple(760f, 190f, 0.8f), Triple(1180f, 100f, 1.1f))
private class Plant(val x: Float, val size: Float, val flip: Float)
private val plants = listOf(Plant(40f, 1.1f, 1f), Plant(1290f, 1.05f, 1f), Plant(1640f, 1.05f, -1f), Plant(2480f, 1.1f, 1f), Plant(3420f, 1.1f, -1f))
private class Part(val name: String, val x: Float, val y: Float, val w: Float, val h: Float, val atX: Float, val atY: Float, val angle: Float)
private val parts = listOf(Part("bloom", -24f, -104f, 52f, 112f, -70f, -44f, 2f), Part("frond", -90f, -290f, 260f, 310f, 0f, 0f, 1.6f), Part("grass", -80f, -110f, 160f, 120f, 90f, -44f, 2.4f))

@Composable fun SkyView(tone: String) = Crossfade(tone, animationSpec = tween(if (LocalStill.current) 0 else 700)) {
    val t = Sky.tones.getValue(it)
    Box(Modifier.fillMaxSize().background(Brush.verticalGradient(0f to t.of(t.sk1), 0.34f to t.of(t.sk2), 0.62f to t.of(t.sk3))))
}

/** A drawn person standing at [x] on the path, or [x] from the left edge of the view when they walk along with it. [waist] is where the breathing upper body meets the still legs. */
class Person(val name: String, val x: Float, val height: Float, val waist: Float, val shadow: Float, val drop: Float, val walks: Boolean = false)

/**
 * Hills, path and plants. Each layer moves at its own speed, which gives the depth.
 * [k] is how much the drawing is enlarged, [camera] the first unit of the path in view, [lift] moves the scene up from the bottom edge.
 */
@Composable fun Hills(tone: String, camera: Float, k: Float, lift: Dp = 0.dp, days: List<String>? = null, done: List<Int> = emptyList(), today: Int? = null, person: Person? = null, pick: (Int) -> Unit = {}) = BoxWithConstraints(Modifier.fillMaxSize().clipToBounds()) {
    val still = LocalStill.current; val dark = LocalDark.current
    val at = animateFloatAsState(camera, if (still) snap() else spring(1f, 45f))
    val trail = animateFloatAsState(done.maxOrNull()?.let { Ground.stops[min(it, 6)] } ?: 0f, if (still) snap() else tween(900))
    val top = maxHeight.value - 790 * k - lift.value
    val sway = plants.indices.map { swing(4200 + it * 500) }; val breath = swing(2600)
    val trailColour = SunfoldColor.stopDone; val shade = SunfoldColor.shade

    fun DrawScope.units(left: Float, draw: DrawScope.() -> Unit) = translate(-left * k * density, top * density) { scale(k * density, k * density, Offset.Zero, draw) }
    fun DrawScope.put(name: String, x: Float, y: Float, w: Float, h: Float, alpha: Float = 1f) {
        val image = Art.picture(name) ?: return
        // Destination sizes are whole units; scaling first keeps fractions exact.
        translate(x, y) { scale(w / image.width, h / image.height, Offset.Zero) { drawImage(image, dstSize = IntSize(image.width, image.height), alpha = alpha, filterQuality = FilterQuality.Medium) } }
    }

    Crossfade(tone, animationSpec = tween(if (still) 0 else 700)) { shown ->
        Canvas(Modifier.fillMaxSize()) {
            for ((x, y, s) in clouds) units(at.value * 0.12f) { put("$shown-cloud.webp", x, y, 260 * s, 40 * s, if (shown == "night") 0.16f else 0.5f) }
            if (lift.value > 0) { val end = (top + 935 * k) * density; drawRect(Sky.tones.getValue(shown).let { it.of(it.ground) }, Offset(0f, end), Size(size.width, size.height - end)) }
            val view = size.width / density / k
            // On a very wide, low screen a distant layer would end before the edge, so it is drawn wider.
            for (l in layers) units(at.value * l.depth) { put("$shown-${l.name}.webp", l.x, l.y, max(l.w, (Ground.WIDTH - view).coerceAtLeast(0f) * l.depth + view - l.x), l.h) }
        }
    }
    Canvas(Modifier.fillMaxSize()) {
        units(at.value) {
            if (trail.value > 136) {
                val path = Path().apply { moveTo(120f, Ground.path(120f)); var x = 136f; while (x <= trail.value) { lineTo(x, Ground.path(x)); x += 16 } }
                drawPath(path, trailColour, style = Stroke(9f, cap = StrokeCap.Round))
            }
            person?.let { p ->
                val here = if (p.walks) at.value + p.x else p.x
                val image = Art.picture("concept-${p.name}.webp") ?: return@let
                val w = p.height * image.width / image.height; val y = Ground.path(here) + p.drop
                shadow(shade, here - w * p.shadow * 0.62f, y - 21, w * p.shadow * 1.3f, 34f)
                val dim = if (dark) ColorFilter.tint(Color(0.86f, 0.86f, 0.9f), BlendMode.Modulate) else null
                fun half(from: Float, to: Float) = clipRect(here - w, y - p.height * (1 - from), here + w, y - p.height * (1 - to)) {
                    translate(here - w / 2, y - p.height) { scale(w / image.width, p.height / image.height, Offset.Zero) { drawImage(image, filterQuality = FilterQuality.High, dstSize = IntSize(image.width, image.height), colorFilter = dim) } }
                }
                half(p.waist, 1f)
                val b = (breath.value + 1) / 2
                scale(1 + 0.005f * b, 1 + 0.009f * b, Offset(here, y - p.height * (1 - p.waist))) { half(-0.1f, p.waist + 0.002f) }
            }
        }
    }
    Crossfade(tone, animationSpec = tween(if (still) 0 else 700)) { shown ->
        Canvas(Modifier.fillMaxSize()) {
            plants.forEachIndexed { i, plant ->
                units(at.value * 1.35f) {
                    translate(plant.x, 850f) {
                        for (p in parts) {
                            val s = when (p.name) { "frond" -> plant.size; "bloom" -> 1.2f; else -> 1.1f }
                            translate(p.atX, p.atY) { rotate(p.angle * sway[i].value, Offset.Zero) { scale(if (p.name == "frond") plant.flip * s else s, s, Offset.Zero) { put("$shown-${p.name}.webp", p.x, p.y, p.w, p.h) } } }
                        }
                    }
                }
            }
        }
    }
    // Last, so that no plant covers a name.
    if (days != null) for (i in days.indices.take(7)) {
        val fill = if (i in done) SunfoldColor.stopDone else if (i == today) SunfoldColor.stopToday else SunfoldColor.stopLater
        val rim = Sky.tones.getValue(tone).let { it.of(it.nearS) }
        val size = max(k, 0.82f)     // stays readable and easy to touch on small screens
        Column(Modifier.offset { IntOffset((((Ground.stops[i] - at.value) * k - 65 * size) * density).toInt(), ((top + Ground.path(Ground.stops[i]) * k - 17 * size) * density).toInt()) }.size((130 * size).dp, (84 * size).dp)
            .clickable(remember { MutableInteractionSource() }, null, role = Role.Button) { pick(i) }.clearAndSetSemantics { contentDescription = "Day ${i + 1}, ${days[i]}${if (i in done) ", done" else if (i == today) ", next" else ""}"; onClick { pick(i); true } },
            horizontalAlignment = Alignment.CenterHorizontally) {
            Box(Modifier.size((62 * size).dp, (40 * size).dp).drawBehindEllipses(rim, fill), Alignment.TopCenter) { Words("${i + 1}", (17 * size).sp, Modifier.padding(top = (5 * size).dp), weight = FontWeight.SemiBold, color = SunfoldColor.onStop) }
            Box { Words(days[i], (14 * size).sp, Modifier.offset(0.dp, 1.dp), weight = FontWeight.SemiBold, color = Color.Black.copy(alpha = 0.45f), lines = 1); Words(days[i], (14 * size).sp, weight = FontWeight.SemiBold, color = Color.White, lines = 1) }
        }
    }
}

private fun Modifier.drawBehindEllipses(rim: Color, fill: Color) = then(Modifier.drawBehind { drawOval(rim.copy(alpha = 0.55f), Offset(0f, size.height * 0.12f), Size(size.width, size.height * 0.88f)); drawOval(fill, Offset(size.width * 0.016f, 0f), Size(size.width * 0.968f, size.height * 0.85f)) })

/** A soft shadow under whatever touches the ground. */
fun DrawScope.shadow(colour: Color, x: Float, y: Float, w: Float, h: Float) = translate(x, y) {
    scale(w / h, 1f, Offset.Zero) { drawCircle(Brush.radialGradient(listOf(colour.copy(alpha = 0.7f), colour.copy(alpha = 0f)), Offset(h / 2, h / 2), h / 2), h / 2, Offset(h / 2, h / 2)) }
}
