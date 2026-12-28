package core

import androidx.compose.foundation.*
import androidx.compose.foundation.gestures.detectTapGestures
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.BasicTextField
import androidx.compose.foundation.text.input.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.focus.FocusRequester
import androidx.compose.ui.focus.focusProperties
import androidx.compose.ui.focus.focusRequester
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.SolidColor
import androidx.compose.ui.input.key.*
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.semantics.*
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlinx.coroutines.delay

/** Each app's own colours and title face. */
class ActivationLook(val card: Color, val ink: Color, val ink2: Color, val fill: Color, val onFill: Color, val field: Color, val error: Color, val title: FontFamily)

/** Shows [content], and the activation dialog over it when asked for. */
@Composable fun Activation(license: License, look: ActivationLook, content: @Composable () -> Unit) {
    LaunchedEffect(license) { while (true) { license.refresh(); delay(60_000) } }
    Box(Modifier.fillMaxSize()) {
        // Screen readers must not wander behind the dialog.
        Box(Modifier.fillMaxSize().then(if (license.asking) Modifier.clearAndSetSemantics {} else Modifier)) { content() }
        if (license.asking) Dialog(license, look)
    }
}

/** Keeps only key characters. One change per character, so the cursor stays where it was. */
private val keyOnly = InputTransformation {
    for (i in length - 1 downTo 0) {
        val typed = charAt(i).toString()
        val clean = cleanKey(typed)
        if (clean.isEmpty()) delete(i, i + 1) else if (clean != typed) replace(i, i + 1, clean.take(1))
    }
    if (length > KEY_LENGTH) delete(KEY_LENGTH, length)
}

/** Shows five groups of five. The dashes are not part of the text. */
private val groups = OutputTransformation {
    for (i in (length - 1) / 5 * 5 downTo 5 step 5) insert(i, "-")
}

@Composable private fun Dialog(license: License, look: ActivationLook) = CompositionLocalProvider(LocalInk provides look.ink) {
    val field = rememberTextFieldState()
    val typed = field.text.toString()
    var rejected by remember { mutableStateOf<String?>(null) }
    val wrong = rejected == typed
    var thanks by remember { mutableStateOf(false) }
    val focus = remember { FocusRequester() }
    fun close() { license.asking = false }
    fun activate() {
        val key = field.text.toString()
        if (key.length != KEY_LENGTH) return
        if (license.activate(key)) thanks = true else rejected = key
    }
    LaunchedEffect(thanks) { runCatching { focus.requestFocus() } }

    Box(Modifier.fillMaxSize().background(Color.Black.copy(alpha = 0.4f)).pointerInput(Unit) { detectTapGestures { } })
    Column(Modifier.fillMaxSize().windowInsetsPadding(WindowInsets.safeDrawing).verticalScroll(rememberScrollState()).padding(16.dp), Arrangement.Center, Alignment.CenterHorizontally) {
        Column(Modifier.widthIn(max = 440.dp).fillMaxWidth().clip(RoundedCornerShape(24.dp)).background(look.card)
            .focusProperties { onExit = { cancelFocusChange() } }.focusGroup().semantics { paneTitle = "Activation" }.padding(20.dp), Arrangement.spacedBy(14.dp)) {
            if (thanks) {
                Words("${license.name} is activated. Thank you.", 22.sp, Modifier.semantics { heading(); liveRegion = LiveRegionMode.Polite }, look.title, FontWeight.Medium)
                Pill("Done", true, look.fill, look.onFill, Modifier.focusRequester(focus), 15.sp, 44.dp, 22.dp, weight = FontWeight.SemiBold) { close() }
                return@Column
            }
            Words("Activate ${license.name}", 24.sp, Modifier.semantics { heading() }, look.title, FontWeight.Medium)
            Words(if (license.access == Access.Ended) "Your ${AppInfo.trialDays}-day trial has ended. Enter the key you were given to keep using ${license.name}. Your history is still here."
                  else "Enter the key you were given.", 15.sp, color = look.ink2, line = 1.4f)
            BasicTextField(field, Modifier.fillMaxWidth().focusRequester(focus)
                .onPreviewKeyEvent { if (it.type == KeyEventType.KeyDown && (it.key == Key.Enter || it.key == Key.NumPadEnter)) { activate(); true } else false }
                .semantics { contentDescription = "Activation key"; if (wrong) error(UNKNOWN) },
                textStyle = TextStyle(look.ink, 14.sp, fontFamily = FontFamily.Monospace), lineLimits = TextFieldLineLimits.SingleLine, cursorBrush = SolidColor(look.ink),
                inputTransformation = keyOnly, outputTransformation = groups,
                decorator = { inner ->
                    Box(Modifier.heightIn(min = 52.dp).clip(RoundedCornerShape(14.dp)).background(look.field).padding(horizontal = 12.dp), Alignment.CenterStart) {
                        if (typed.isEmpty()) Words("XXXXX-XXXXX-XXXXX-XXXXX-XXXXX", 14.sp, Modifier.clearAndSetSemantics {}, FontFamily.Monospace, color = look.ink2, lines = 1)
                        inner()
                    }
                })
            if (wrong) Words(UNKNOWN, 14.sp, Modifier.semantics { liveRegion = LiveRegionMode.Polite }, color = look.error)
            Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                Pill("Activate", true, look.fill, look.onFill, size = 15.sp, height = 44.dp, side = 22.dp, weight = FontWeight.SemiBold, enabled = typed.length == KEY_LENGTH) { activate() }
                Pill("Not now", false, look.fill, look.onFill, size = 15.sp, height = 44.dp, side = 22.dp, idle = look.field) { close() }
            }
        }
    }
}

private const val UNKNOWN = "That key was not recognised. Check it against the one you were given."
