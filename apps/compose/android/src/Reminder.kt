package local.sunfold.phone

import android.Manifest
import android.app.AlarmManager
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.app.Notification
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.os.Build
import sunfold.Profile
import sunfold.REMINDER_TEXT
import sunfold.Reminders
import sunfold.reminderTitle
import java.time.LocalDate
import java.time.LocalTime
import java.time.ZoneId
import java.time.ZonedDateTime

/** One notice a day. [ask] shows the system's question and reports the answer. */
class PhoneReminders(private val context: Context) : Reminders {
    var ask: ((done: (Boolean) -> Unit) -> Unit)? = null
    override fun set(minutes: Int?, name: String, done: (Boolean) -> Unit) {
        if (minutes == null) { context.getSystemService(AlarmManager::class.java).run { cancel(ring(context, 1)); cancel(ring(context, 2)) }; done(true); return }
        val go = { schedule(context, minutes); done(true) }
        if (allowed(context)) go()
        else if (Build.VERSION.SDK_INT >= 33 && ask != null) ask!! { yes -> if (yes && allowed(context)) go() else done(false) }
        else done(false)
    }
}

private fun allowed(context: Context) = context.getSystemService(NotificationManager::class.java).areNotificationsEnabled() &&
    (Build.VERSION.SDK_INT < 33 || context.checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) == PackageManager.PERMISSION_GRANTED)

private fun ring(context: Context, number: Int) = PendingIntent.getBroadcast(context, number, Intent(context, Ring::class.java), PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE)

private fun schedule(context: Context, minutes: Int) {
    val zone = ZoneId.systemDefault(); val at = LocalTime.of(minutes / 60, minutes % 60)
    var next = LocalDate.now().atTime(at).atZone(zone)
    if (!next.isAfter(ZonedDateTime.now())) next = LocalDate.now().plusDays(1).atTime(at).atZone(zone)
    // Exact alarms need a permission this does not justify. The first comes within ten minutes but not while the phone sleeps deeply, the second does but up to an hour late.
    // Whichever rings first moves both to the next day.
    val alarms = context.getSystemService(AlarmManager::class.java); val start = next.toInstant().toEpochMilli()
    alarms.setWindow(AlarmManager.RTC_WAKEUP, start, 600_000, ring(context, 1))
    alarms.setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, start, ring(context, 2))
}

/** Rings once a day, and sets the next alarm. Also runs after a restart, an update or a changed clock, which clear or shift alarms. */
class Ring : BroadcastReceiver() {
    override fun onReceive(context: Context, intent: Intent) {
        val profile = Profile.read(Store(context).text("profile")); val minutes = profile?.reminder ?: return
        schedule(context, minutes)
        if (intent.action != null || !allowed(context)) return
        val notices = context.getSystemService(NotificationManager::class.java)
        notices.createNotificationChannel(NotificationChannel("daily", "Daily reminder", NotificationManager.IMPORTANCE_DEFAULT))
        val open = PendingIntent.getActivity(context, 2, Intent(context, MainActivity::class.java), PendingIntent.FLAG_IMMUTABLE)
        notices.notify(1, Notification.Builder(context, "daily").setSmallIcon(R.drawable.notice).setContentTitle(reminderTitle(profile.name)).setContentText(REMINDER_TEXT).setContentIntent(open).setAutoCancel(true).build())
    }
}
