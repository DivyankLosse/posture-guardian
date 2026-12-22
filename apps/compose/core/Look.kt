package core

import androidx.compose.animation.core.*
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.interaction.collectIsPressedAsState
import androidx.compose.foundation.clickable
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.selection.toggleable
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.BasicText
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.alpha
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.selected
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.LineHeightStyle
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextDecoration
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.*

val LocalDark = staticCompositionLocalOf { false }
/** True when the person asked their system for less movement. */
val LocalStill = staticCompositionLocalOf { false }
val LocalInk = compositionLocalOf { Color.Black }

@Composable fun adaptive(light: Long, dark: Long) = Color(if (LocalDark.current) dark else light)

/** Small settings that stay on the device. */
interface Prefs {
    fun get(key: String, other: Boolean): Boolean
    fun get(key: String, other: Int): Int
    fun set(key: String, value: Boolean)
    fun set(key: String, value: Int)
    fun text(key: String): String?
    fun text(key: String, value: String?)
}

interface Voice {
    fun say(text: String)
    fun stop()
}

/** Files that ship with the app. Each platform says how to read and decode them. */
object Art {
    lateinit var read: (String) -> ByteArray?
    lateinit var decode: (ByteArray) -> ImageBitmap
    /** For pictures shown small. The same as [decode] unless a platform is short of memory. */
    var decodeSmall: (ByteArray) -> ImageBitmap = { decode(it) }
    var keep = 24
    private val kept = LinkedHashMap<String, ImageBitmap?>(32, 0.75f, true)
    private val small = HashMap<String, ImageBitmap?>()
    fun picture(name: String): ImageBitmap? {
        synchronized(kept) { if (name in kept) return kept[name] }
        val fresh = read(name)?.let(decode)     // outside the lock: opening a large picture takes a while
        synchronized(kept) { kept[name] = fresh; while (kept.size > keep) kept.remove(kept.keys.first()) }
        return fresh
    }
    fun thumbnail(name: String): ImageBitmap? = synchronized(small) { small.getOrPut(name) { read(name)?.let(decodeSmall) } }
}

@Composable fun Words(
    text: String, size: TextUnit, modifier: Modifier = Modifier, family: FontFamily = FontFamily.Default, weight: FontWeight = FontWeight.Normal,
    color: Color = LocalInk.current, spacing: TextUnit = TextUnit.Unspecified, line: Float = 1.3f, align: TextAlign = TextAlign.Start, lines: Int = Int.MAX_VALUE, underline: Boolean = false, features: String? = null,
) = BasicText(text, modifier, TextStyle(color, size, weight, fontFamily = family, letterSpacing = spacing, fontFeatureSettings = features, lineHeight = size * line, textAlign = align,
    textDecoration = if (underline) TextDecoration.Underline else null, lineHeightStyle = LineHeightStyle(LineHeightStyle.Alignment.Center, LineHeightStyle.Trim.None)),
    maxLines = lines, overflow = TextOverflow.Ellipsis)

/** A pill with a label. Filled means chosen or the main action. */
@Composable fun Pill(text: String, filled: Boolean, fill: Color, onFill: Color, modifier: Modifier = Modifier, size: TextUnit = 13.sp, height: Dp = 30.dp, side: Dp = 16.dp,
                     radius: Dp = height / 2, weight: FontWeight = FontWeight.Normal, enabled: Boolean = true, chosen: Boolean? = null, idle: Color = Color.Transparent, click: () -> Unit) {
    val touch = remember { MutableInteractionSource() }
    val pressed by touch.collectIsPressedAsState()
    Box(modifier.alpha(if (!enabled) 0.45f else if (pressed) 0.7f else 1f).heightIn(min = height).clip(RoundedCornerShape(radius)).background(if (filled) fill else idle)
        .clickable(touch, null, enabled, role = if (chosen == null) Role.Button else Role.Tab, onClick = click).semantics { if (chosen != null) selected = chosen }.padding(horizontal = side), Alignment.Center) {
        Words(text, size, weight = weight, color = if (filled) onFill else LocalInk.current, align = TextAlign.Center, lines = 1)
    }
}

fun Modifier.spoken(text: String) = semantics { contentDescription = text }

/** "1 h 24 min", "3 min", "40 s" */
fun spell(seconds: Double): String {
    val s = Math.round(seconds).toInt()
    return when {
        s < 60 -> "$s s"
        s < 3600 -> "${s / 60} min"
        s % 3600 < 60 -> "${s / 3600} h"
        else -> "${s / 3600} h ${s % 3600 / 60} min"
    }
}

/** "one, two and three" */
fun listed(items: List<String>) = if (items.size < 2) items.joinToString() else items.dropLast(1).joinToString() + " and " + items.last()

@Composable fun Switch(on: Boolean, label: String, track: Color, change: (Boolean) -> Unit) {
    val place by animateDpAsState(if (on) 21.dp else 3.dp, if (LocalStill.current) snap() else spring(stiffness = 700f))
    Box(Modifier.size(44.dp, 26.dp).clip(CircleShape).background(if (on) track else LocalInk.current.copy(alpha = 0.28f))
        .toggleable(on, role = Role.Switch, onValueChange = change).spoken(label)) {
        Box(Modifier.offset(place, 3.dp).size(20.dp).clip(CircleShape).background(Color.White))
    }
}
