package app.lillahnamdi;

import android.app.job.JobParameters;
import android.app.job.JobService;

public class ReminderJobService extends JobService {
    @Override
    public boolean onStartJob(final JobParameters params) {
        Thread thread = new Thread(new Runnable() {
            @Override
            public void run() {
                try {
                    LocalReminderScheduler.deliverMissed(ReminderJobService.this);
                    LocalReminderScheduler.reschedule(ReminderJobService.this);
                    LocalReminderScheduler.ensurePeriodicJob(ReminderJobService.this);
                } finally {
                    jobFinished(params, false);
                }
            }
        });
        thread.setDaemon(true);
        thread.start();
        return true;
    }

    @Override
    public boolean onStopJob(JobParameters params) {
        return true;
    }
}
