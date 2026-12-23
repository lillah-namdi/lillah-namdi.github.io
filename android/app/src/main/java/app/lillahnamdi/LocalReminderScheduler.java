package app.lillahnamdi;

import android.app.AlarmManager;
import android.app.PendingIntent;
import android.app.job.JobInfo;
import android.app.job.JobScheduler;
import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.net.Uri;
import android.os.Build;
import android.os.PowerManager;
import android.util.Log;

import static android.content.Context.MODE_PRIVATE;

import org.json.JSONArray;
import org.json.JSONObject;

import java.time.Instant;
import java.time.LocalDate;
import java.time.LocalTime;
import java.time.ZoneId;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/* جدولة الإشعارات محليًا داخل التطبيق (AlarmManager) حسب المدينة والإعدادات المحفوظة، بلا إنترنت. */
public final class LocalReminderScheduler {
    private static final String TAG = "LillahLocal";
    public static final String REMINDER_PREFS = "lillah_reminders";
    private static final String CACHE_PREFS = "lillah_prayer_cache";
    private static final String SCHED_PREFS = "lillah_local_sched";
    private static final String SHOWN_PREFS = "lillah_local_shown";
    private static final String KEY_PENDING = "pending";
    private static final int HORIZON_DAYS = 7;
    public static final long SHOWN_DEDUPE_MS = 90L * 60L * 1000L;
    public static final long STALE_WINDOW_MS = 60L * 60L * 1000L;
    public static final String ACTION_MAINTENANCE = "app.lillahnamdi.MAINTENANCE";
    public static final int PERIODIC_JOB_ID = 4201;
    private static final long PERIODIC_INTERVAL_MS = 15L * 60L * 1000L;
    private static final long RESCHEDULE_STALE_MS = 6L * 60L * 60L * 1000L;
    private static final int MAINTENANCE_REQUEST_CODE = 771002;
    private static final String KEY_NEXT_MAINTENANCE = "nextMaintenance";
    private static final Pattern TIME_PATTERN = Pattern.compile("^(\\d{1,2}):(\\d{2})$");
    private static final Object LOCK = new Object();
    private static final Object ASYNC_LOCK = new Object();
    private static boolean workerRunning = false;
    private static boolean workerDirty = false;

    private LocalReminderScheduler() {
    }

    private static final class ReminderDef {
        final String key;
        final String setting;
        final String type; // fixed | prayer | lastThird
        final String prayer;
        final String defaultTime;
        final String title;
        final String body;
        final String url;

        ReminderDef(String key, String setting, String type, String prayer, String defaultTime, String title, String body, String url) {
            this.key = key;
            this.setting = setting;
            this.type = type;
            this.prayer = prayer;
            this.defaultTime = defaultTime;
            this.title = title;
            this.body = body;
            this.url = url;
        }
    }

    private static final class Setting {
        boolean enabled = true;
        String mode = "fixed";
        String prayer = "";
        int offset = 0;
        String time = "";

        Setting() {
        }

        Setting(boolean enabled, String mode, String prayer, int offset, String time) {
            this.enabled = enabled;
            this.mode = mode;
            this.prayer = prayer;
            this.offset = offset;
            this.time = time;
        }

        Setting copy() {
            return new Setting(enabled, mode, prayer, offset, time);
        }
    }

    private static void putDefault(Map<String, Setting> map, String id, boolean enabled, String mode, String prayer, int offset, String time) {
        map.put(id, new Setting(enabled, mode, prayer, offset, time));
    }

    private static Map<String, Setting> buildDefaults() {
        Map<String, Setting> d = new HashMap<>();
        putDefault(d, "prayer", true, "prayer", "all", 0, "");
        putDefault(d, "salahAdhkar", true, "prayer", "all", 20, "");
        putDefault(d, "wake", true, "prayer", "Fajr", -15, "");
        putDefault(d, "morning", true, "fixed", null, 0, "06:00");
        putDefault(d, "wirdMorning", true, "fixed", null, 0, "05:30");
        putDefault(d, "evening", true, "fixed", null, 0, "16:00");
        putDefault(d, "wirdEvening", true, "fixed", null, 0, "17:30");
        putDefault(d, "sleep", true, "fixed", null, 0, "23:00");
        putDefault(d, "schedule", true, "fixed", null, 0, "22:00");
        putDefault(d, "qiyam", true, "lastThird", null, 0, "");
        putDefault(d, "duha", true, "prayer", "Sunrise", 15, "");
        putDefault(d, "ayah", true, "fixed", null, 0, "07:00");
        putDefault(d, "hadith", true, "fixed", null, 0, "12:30");
        putDefault(d, "dhikr", true, "fixed", null, 0, "16:30");
        return d;
    }

    private static final Map<String, Setting> DEFAULTS = buildDefaults();

    private static String cleanTime(String value) {
        if (value == null) return "";
        Matcher m = TIME_PATTERN.matcher(value.trim());
        if (!m.matches()) return "";
        int h = Integer.parseInt(m.group(1));
        int min = Integer.parseInt(m.group(2));
        if (h < 0 || h > 23 || min < 0 || min > 59) return "";
        return String.format(Locale.US, "%02d:%02d", h, min);
    }

    private static Map<String, Setting> loadSettings(Context ctx) {
        Map<String, Setting> out = new HashMap<>();
        JSONObject source = null;
        try {
            SharedPreferences prefs = ctx.getSharedPreferences(REMINDER_PREFS, MODE_PRIVATE);
            String raw = prefs.getString("reminders", "");
            if (raw != null && !raw.trim().isEmpty()) {
                source = new JSONObject(raw);
            }
        } catch (Exception ignored) {
            source = null;
        }
        for (Map.Entry<String, Setting> entry : DEFAULTS.entrySet()) {
            String id = entry.getKey();
            Setting def = entry.getValue();
            Setting s = def.copy();
            boolean hasMode = false;
            String givenMode = "";
            String givenTime = "";
            boolean hasOffset = false;
            int givenOffset = 0;
            String givenPrayer = "";
            try {
                if (source != null && source.has(id)) {
                    Object rawValue = source.opt(id);
                    if (rawValue instanceof Boolean) {
                        s.enabled = (Boolean) rawValue;
                    } else if (rawValue instanceof JSONObject) {
                        JSONObject r = (JSONObject) rawValue;
                        if (r.has("enabled") && r.opt("enabled") instanceof Boolean) s.enabled = r.optBoolean("enabled", s.enabled);
                        if (r.has("offset")) {
                            double v = r.optDouble("offset", Double.NaN);
                            if (!Double.isNaN(v)) {
                                givenOffset = (int) Math.round(v);
                                hasOffset = true;
                            }
                        }
                        if (r.has("mode")) {
                            givenMode = r.optString("mode", "");
                            hasMode = !givenMode.isEmpty();
                        }
                        if (r.has("prayer")) givenPrayer = r.optString("prayer", "");
                        if (r.has("time")) givenTime = cleanTime(r.optString("time", ""));
                    }
                }
            } catch (Exception ignored) {
            }
            if (id.equals("prayer") || id.equals("salahAdhkar")) {
                s.mode = "prayer";
                s.prayer = "all";
                s.time = "";
                if (hasOffset) s.offset = givenOffset;
            } else if (id.equals("wake") || id.equals("morning") || id.equals("evening") || id.equals("sleep")) {
                s.mode = def.mode;
                s.prayer = def.prayer;
                s.offset = def.offset;
                s.time = def.time == null ? "" : def.time;
            } else if ("fixed".equals(def.mode)) {
                s.mode = "fixed";
                s.time = !givenTime.isEmpty() ? givenTime : def.time;
            } else if ("prayer".equals(def.mode)) {
                s.prayer = def.prayer;
                if (hasOffset) s.offset = givenOffset;
                if (hasMode && "fixed".equals(givenMode) && !givenTime.isEmpty()) {
                    s.mode = "fixed";
                    s.time = givenTime;
                } else {
                    s.mode = "prayer";
                    s.time = "";
                }
                if (!givenPrayer.isEmpty() && !"all".equals(givenPrayer)) s.prayer = givenPrayer;
            } else if ("lastThird".equals(def.mode)) {
                if (hasMode && "fixed".equals(givenMode) && !givenTime.isEmpty()) {
                    s.mode = "fixed";
                    s.time = givenTime;
                } else {
                    s.mode = "lastThird";
                    s.time = "";
                }
            }
            out.put(id, s);
        }
        return out;
    }

    public static String currentCityId(Context ctx) {
        try {
            SharedPreferences prefs = ctx.getSharedPreferences(REMINDER_PREFS, MODE_PRIVATE);
            String city = prefs.getString("city", "");
            city = city == null ? "" : city.trim().toLowerCase(Locale.US);
            if (city.matches("[a-z0-9_-]{1,40}")) return city;
        } catch (Exception ignored) {
        }
        return "makkah";
    }

    private static String contentBody(String key) {
        if ("wake".equals(key)) {
            return "«الْحَمْدُ لِلَّهِ الَّذِي أَحْيَانَا بَعْدَ مَا أَمَاتَنَا وَإِلَيْهِ النُّشُورُ»\nأي: الحمد لله الذي ردّ إلينا الحياة بعد النوم، وإليه البعث.";
        }
        if ("morning".equals(key)) {
            return "«اللَّهُمَّ بِكَ أَصْبَحْنَا، وَبِكَ أَمْسَيْنَا، وَبِكَ نَحْيَا، وَبِكَ نَمُوتُ، وَإِلَيْكَ النُّشُورُ»\nأي: باسمك نُصبح ونُمسي ونحيا ونموت، وإليك البعث.";
        }
        if ("evening".equals(key)) {
            return "«اللَّهُمَّ بِكَ أَمْسَيْنَا، وَبِكَ أَصْبَحْنَا، وَبِكَ نَحْيَا، وَبِكَ نَمُوتُ، وَإِلَيْكَ الْمَصِيرُ»\nأي: باسمك نُمسي ونُصبح ونحيا ونموت، وإليك المصير.";
        }
        if ("sleep".equals(key)) {
            return "«بِاسْمِكَ اللَّهُمَّ أَمُوتُ وَأَحْيَا»\nأي: باسمك أنام وأستيقظ؛ فأنت المحيي والمميت.";
        }
        if ("ayah".equals(key)) {
            return "﴿وَاصْبِرْ فَإِنَّ اللَّهَ لَا يُضِيعُ أَجْرَ الْمُحْسِنِينَ﴾ (هود ١١٥)\nأي: اصبر على الطاعة والمصائب، فإن الله لا يُضيع ثواب المحسنين.";
        }
        if ("hadith".equals(key)) {
            return "«إِنَّمَا الأَعْمَالُ بِالنِّيَّاتِ، وَإِنَّمَا لِكُلِّ امْرِئٍ مَا نَوَى» (متفق عليه)\nأي: قبول العمل وثوابه بحسب النية، ولكل امرئ ما قصده بعمله.";
        }
        if ("dhikr".equals(key)) {
            return "«أَسْتَغْفِرُ اللَّهَ وَأَتُوبُ إِلَيْهِ» (متفق عليه)\nأي: أطلب المغفرة من الله وأرجع إليه تاركًا الذنب.";
        }
        return "";
    }

    private static List<ReminderDef> buildDefs() {
        List<ReminderDef> list = new ArrayList<>();
        list.add(new ReminderDef("fajr", "prayer", "prayer", "Fajr", "", "صلاة الفجر", "حان الآن وقت صلاة الفجر 🌅", "/prayer"));
        list.add(new ReminderDef("dhuhr", "prayer", "prayer", "Dhuhr", "", "صلاة الظهر", "حان الآن وقت صلاة الظهر", "/prayer"));
        list.add(new ReminderDef("asr", "prayer", "prayer", "Asr", "", "صلاة العصر", "حان الآن وقت صلاة العصر", "/prayer"));
        list.add(new ReminderDef("maghrib", "prayer", "prayer", "Maghrib", "", "صلاة المغرب", "حان الآن وقت صلاة المغرب 🌇", "/prayer"));
        list.add(new ReminderDef("isha", "prayer", "prayer", "Isha", "", "صلاة العشاء", "حان الآن وقت صلاة العشاء", "/prayer"));
        list.add(new ReminderDef("salahAdhkarFajr", "salahAdhkar", "prayer", "Fajr", "", "أذكار الصلاة", "حان وقت أذكار الصلاة بعد صلاة الفجر", "/salah-adhkar"));
        list.add(new ReminderDef("salahAdhkarDhuhr", "salahAdhkar", "prayer", "Dhuhr", "", "أذكار الصلاة", "حان وقت أذكار الصلاة بعد صلاة الظهر", "/salah-adhkar"));
        list.add(new ReminderDef("salahAdhkarAsr", "salahAdhkar", "prayer", "Asr", "", "أذكار الصلاة", "حان وقت أذكار الصلاة بعد صلاة العصر", "/salah-adhkar"));
        list.add(new ReminderDef("salahAdhkarMaghrib", "salahAdhkar", "prayer", "Maghrib", "", "أذكار الصلاة", "حان وقت أذكار الصلاة بعد صلاة المغرب", "/salah-adhkar"));
        list.add(new ReminderDef("salahAdhkarIsha", "salahAdhkar", "prayer", "Isha", "", "أذكار الصلاة", "حان وقت أذكار الصلاة بعد صلاة العشاء", "/salah-adhkar"));
        list.add(new ReminderDef("wake", "wake", "prayer", "Fajr", "", "أذكار الاستيقاظ", contentBody("wake"), "/adhkar?cat=wake"));
        list.add(new ReminderDef("morning", "morning", "fixed", null, "06:00", "أذكار الصباح", contentBody("morning"), "/adhkar?cat=morning"));
        list.add(new ReminderDef("wirdMorning", "wirdMorning", "fixed", null, "05:30", "ورد الصباح", "حان وقت ورد الصباح — قُم معي لله نمضي", "/mushaf?resume=1"));
        list.add(new ReminderDef("duha", "duha", "prayer", "Sunrise", "", "صلاة الضحى", "حان وقت صلاة الضحى ☀️", "/prayer"));
        list.add(new ReminderDef("evening", "evening", "fixed", null, "16:00", "أذكار المساء", contentBody("evening"), "/adhkar?cat=evening"));
        list.add(new ReminderDef("wirdEvening", "wirdEvening", "fixed", null, "17:30", "ورد اليوم", "حان وقت ورد اليوم", "/mushaf?resume=1"));
        list.add(new ReminderDef("sleep", "sleep", "fixed", null, "23:00", "أذكار النوم", contentBody("sleep"), "/adhkar?cat=sleep"));
        list.add(new ReminderDef("schedule", "schedule", "fixed", null, "22:00", "تذكير الجدول", "تذكير: راجع جدولك واكتب ما تريد إنجازه", "/checkin"));
        list.add(new ReminderDef("qiyam", "qiyam", "lastThird", null, "", "قيام الليل", "حان الثلث الأخير من الليل — قُم لقيام الليل 🌙", "/"));
        list.add(new ReminderDef("ayah", "ayah", "fixed", null, "07:00", "آية اليوم", contentBody("ayah"), "/"));
        list.add(new ReminderDef("hadith", "hadith", "fixed", null, "12:30", "حديث اليوم", contentBody("hadith"), "/"));
        list.add(new ReminderDef("dhikr", "dhikr", "fixed", null, "16:30", "ذكر اليوم", contentBody("dhikr"), "/"));
        return list;
    }

    private static Map<String, Map<String, Long>> loadCachedTimes(Context ctx, String cityId) {
        Map<String, Map<String, Long>> result = new HashMap<>();
        try {
            SharedPreferences prefs = ctx.getSharedPreferences(CACHE_PREFS, MODE_PRIVATE);
            String raw = prefs.getString("cache_" + cityId, "");
            if (raw == null || raw.isEmpty()) return result;
            JSONObject obj = new JSONObject(raw);
            JSONArray entries = obj.optJSONArray("entries");
            if (entries == null) return result;
            for (int i = 0; i < entries.length(); i++) {
                JSONObject e = entries.optJSONObject(i);
                if (e == null) continue;
                String day = e.optString("day", "");
                String key = e.optString("key", "");
                long at = e.optLong("at", 0L);
                if (day.isEmpty() || key.isEmpty() || at <= 0L) continue;
                Map<String, Long> dayMap = result.get(day);
                if (dayMap == null) {
                    dayMap = new HashMap<>();
                    result.put(day, dayMap);
                }
                dayMap.put(key, at);
            }
        } catch (Exception error) {
            Log.w(TAG, "prayer cache parse failed", error);
        }
        return result;
    }

    private static Map<String, Long> dayTimes(CityConfig city, LocalDate date, Map<String, Map<String, Long>> cache, Map<String, Map<String, Long>> memo) {
        String dayKey = date.toString();
        Map<String, Long> existing = memo.get(dayKey);
        if (existing != null) return existing;
        Map<String, Long> cached = cache.get(dayKey);
        Map<String, Long> times;
        if (cached != null && cached.containsKey("Fajr") && cached.containsKey("Dhuhr") && cached.containsKey("Asr") && cached.containsKey("Maghrib") && cached.containsKey("Isha")) {
            times = new HashMap<>(cached);
            if (!times.containsKey("Sunrise")) {
                Map<String, Long> calc = PrayerTimesCalculator.compute(city, date);
                times.put("Sunrise", calc.get("Sunrise"));
            }
        } else {
            times = PrayerTimesCalculator.compute(city, date);
        }
        memo.put(dayKey, times);
        return times;
    }

    private static long fixedTimeEpoch(LocalDate date, ZoneId zone, String hhmm) {
        String clean = cleanTime(hhmm);
        if (clean.isEmpty()) return 0L;
        String[] parts = clean.split(":");
        LocalTime time = LocalTime.of(Integer.parseInt(parts[0]), Integer.parseInt(parts[1]));
        return date.atTime(time).atZone(zone).toInstant().toEpochMilli();
    }

    private static long eventTime(ReminderDef def, Setting s, CityConfig city, LocalDate date, Map<String, Map<String, Long>> cache, Map<String, Map<String, Long>> memo) {
        ZoneId zone = ZoneId.of(city.tz);
        if ("fixed".equals(def.type)) {
            String t = cleanTime(s.time);
            if (t.isEmpty()) t = def.defaultTime;
            return fixedTimeEpoch(date, zone, t);
        }
        if ("fixed".equals(s.mode)) {
            String t = cleanTime(s.time);
            if (!t.isEmpty()) return fixedTimeEpoch(date, zone, t);
        }
        if ("prayer".equals(def.type)) {
            String prayer = s.prayer != null && !s.prayer.isEmpty() && !"all".equals(s.prayer) ? s.prayer : def.prayer;
            if (prayer == null) return 0L;
            int offset = s.offset;
            Map<String, Long> today = dayTimes(city, date, cache, memo);
            Long base = today.get(prayer);
            if (base == null) return 0L;
            return base + offset * 60000L;
        }
        if ("lastThird".equals(def.type)) {
            Map<String, Long> today = dayTimes(city, date, cache, memo);
            Map<String, Long> next = dayTimes(city, date.plusDays(1), cache, memo);
            Long maghrib = today.get("Maghrib");
            Long fajrNext = next.get("Fajr");
            if (maghrib == null || fajrNext == null) return 0L;
            return fajrNext - (fajrNext - maghrib) / 3L;
        }
        return 0L;
    }

    private static int requestCodeFor(String tag, String dateKey) {
        return (tag + "|" + dateKey).hashCode() & 0x7fffffff;
    }

    private static PendingIntent buildPendingIntent(Context ctx, ReminderDef def, String dateKey, long triggerAt) {
        Intent intent = new Intent(ctx, LocalReminderReceiver.class);
        intent.setAction(LocalReminderReceiver.ACTION + "." + def.key);
        intent.setData(Uri.parse("lillah://local-reminder/" + def.key + "/" + dateKey));
        intent.putExtra(LocalReminderReceiver.EXTRA_TAG, def.key);
        intent.putExtra(LocalReminderReceiver.EXTRA_TITLE, def.title);
        intent.putExtra(LocalReminderReceiver.EXTRA_BODY, def.body == null ? "" : def.body);
        intent.putExtra(LocalReminderReceiver.EXTRA_URL, def.url == null ? "/" : def.url);
        intent.putExtra(LocalReminderReceiver.EXTRA_DATE, dateKey);
        intent.putExtra(LocalReminderReceiver.EXTRA_TRIGGER_AT, triggerAt);
        int flags = PendingIntent.FLAG_UPDATE_CURRENT;
        if (Build.VERSION.SDK_INT >= 23) flags |= PendingIntent.FLAG_IMMUTABLE;
        return PendingIntent.getBroadcast(ctx, requestCodeFor(def.key, dateKey), intent, flags);
    }

    private static void cancelAlarm(Context ctx, AlarmManager am, String id) {
        try {
            int cut = id.lastIndexOf('|');
            if (cut <= 0) return;
            String tag = id.substring(0, cut);
            String dateKey = id.substring(cut + 1);
            Intent intent = new Intent(ctx, LocalReminderReceiver.class);
            intent.setAction(LocalReminderReceiver.ACTION + "." + tag);
            intent.setData(Uri.parse("lillah://local-reminder/" + tag + "/" + dateKey));
            int flags = PendingIntent.FLAG_NO_CREATE;
            if (Build.VERSION.SDK_INT >= 23) flags |= PendingIntent.FLAG_IMMUTABLE;
            PendingIntent pi = PendingIntent.getBroadcast(ctx, requestCodeFor(tag, dateKey), intent, flags);
            if (pi != null) {
                if (am != null) am.cancel(pi);
                pi.cancel();
            }
        } catch (Exception ignored) {
        }
    }

    private static void scheduleAlarm(AlarmManager am, PendingIntent pi, long triggerAt) {
        if (am == null || pi == null) return;
        boolean exact = true;
        if (Build.VERSION.SDK_INT >= 31) exact = am.canScheduleExactAlarms();
        if (Build.VERSION.SDK_INT >= 23) {
            if (exact) am.setExactAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, triggerAt, pi);
            else am.setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, triggerAt, pi);
        } else {
            am.setExact(AlarmManager.RTC_WAKEUP, triggerAt, pi);
        }
    }

    public static boolean canScheduleExactAlarms(Context context) {
        if (Build.VERSION.SDK_INT < 31) return true;
        try {
            AlarmManager am = (AlarmManager) context.getApplicationContext().getSystemService(Context.ALARM_SERVICE);
            return am != null && am.canScheduleExactAlarms();
        } catch (Exception ignored) {
            return false;
        }
    }

    public static boolean isIgnoringBatteryOptimizations(Context context) {
        if (Build.VERSION.SDK_INT < 23) return true;
        try {
            Context ctx = context.getApplicationContext();
            PowerManager pm = (PowerManager) ctx.getSystemService(Context.POWER_SERVICE);
            return pm != null && pm.isIgnoringBatteryOptimizations(ctx.getPackageName());
        } catch (Exception ignored) {
            return false;
        }
    }

    public static void ensurePeriodicJob(Context context) {
        try {
            Context ctx = context.getApplicationContext();
            JobScheduler scheduler = (JobScheduler) ctx.getSystemService(Context.JOB_SCHEDULER_SERVICE);
            if (scheduler == null) return;
            if (scheduler.getPendingJob(PERIODIC_JOB_ID) != null) return;
            ComponentName component = new ComponentName(ctx, ReminderJobService.class);
            JobInfo job = new JobInfo.Builder(PERIODIC_JOB_ID, component)
                    .setPeriodic(PERIODIC_INTERVAL_MS)
                    .setPersisted(true)
                    .build();
            scheduler.schedule(job);
        } catch (Exception error) {
            Log.w(TAG, "periodic job schedule failed", error);
        }
    }

    private static void scheduleMaintenance(Context ctx, AlarmManager am, ZoneId zone, long now) {
        if (am == null) return;
        try {
            LocalDate today = Instant.ofEpochMilli(now).atZone(zone).toLocalDate();
            long next = today.atTime(0, 5).atZone(zone).toInstant().toEpochMilli();
            if (next <= now + 1000L) {
                next = today.plusDays(1).atTime(0, 5).atZone(zone).toInstant().toEpochMilli();
            }
            Intent intent = new Intent(ctx, LocalReminderReceiver.class);
            intent.setAction(ACTION_MAINTENANCE);
            intent.setData(Uri.parse("lillah://local-reminder/maintenance"));
            int flags = PendingIntent.FLAG_UPDATE_CURRENT;
            if (Build.VERSION.SDK_INT >= 23) flags |= PendingIntent.FLAG_IMMUTABLE;
            PendingIntent pi = PendingIntent.getBroadcast(ctx, MAINTENANCE_REQUEST_CODE, intent, flags);
            boolean exact = true;
            if (Build.VERSION.SDK_INT >= 31) exact = am.canScheduleExactAlarms();
            if (Build.VERSION.SDK_INT >= 23) {
                if (exact) am.setExactAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, next, pi);
                else am.setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, next, pi);
            } else {
                am.setExact(AlarmManager.RTC_WAKEUP, next, pi);
            }
            ctx.getSharedPreferences(SCHED_PREFS, MODE_PRIVATE).edit()
                    .putLong(KEY_NEXT_MAINTENANCE, next)
                    .apply();
        } catch (Exception error) {
            Log.w(TAG, "maintenance schedule failed", error);
        }
    }

    public static void deliverMissed(Context context) {
        Context ctx = context.getApplicationContext();
        try {
            if (!LocalReminderReceiver.canPostNotifications(ctx)) return;
            CityConfig city = CityConfig.get(currentCityId(ctx));
            ZoneId zone = ZoneId.of(city.tz);
            Map<String, Setting> settings = loadSettings(ctx);
            Map<String, Map<String, Long>> cache = loadCachedTimes(ctx, city.id);
            Map<String, Map<String, Long>> memo = new HashMap<>();
            List<ReminderDef> defs = buildDefs();
            long now = System.currentTimeMillis();
            long windowStart = now - STALE_WINDOW_MS;
            LocalDate today = Instant.ofEpochMilli(now).atZone(zone).toLocalDate();
            for (int dayOffset = -1; dayOffset <= 0; dayOffset++) {
                LocalDate date = today.plusDays(dayOffset);
                for (ReminderDef def : defs) {
                    Setting s = settings.get(def.setting);
                    if (s == null) s = DEFAULTS.get(def.setting);
                    if (s == null || !s.enabled) continue;
                    long triggerAt = eventTime(def, s, city, date, cache, memo);
                    if (triggerAt <= 0L || triggerAt > now || triggerAt < windowStart) continue;
                    if (wasShownRecently(ctx, def.key, SHOWN_DEDUPE_MS)) continue;
                    String dateKey = date.toString();
                    Intent intent = new Intent(ctx, LocalReminderReceiver.class);
                    intent.setAction(LocalReminderReceiver.ACTION + "." + def.key);
                    intent.setData(Uri.parse("lillah://local-reminder/" + def.key + "/" + dateKey));
                    intent.putExtra(LocalReminderReceiver.EXTRA_TAG, def.key);
                    intent.putExtra(LocalReminderReceiver.EXTRA_TITLE, def.title);
                    intent.putExtra(LocalReminderReceiver.EXTRA_BODY, def.body == null ? "" : def.body);
                    intent.putExtra(LocalReminderReceiver.EXTRA_URL, def.url == null ? "/" : def.url);
                    intent.putExtra(LocalReminderReceiver.EXTRA_DATE, dateKey);
                    intent.putExtra(LocalReminderReceiver.EXTRA_TRIGGER_AT, triggerAt);
                    if (LocalReminderReceiver.showNotification(ctx, intent, def.key)) {
                        markShown(ctx, def.key);
                    }
                }
            }
        } catch (Exception error) {
            Log.w(TAG, "deliver missed failed", error);
        }
    }

    public static void rescheduleIfStaleAsync(final Context context) {
        final Context app = context.getApplicationContext();
        ensurePeriodicJob(app);
        boolean stale = true;
        try {
            SharedPreferences sched = app.getSharedPreferences(SCHED_PREFS, MODE_PRIVATE);
            long last = sched.getLong("lastReschedule", 0L);
            String lastCity = sched.getString("lastCity", "");
            long now = System.currentTimeMillis();
            stale = last <= 0L || now - last > RESCHEDULE_STALE_MS || !currentCityId(app).equals(lastCity);
        } catch (Exception ignored) {
            stale = true;
        }
        if (stale) rescheduleAsync(app);
    }

    public static void reschedule(Context context) {
        synchronized (LOCK) {
            Context ctx = context.getApplicationContext();
            try {
                String cityId = currentCityId(ctx);
                CityConfig city = CityConfig.get(cityId);
                ZoneId zone = ZoneId.of(city.tz);
                Map<String, Setting> settings = loadSettings(ctx);
                Map<String, Map<String, Long>> cache = loadCachedTimes(ctx, city.id);
                Map<String, Map<String, Long>> memo = new HashMap<>();
                List<ReminderDef> defs = buildDefs();
                long now = System.currentTimeMillis();
                long horizon = now + (HORIZON_DAYS + 1L) * 24L * 3600L * 1000L;
                LocalDate today = Instant.ofEpochMilli(now).atZone(zone).toLocalDate();
                AlarmManager am = (AlarmManager) ctx.getSystemService(Context.ALARM_SERVICE);
                SharedPreferences sched = ctx.getSharedPreferences(SCHED_PREFS, MODE_PRIVATE);
                Set<String> oldPending = new HashSet<>(sched.getStringSet(KEY_PENDING, new HashSet<String>()));
                Set<String> newPending = new HashSet<>();
                int scheduled = 0;
                for (int dayOffset = -1; dayOffset <= HORIZON_DAYS; dayOffset++) {
                    LocalDate date = today.plusDays(dayOffset);
                    for (ReminderDef def : defs) {
                        Setting s = settings.get(def.setting);
                        if (s == null) s = DEFAULTS.get(def.setting);
                        if (s == null || !s.enabled) continue;
                        long triggerAt = eventTime(def, s, city, date, cache, memo);
                        if (triggerAt <= now + 1000L || triggerAt > horizon) continue;
                        String dateKey = date.toString();
                        String id = def.key + "|" + dateKey;
                        if (!newPending.add(id)) continue;
                        PendingIntent pi = buildPendingIntent(ctx, def, dateKey, triggerAt);
                        if (pi == null) continue;
                        scheduleAlarm(am, pi, triggerAt);
                        scheduled++;
                    }
                }
                for (String id : oldPending) {
                    if (!newPending.contains(id)) cancelAlarm(ctx, am, id);
                }
                sched.edit()
                        .putStringSet(KEY_PENDING, newPending)
                        .putLong("lastReschedule", now)
                        .putString("lastCity", city.id)
                        .putInt("lastScheduled", scheduled)
                        .apply();
                ensurePeriodicJob(ctx);
                scheduleMaintenance(ctx, am, zone, now);
                Log.i(TAG, "rescheduled " + scheduled + " local reminders for " + city.id);
            } catch (Exception error) {
                Log.w(TAG, "reschedule failed", error);
            }
        }
    }

    public static void rescheduleAsync(final Context context) {
        final Context app = context.getApplicationContext();
        synchronized (ASYNC_LOCK) {
            if (workerRunning) {
                workerDirty = true;
                return;
            }
            workerRunning = true;
        }
        Thread thread = new Thread(new Runnable() {
            @Override
            public void run() {
                while (true) {
                    reschedule(app);
                    synchronized (ASYNC_LOCK) {
                        if (!workerDirty) {
                            workerRunning = false;
                            return;
                        }
                        workerDirty = false;
                    }
                }
            }
        });
        thread.setDaemon(true);
        thread.start();
    }

    public static boolean wasShownRecently(Context ctx, String tag, long windowMs) {
        if (tag == null || tag.isEmpty()) return false;
        try {
            SharedPreferences prefs = ctx.getApplicationContext().getSharedPreferences(SHOWN_PREFS, MODE_PRIVATE);
            long last = prefs.getLong("t:" + tag, 0L);
            return last > 0L && Math.abs(System.currentTimeMillis() - last) < windowMs;
        } catch (Exception ignored) {
            return false;
        }
    }

    public static void markShown(Context ctx, String tag) {
        if (tag == null || tag.isEmpty()) return;
        try {
            SharedPreferences prefs = ctx.getApplicationContext().getSharedPreferences(SHOWN_PREFS, MODE_PRIVATE);
            prefs.edit().putLong("t:" + tag, System.currentTimeMillis()).apply();
        } catch (Exception ignored) {
        }
    }
}
