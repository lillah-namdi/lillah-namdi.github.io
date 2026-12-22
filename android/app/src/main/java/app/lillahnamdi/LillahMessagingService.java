package app.lillahnamdi;

import android.Manifest;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.content.Context;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.media.AudioAttributes;
import android.media.RingtoneManager;
import android.net.Uri;
import android.os.Build;

import androidx.core.app.NotificationCompat;
import androidx.core.app.NotificationManagerCompat;
import androidx.core.content.ContextCompat;

import com.google.firebase.messaging.FirebaseMessagingService;
import com.google.firebase.messaging.RemoteMessage;

import java.util.Map;

public class LillahMessagingService extends FirebaseMessagingService {
    static final String CHANNEL_ID = "lillah_default";
    private static final long[] VIBRATION_PATTERN = new long[]{0, 300, 200, 300};

    static Uri defaultSoundUri() {
        return RingtoneManager.getDefaultUri(RingtoneManager.TYPE_NOTIFICATION);
    }

    static void ensureChannel(Context context) {
        if (Build.VERSION.SDK_INT >= 26) {
            NotificationManager manager = context.getSystemService(NotificationManager.class);
            if (manager == null) return;
            NotificationChannel existing = manager.getNotificationChannel(CHANNEL_ID);
            if (existing != null) {
                boolean soundOk = existing.getSound() != null;
                boolean importanceOk = existing.getImportance() >= NotificationManager.IMPORTANCE_HIGH;
                if (soundOk && importanceOk) return;
                manager.deleteNotificationChannel(CHANNEL_ID);
            }
            Uri soundUri = defaultSoundUri();
            NotificationChannel channel = new NotificationChannel(CHANNEL_ID, "تنبيهات لِله نمضي", NotificationManager.IMPORTANCE_HIGH);
            channel.setDescription("أذكار ومواقيت وتذكيرات");
            if (soundUri != null) {
                AudioAttributes audioAttributes = new AudioAttributes.Builder()
                        .setUsage(AudioAttributes.USAGE_NOTIFICATION)
                        .setContentType(AudioAttributes.CONTENT_TYPE_SONIFICATION)
                        .build();
                channel.setSound(soundUri, audioAttributes);
            }
            channel.enableLights(true);
            channel.setLightColor(0xFF0F4A37);
            channel.enableVibration(true);
            channel.setVibrationPattern(VIBRATION_PATTERN);
            channel.setLockscreenVisibility(NotificationCompat.VISIBILITY_PUBLIC);
            manager.createNotificationChannel(channel);
        }
    }

    @Override
    public void onNewToken(String token) {
        super.onNewToken(token);
        if (token != null && !token.isEmpty()) {
            final String value = token;
            Thread t = new Thread(() -> FcmTokenStore.save(value));
            t.start();
        }
    }

    @Override
    public void onMessageReceived(RemoteMessage message) {
        Map<String, String> data = message.getData();
        String title = data.get("title");
        String body = data.get("body");
        if ((title == null || title.isEmpty()) && message.getNotification() != null) {
            title = message.getNotification().getTitle();
            body = message.getNotification().getBody();
        }
        if (title == null || title.isEmpty()) title = "لِله نمضي";
        if (body == null) body = "";
        if (body.isEmpty() && data.get("url") == null && message.getNotification() == null) return;

        ensureChannel(this);

        if (Build.VERSION.SDK_INT >= 33
                && ContextCompat.checkSelfPermission(this, Manifest.permission.POST_NOTIFICATIONS)
                != PackageManager.PERMISSION_GRANTED) {
            return;
        }

        String tag = data.get("tag");
        if (tag != null && !tag.isEmpty()
                && LocalReminderScheduler.wasShownRecently(this, tag, LocalReminderScheduler.SHOWN_DEDUPE_MS)) {
            return;
        }

        Intent intent = new Intent(this, MainActivity.class);
        intent.setFlags(Intent.FLAG_ACTIVITY_SINGLE_TOP | Intent.FLAG_ACTIVITY_CLEAR_TOP);
        String url = data.get("url");
        if (url != null && !url.isEmpty()) intent.putExtra("route", url);

        int flags = PendingIntent.FLAG_UPDATE_CURRENT;
        if (Build.VERSION.SDK_INT >= 23) flags |= PendingIntent.FLAG_IMMUTABLE;
        PendingIntent pendingIntent = PendingIntent.getActivity(this, (int) (System.currentTimeMillis() % 100000), intent, flags);

        Uri soundUri = defaultSoundUri();
        NotificationCompat.Builder builder = new NotificationCompat.Builder(this, CHANNEL_ID)
                .setSmallIcon(R.drawable.ic_stat_lillah)
                .setColor(0xFF0F4A37)
                .setContentTitle(title)
                .setContentText(body)
                .setStyle(new NotificationCompat.BigTextStyle().bigText(body))
                .setPriority(NotificationCompat.PRIORITY_HIGH)
                .setDefaults(NotificationCompat.DEFAULT_SOUND | NotificationCompat.DEFAULT_VIBRATE)
                .setVibrate(VIBRATION_PATTERN)
                .setLights(0xFF0F4A37, 1000, 1000)
                .setAutoCancel(true)
                .setContentIntent(pendingIntent);
        if (soundUri != null) builder.setSound(soundUri);

        int notificationId = (tag != null && !tag.isEmpty()) ? tag.hashCode() : 1001;
        NotificationManagerCompat.from(this).notify(notificationId, builder.build());
        if (tag != null && !tag.isEmpty()) LocalReminderScheduler.markShown(this, tag);
    }
}
