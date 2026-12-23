package app.lillahnamdi;

import java.util.HashMap;
import java.util.Map;

/* نفس قائمة مدن التطبيق (صفحة الصلاة والرئيسية) لحساب المواقيت محليًا بلا إنترنت. */
public final class CityConfig {
    public final String id;
    public final String name;
    public final String tz;
    public final double lat;
    public final double lng;
    public final int method;
    public final int school;
    public final String tune;
    public final String methodSettings;

    private CityConfig(String id, String name, double lat, double lng, String tz, int method, String tune, String methodSettings, int school) {
        this.id = id;
        this.name = name;
        this.lat = lat;
        this.lng = lng;
        this.tz = tz;
        this.method = method;
        this.tune = tune;
        this.methodSettings = methodSettings;
        this.school = school;
    }

    private static final Map<String, CityConfig> ALL = new HashMap<>();

    private static void add(String id, String name, double lat, double lng, String tz, int method, String tune, String methodSettings, int school) {
        ALL.put(id, new CityConfig(id, name, lat, lng, tz, method, tune, methodSettings, school));
    }

    static {
        add("makkah", "مكة المكرمة", 21.4225, 39.8262, "Asia/Riyadh", 4, null, null, 0);
        add("madinah", "المدينة المنورة", 24.4672, 39.6111, "Asia/Riyadh", 4, null, null, 0);
        add("riyadh", "الرياض", 24.7136, 46.6753, "Asia/Riyadh", 4, null, null, 0);
        add("jeddah", "جدة", 21.4858, 39.1925, "Asia/Riyadh", 4, null, null, 0);
        add("dammam", "الدمام", 26.4207, 50.0888, "Asia/Riyadh", 4, null, null, 0);
        add("abha", "أبها", 18.2164, 42.5053, "Asia/Riyadh", 4, null, null, 0);
        add("cairo", "القاهرة", 30.0444, 31.2357, "Africa/Cairo", 5, null, null, 0);
        add("alexandria", "الإسكندرية", 31.2001, 29.9187, "Africa/Cairo", 5, null, null, 0);
        add("khartoum", "الخرطوم", 15.5007, 32.5599, "Africa/Khartoum", 5, null, null, 0);
        add("dubai", "دبي", 25.2048, 55.2708, "Asia/Dubai", 16, "0,0,-3,0,0,0,0,0,0", null, 0);
        add("abudhabi", "أبوظبي", 24.4539, 54.3773, "Asia/Dubai", 16, "0,0,-3,-1,0,0,0,-1,0", null, 0);
        add("doha", "الدوحة", 25.2854, 51.531, "Asia/Qatar", 10, null, null, 0);
        add("kuwait", "الكويت", 29.3759, 47.9774, "Asia/Kuwait", 9, null, null, 0);
        add("manama", "المنامة", 26.2285, 50.586, "Asia/Bahrain", 99, "0,0,0,1,0,0,0,0,0", "18.5,null,18", 0);
        add("muscat", "مسقط", 23.588, 58.3829, "Asia/Muscat", 3, "0,0,1,5,6,6,0,4,0", null, 0);
        add("sanaa", "صنعاء", 15.3694, 44.191, "Asia/Aden", 3, "0,0,0,10,-4,8,0,-19,0", null, 0);
        add("aden", "عدن", 12.7797, 45.0368, "Asia/Aden", 3, "0,0,0,11,1,6,0,-4,0", null, 0);
        add("hodeidah", "الحديدة", 14.7979, 42.9545, "Asia/Aden", 3, "0,1,0,10,1,6,0,-4,0", null, 0);
        add("hadramout", "حضرموت (المكلا)", 14.5425, 49.1242, "Asia/Aden", 3, "0,1,0,10,0,6,0,-4,0", null, 0);
        add("taiz", "تعز", 13.5795, 44.0209, "Asia/Aden", 3, "0,1,0,11,1,10,0,-4,0", null, 0);
        add("amman", "عمّان", 31.9539, 35.9106, "Asia/Amman", 23, "0,-1,-7,0,1,1,0,0,0", null, 0);
        add("quds", "القدس", 31.7683, 35.2137, "Asia/Jerusalem", 99, "0,0,0,0,0,3,0,1,0", "18,null,17.9", 0);
        add("gaza", "غزة", 31.5017, 34.4668, "Asia/Gaza", 99, "0,0,0,0,0,3,0,1,0", "18,null,17.9", 0);
        add("beirut", "بيروت", 33.8938, 35.5018, "Asia/Beirut", 3, "0,-6,-1,0,2,4,0,3,0", null, 0);
        add("damascus", "دمشق", 33.5138, 36.2765, "Asia/Damascus", 3, "0,0,0,0,0,2,0,0,0", null, 0);
        add("baghdad", "بغداد", 33.3152, 44.3661, "Asia/Baghdad", 3, "0,0,-1,5,3,3,0,0,0", null, 0);
        add("tunis", "تونس", 36.8065, 10.1815, "Africa/Tunis", 18, "0,0,0,7,1,3,0,2,0", null, 0);
        add("algiers", "الجزائر", 36.7538, 3.0588, "Africa/Algiers", 19, "0,0,0,1,1,4,0,1,0", null, 0);
        add("rabat", "الرباط", 34.0138, -6.8498, "Africa/Casablanca", 21, "0,-1,-3,0,0,-1,0,0,0", null, 0);
        add("tripoli", "طرابلس", 32.8872, 13.1913, "Africa/Tripoli", 5, null, null, 0);
        add("istanbul", "إستانبول", 41.0082, 28.9784, "Europe/Istanbul", 13, "0,0,0,4,0,0,0,0,0", null, 0);
        add("london", "لندن", 51.5074, -0.1278, "Europe/London", 15, null, null, 1);
        add("paris", "باريس", 48.8566, 2.3522, "Europe/Paris", 12, null, null, 0);
        add("berlin", "برلين", 52.52, 13.405, "Europe/Berlin", 99, "0,0,-7,5,4,6,0,0,0", "18,null,16", 0);
        add("newyork", "نيويورك", 40.7128, -74.006, "America/New_York", 2, null, null, 0);
        add("toronto", "تورونتو", 43.6532, -79.3832, "America/Toronto", 2, null, null, 0);
        add("kualalumpur", "كوالالمبور", 3.139, 101.6869, "Asia/Kuala_Lumpur", 17, "0,11,0,2,1,2,0,1,0", null, 0);
        add("jakarta", "جاكرتا", -6.2088, 106.8456, "Asia/Jakarta", 20, "0,3,-3,4,3,3,0,3,0", null, 0);
        add("islamabad", "إسلام آباد", 33.6844, 73.0479, "Asia/Karachi", 1, null, null, 1);
        add("delhi", "دلهي", 28.6139, 77.209, "Asia/Kolkata", 1, null, null, 1);
    }

    public static CityConfig get(String id) {
        String key = id == null ? "" : id.trim().toLowerCase(java.util.Locale.US);
        CityConfig city = ALL.get(key);
        return city != null ? city : ALL.get("makkah");
    }
}
