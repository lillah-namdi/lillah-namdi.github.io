package app.lillahnamdi;

import java.time.LocalDate;
import java.time.LocalTime;
import java.time.ZoneId;
import java.time.ZoneOffset;
import java.time.ZonedDateTime;
import java.util.LinkedHashMap;
import java.util.Map;

/* حساب مواقيت الصلاة محليًا بلا إنترنت (خوارزمية PrayTimes مثل aladhan) مع طرق الحساب والتعديلات tune. */
public final class PrayerTimesCalculator {
    public static final String FAJR = "Fajr";
    public static final String SUNRISE = "Sunrise";
    public static final String DHUHR = "Dhuhr";
    public static final String ASR = "Asr";
    public static final String MAGHRIB = "Maghrib";
    public static final String ISHA = "Isha";

    private PrayerTimesCalculator() {
    }

    private static double dtr(double d) {
        return d * Math.PI / 180.0;
    }

    private static double rtd(double r) {
        return r * 180.0 / Math.PI;
    }

    private static double sin(double d) {
        return Math.sin(dtr(d));
    }

    private static double cos(double d) {
        return Math.cos(dtr(d));
    }

    private static double tan(double d) {
        return Math.tan(dtr(d));
    }

    private static double arcsin(double x) {
        return rtd(Math.asin(Math.max(-1.0, Math.min(1.0, x))));
    }

    private static double arccos(double x) {
        return rtd(Math.acos(Math.max(-1.0, Math.min(1.0, x))));
    }

    private static double arccot(double x) {
        return rtd(Math.atan2(1.0, x));
    }

    private static double fixAngle(double a) {
        double v = a - 360.0 * Math.floor(a / 360.0);
        return v < 0 ? v + 360.0 : v;
    }

    private static double fixHour(double a) {
        double v = a - 24.0 * Math.floor(a / 24.0);
        return v < 0 ? v + 24.0 : v;
    }

    private static double julian(int y, int m, int d) {
        if (m <= 2) {
            y -= 1;
            m += 12;
        }
        double a = Math.floor(y / 100.0);
        double b = 2.0 - a + Math.floor(a / 4.0);
        return Math.floor(365.25 * (y + 4716)) + Math.floor(30.6001 * (m + 1)) + d + b - 1524.5;
    }

    private static final class SunPos {
        final double decl;
        final double eqt;

        SunPos(double decl, double eqt) {
            this.decl = decl;
            this.eqt = eqt;
        }
    }

    private static SunPos sunPosition(double jd) {
        double d = jd - 2451545.0;
        double g = fixAngle(357.529 + 0.98560028 * d);
        double q = fixAngle(280.459 + 0.98564736 * d);
        double l = fixAngle(q + 1.915 * sin(g) + 0.020 * sin(2 * g));
        double e = 23.439 - 0.00000036 * d;
        double decl = arcsin(sin(e) * sin(l));
        double ra = rtd(Math.atan2(cos(e) * sin(l), cos(l))) / 15.0;
        ra = fixHour(ra);
        double eqt = q / 15.0 - ra;
        return new SunPos(decl, eqt);
    }

    private static double midDay(double jDate, double t) {
        return fixHour(12.0 - sunPosition(jDate + t / 24.0).eqt);
    }

    private static double sunAngleTime(double jDate, double lat, double angle, double t, boolean ccw) {
        double decl = sunPosition(jDate + t / 24.0).decl;
        double noon = midDay(jDate, t);
        double c = (-sin(angle) - sin(decl) * sin(lat)) / (cos(decl) * cos(lat));
        if (c > 1.0 || c < -1.0) return Double.NaN;
        double tt = arccos(c) / 15.0;
        return noon + (ccw ? -tt : tt);
    }

    private static double asrTime(double jDate, double lat, int school, double t) {
        double decl = sunPosition(jDate + t / 24.0).decl;
        double factor = school == 1 ? 2.0 : 1.0;
        double angle = -arccot(factor + tan(Math.abs(lat - decl)));
        return sunAngleTime(jDate, lat, angle, t, false);
    }

    /* ترتيب methodSettings لطريقة 99: زاوية الفجر، زاوية المغرب (null)، زاوية العشاء. */
    private static double[] anglesFor(CityConfig city) {
        double fajr = 18.0;
        double isha = 17.0;
        double ishaMinutes = 0.0;
        double maghribAngle = Double.NaN;
        switch (city.method) {
            case 1:
                fajr = 18.0;
                isha = 18.0;
                break;
            case 2:
                fajr = 15.0;
                isha = 15.0;
                break;
            case 3:
                fajr = 18.0;
                isha = 17.0;
                break;
            case 4:
                fajr = 18.5;
                ishaMinutes = 90.0;
                break;
            case 5:
                fajr = 19.5;
                isha = 17.5;
                break;
            case 7:
                fajr = 17.7;
                isha = 14.0;
                maghribAngle = 4.5;
                break;
            case 8:
                fajr = 19.5;
                ishaMinutes = 90.0;
                break;
            case 9:
                fajr = 18.0;
                isha = 17.5;
                break;
            case 10:
                fajr = 18.0;
                ishaMinutes = 90.0;
                break;
            case 11:
                fajr = 20.0;
                isha = 18.0;
                break;
            case 12:
                fajr = 12.0;
                isha = 12.0;
                break;
            case 13:
                fajr = 18.0;
                isha = 17.0;
                break;
            case 14:
                fajr = 16.0;
                isha = 15.0;
                break;
            case 15:
            case 18:
            case 23:
                fajr = 18.0;
                isha = 18.0;
                break;
            case 16:
                fajr = 18.2;
                isha = 18.2;
                break;
            case 17:
            case 20:
                fajr = 20.0;
                isha = 18.0;
                break;
            case 19:
            case 21:
            case 22:
                fajr = 18.0;
                isha = 17.0;
                break;
            case 99:
                fajr = 18.0;
                isha = 17.0;
                break;
            default:
                break;
        }
        if (city.method == 99 && city.methodSettings != null) {
            String[] parts = city.methodSettings.split(",");
            if (parts.length > 0) {
                try {
                    fajr = Double.parseDouble(parts[0].trim());
                } catch (Exception ignored) {
                }
            }
            if (parts.length > 1) {
                String v = parts[1].trim();
                if (!v.isEmpty() && !"null".equalsIgnoreCase(v)) {
                    try {
                        maghribAngle = Double.parseDouble(v);
                    } catch (Exception ignored) {
                    }
                }
            }
            if (parts.length > 2) {
                String v = parts[2].trim();
                if (!v.isEmpty() && !"null".equalsIgnoreCase(v)) {
                    try {
                        isha = Double.parseDouble(v);
                    } catch (Exception ignored) {
                    }
                }
            }
        }
        return new double[]{fajr, isha, ishaMinutes, maghribAngle};
    }

    private static int[] parseTune(String tune) {
        int[] offsets = new int[9];
        if (tune == null || tune.trim().isEmpty()) return offsets;
        String[] parts = tune.split(",");
        for (int i = 0; i < offsets.length && i < parts.length; i++) {
            try {
                offsets[i] = (int) Math.round(Double.parseDouble(parts[i].trim()));
            } catch (Exception ignored) {
            }
        }
        return offsets;
    }

    private static long toEpochMillis(LocalDate date, ZoneId zone, double hours) {
        long minutes = Math.round(hours * 60.0);
        int norm = (int) (((minutes % 1440) + 1440) % 1440);
        LocalTime time = LocalTime.of(norm / 60, norm % 60);
        ZonedDateTime zdt = date.atTime(time).atZone(zone);
        return zdt.toInstant().toEpochMilli();
    }

    public static Map<String, Long> compute(CityConfig city, LocalDate date) {
        double lat = city.lat;
        double lng = city.lng;
        ZoneId zone = ZoneId.of(city.tz);
        ZoneOffset offset = zone.getRules().getOffset(date.atStartOfDay(zone).toInstant());
        double tzHours = offset.getTotalSeconds() / 3600.0;
        double jDate = julian(date.getYear(), date.getMonthValue(), date.getDayOfMonth()) - lng / (15.0 * 24.0);

        double[] angles = anglesFor(city);
        double fajrAngle = angles[0];
        double ishaAngle = angles[1];
        double ishaMinutes = angles[2];
        double maghribAngle = angles[3];

        double fajr = sunAngleTime(jDate, lat, fajrAngle, 5.0, true);
        double sunrise = sunAngleTime(jDate, lat, 0.833, 6.0, true);
        double dhuhr = midDay(jDate, 12.0);
        double asr = asrTime(jDate, lat, city.school, 13.0);
        double sunset = sunAngleTime(jDate, lat, 0.833, 18.0, false);
        double maghrib = Double.isNaN(maghribAngle) ? sunset : sunAngleTime(jDate, lat, maghribAngle, 18.0, false);
        double isha = ishaMinutes > 0 ? maghrib + ishaMinutes / 60.0 : sunAngleTime(jDate, lat, ishaAngle, 18.0, false);

        double shift = tzHours - lng / 15.0;
        fajr += shift;
        sunrise += shift;
        dhuhr += shift;
        asr += shift;
        sunset += shift;
        maghrib += shift;
        isha += shift;

        /* خطوط العرض العالية: احتياط بسيط لو غابت الزاوية */
        if (Double.isNaN(sunrise)) sunrise = dhuhr - 6.0;
        if (Double.isNaN(sunset)) sunset = dhuhr + 6.0;
        if (Double.isNaN(maghrib)) maghrib = sunset;
        double night = 24.0 + sunrise - sunset;
        if (Double.isNaN(fajr)) fajr = sunrise - night / 7.0;
        if (Double.isNaN(isha)) isha = sunset + night / 7.0;
        if (Double.isNaN(dhuhr)) dhuhr = 12.0;
        if (Double.isNaN(asr)) asr = dhuhr + 3.5;

        int[] tune = parseTune(city.tune);
        fajr += tune[1] / 60.0;
        sunrise += tune[2] / 60.0;
        dhuhr += tune[3] / 60.0;
        asr += tune[4] / 60.0;
        maghrib += tune[5] / 60.0;
        isha += tune[7] / 60.0;

        Map<String, Long> out = new LinkedHashMap<>();
        out.put(FAJR, toEpochMillis(date, zone, fajr));
        out.put(SUNRISE, toEpochMillis(date, zone, sunrise));
        out.put(DHUHR, toEpochMillis(date, zone, dhuhr));
        out.put(ASR, toEpochMillis(date, zone, asr));
        out.put(MAGHRIB, toEpochMillis(date, zone, maghrib));
        out.put(ISHA, toEpochMillis(date, zone, isha));
        return out;
    }
}
