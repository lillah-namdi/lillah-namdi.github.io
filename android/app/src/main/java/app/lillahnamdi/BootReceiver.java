package app.lillahnamdi;

import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;

public class BootReceiver extends BroadcastReceiver {
    @Override
    public void onReceive(final Context context, Intent intent) {
        final Context ctx = context.getApplicationContext();
        final PendingResult pending = goAsync();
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
