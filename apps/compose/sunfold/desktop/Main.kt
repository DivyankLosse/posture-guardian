package sunfold

import androidx.compose.ui.Alignment
import androidx.compose.ui.graphics.painter.BitmapPainter
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontStyle
import androidx.compose.ui.text.platform.Font
import androidx.compose.ui.unit.*
import androidx.compose.ui.window.*
import androidx.compose.runtime.*
import core.*
import java.awt.Dimension

fun desktopModel() = Model(true, Store("sunfold"), Speaker(), reminders(), ::keepAwake, desktopLicense("sunfold")) { receive, gone -> Engine("sunfold", receive, gone) }
fun setUpSunfold() { setUpArt(); Type.title = FontFamily(Font("sunfold-title.ttf"), Font("sunfold-title-italic.ttf", style = FontStyle.Italic)) }

fun main(args: Array<String>) {
    setUpSunfold()
    if ("--remind" in args) { showReminder(); kotlin.system.exitProcess(0) }
    var forward by mutableStateOf(0)
    if (!Single("Sunfold") { forward++ }.first) return
    application(exitProcessOnExit = true) {
        val model = remember { desktopModel().also(::keepReminder) }
        val icon = remember { BitmapPainter(Art.picture("icon.png")!!) }
        val place = rememberWindowState(size = DpSize(1240.dp, 820.dp), position = WindowPosition(Alignment.Center))
        Window({ model.quit(); exitApplication() }, place, title = AppInfo.sunfold, icon = icon, onPreviewKeyEvent = { keys(it, model) }) {
            LaunchedEffect(Unit) { window.minimumSize = Dimension(1020, 710) }
            LaunchedEffect(forward) { if (forward > 0) { place.isMinimized = false; window.toFront() } }
            Look {
                val dark = LocalDark.current; val top = barColour(model)
                LaunchedEffect(top, dark) { paintTitleBar(window, top, dark) }
                Activation(model.license!!, activationLook()) { Root(model) }
            }
        }
    }
}
