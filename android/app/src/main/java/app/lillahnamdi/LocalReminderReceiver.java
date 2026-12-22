package app.lillahnamdi;

import android.Manifest;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.net.Uri;
import android.os.Build;
import android.util.Log;

import androidx.core.app.NotificationCompat;
import androidx.core.app.NotificationManagerCompat;
import androidx.core.content.ContextCompat;

public class LocalReminderReceiver extends BroadcastReceiver {
    public static final String ACTION = "app.lillahnamdi.LOCAL_REMINDER";
    public static final String EXTRA_TAG = "tag";
    public static final String EXTRA_TITLE = "title";
    public static final String EXTRA_BODY = "body";
    public static final String EXTRA_URL = "url";
    public static final String EXTRA_DATE = "date";
    public static final String EXTRA_TRIGGER_AT = "triggerAt";
    private static final String TAG = "LillahLocal";

    @Override
    public void onReceive(final Context context, Intent intent) {
        final Context ctx = context.getApplicationContext();
        final PendingResult pending = goAsync();
        try {
            if (intent != null) {
                String tag = intent.getStringExtra(EXTRA_TAG);
                long triggerAt = intent.getLongExtra(EXTRA_TRIGGER_AT, 0L);
                long now = System.currentTimeMillis();
                boolean stale = triggerAt > 0L && now > triggerAt + LocalReminderScheduler.STALE_WINDOW_MS;
                boolean allowed = Build.VERSION.SDK_INT < 33
                        || ContextCompat.checkSelfPermission(ctx, Manifest.permission.POST_NOTIFICATIONS) == PackageManager.PERMISSION_GRANTED;
                if (tag != null && !tag.isEmpty() && !stale && allowed
                        && !LocalReminderScheduler.wasShownRecently(ctx, tag, LocalReminderScheduler.SHOWN_DEDUPE_MS)) {
                    showNotification(ctx, intent, tag);
                    LocalReminderScheduler.markShown(ctx, tag);
                }
            }
        } catch (Exception error) {
            Log.w(TAG, "local notification failed", error);
        } finally {
            Thread thread = new Thread(new Runnable() {
                @Override
                public void run() {
                    try {
                        LocalReminderScheduler.reschedule(ctx);
                    } finally {
                        pending.finish();
                    }
                }
            });
            thread.setDaemon(true);
            thread.start();
        }
    }

    private void showNotification(Context ctx, Intent source, String tag) {
        String title = source.getStringExtra(EXTRA_TITLE);
        String body = source.getStringExtra(EXTRA_BODY);
        String url = source.getStringExtra(EXTRA_URL);
        if (title == null || title.isEmpty()) title = "لِله نمضي";
        if (body == null) body = "";
        LillahMessagingService.ensureChannel(ctx);

        Intent launch = new Intent(ctx, MainActivity.class);
        launch.setFlags(Intent.FLAG_ACTIVITY_SINGLE_TOP | Intent.FLAG_ACTIVITY_CLEAR_TOP);
        if (url != null && !url.isEmpty()) launch.putExtra("route", url);
        int flags = PendingIntent.FLAG_UPDATE_CURRENT;
        if (Build.VERSION.SDK_INT >= 23) flags |= PendingIntent.FLAG_IMMUTABLE;
        PendingIntent contentIntent = PendingIntent.getActivity(ctx, tag.hashCode(), launch, flags);

        NotificationCompat.Builder builder = new NotificationCompat.Builder(ctx, LillahMessagingService.CHANNEL_ID)
                .setSmallIcon(R.drawable.ic_stat_lillah)
                .setColor(0xFF0F4A37)
                .setContentTitle(title)
                .setContentText(body)
                .setStyle(new NotificationCompat.BigTextStyle().bigText(body))
                .setPriority(NotificationCompat.PRIORITY_HIGH)
                .setDefaults(NotificationCompat.DEFAULT_SOUND | NotificationCompat.DEFAULT_VIBRATE)
                .setVibrate(new long[]{0L, 300L, 200L, 300L})
                .setLights(0xFF0F4A37, 1000, 1000)
                .setAutoCancel(true)
                .setContentIntent(contentIntent);
        Uri sound = LillahMessagingService.defaultSoundUri();
        if (sound != null) builder.setSound(sound);

        NotificationManagerCompat.from(ctx).notify(tag.hashCode(), builder.build());
    }
}
