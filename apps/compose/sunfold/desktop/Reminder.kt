package sunfold

import core.AppInfo
import core.Art
import core.Store
import core.folder
import core.windows
import java.awt.SystemTray
import java.awt.Toolkit
import java.awt.TrayIcon
import java.io.File
import java.time.LocalDate
import java.time.LocalTime
import java.util.concurrent.TimeUnit
import kotlin.concurrent.thread

private const val PROGRAM = "reminder-program"
private const val TASK = "Sunfold reminder"      // the uninstaller removes it by this name

/** Windows starts the app with --remind once a day, which shows one notice and leaves. Other systems have no reminder here. */
fun reminders(): Reminders? = if (windows) WindowsReminders else if (System.getenv("DATA_FOLDER") != null) object : Reminders { override fun set(minutes: Int?, name: String, done: (Boolean) -> Unit) = done(true) } else null

private object WindowsReminders : Reminders {
    override fun set(minutes: Int?, name: String, done: (Boolean) -> Unit) {
        thread(isDaemon = true) {
            val ok = runCatching { if (minutes == null) { run("/Delete", "/F", "/TN", TASK); true } else create(minutes) }.getOrDefault(false)
            java.awt.EventQueue.invokeLater { done(ok) }
        }
    }

    private fun run(vararg args: String): Boolean {
        val process = ProcessBuilder(listOf("schtasks.exe") + args).redirectErrorStream(true).redirectOutput(ProcessBuilder.Redirect.DISCARD).start()
        return process.waitFor(15, TimeUnit.SECONDS) && process.exitValue() == 0
    }

    private fun create(minutes: Int): Boolean {
        val program = ProcessHandle.current().info().command().orElse(null)?.takeIf { it.endsWith("${AppInfo.sunfold}.exe", true) } ?: return false
        val file = File(folder("sunfold"), "reminder.xml")
        // A file instead of options: only this way does it also run on battery, and after the computer was asleep at that time.
        file.writeBytes(byteArrayOf(-1, -2) + taskFile(program, minutes, "${System.getenv("USERDOMAIN")}\\${System.getenv("USERNAME")}").toByteArray(Charsets.UTF_16LE))
        return try { run("/Create", "/F", "/TN", TASK, "/XML", file.path).also { if (it) Store("sunfold").text(PROGRAM, program) } } finally { file.delete() }
    }
}

private fun plain(text: String) = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
fun taskFile(program: String, minutes: Int, user: String) = """<?xml version="1.0" encoding="UTF-16"?>
<Task version="1.2" xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">
  <Triggers><CalendarTrigger><StartBoundary>${LocalDate.now()}T${LocalTime.of(minutes / 60, minutes % 60)}:00</StartBoundary><Enabled>true</Enabled><ScheduleByDay><DaysInterval>1</DaysInterval></ScheduleByDay></CalendarTrigger></Triggers>
  <Principals><Principal id="Author"><UserId>${plain(user)}</UserId><LogonType>InteractiveToken</LogonType><RunLevel>LeastPrivilege</RunLevel></Principal></Principals>
  <Settings><MultipleInstancesPolicy>IgnoreNew</MultipleInstancesPolicy><DisallowStartIfOnBatteries>false</DisallowStartIfOnBatteries><StopIfGoingOnBatteries>false</StopIfGoingOnBatteries><StartWhenAvailable>true</StartWhenAvailable><ExecutionTimeLimit>PT5M</ExecutionTimeLimit></Settings>
  <Actions Context="Author"><Exec><Command>${plain(program)}</Command><Arguments>--remind</Arguments></Exec></Actions>
</Task>
"""

/** An update can move or rename the program that the daily reminder starts, so it is set again when that has happened. */
fun keepReminder(model: Model) {
    val program = ProcessHandle.current().info().command().orElse(null)
    val profile = model.profile ?: return
    if (windows && profile.reminder != null && Store("sunfold").text(PROGRAM) != program) model.remind(profile.reminder, profile.name) {}
}

/** What Windows starts once a day: a notice by the clock that opens the app when pressed. */
fun showReminder() {
    val profile = Profile.read(Store("sunfold").text("profile"))
    if (profile?.reminder == null || !SystemTray.isSupported()) return
    val icon = TrayIcon(Toolkit.getDefaultToolkit().createImage(Art.read("icon.png")!!), AppInfo.sunfold).apply { isImageAutoSize = true }
    icon.addActionListener { ProcessHandle.current().info().command().ifPresent { ProcessBuilder(it).start() }; SystemTray.getSystemTray().remove(icon) }
    SystemTray.getSystemTray().add(icon)
    icon.displayMessage(reminderTitle(profile.name), REMINDER_TEXT, TrayIcon.MessageType.NONE)
    Thread.sleep(30_000)
    SystemTray.getSystemTray().remove(icon)
}
