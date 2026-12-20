import re, sys, io

CITIES = [
 ("makkah", "مكة المكرمة", 21.4225, 39.8262, "Asia/Riyadh", 4, None, None, None),
 ("madinah", "المدينة المنورة", 24.4672, 39.6111, "Asia/Riyadh", 4, None, None, None),
 ("riyadh", "الرياض", 24.7136, 46.6753, "Asia/Riyadh", 4, None, None, None),
 ("jeddah", "جدة", 21.4858, 39.1925, "Asia/Riyadh", 4, None, None, None),
 ("dammam", "الدمام", 26.4207, 50.0888, "Asia/Riyadh", 4, None, None, None),
 ("abha", "أبها", 18.2164, 42.5053, "Asia/Riyadh", 4, None, None, None),
 ("cairo", "القاهرة", 30.0444, 31.2357, "Africa/Cairo", 5, None, None, None),
 ("alexandria", "الإسكندرية", 31.2001, 29.9187, "Africa/Cairo", 5, None, None, None),
 ("khartoum", "الخرطوم", 15.5007, 32.5599, "Africa/Khartoum", 5, None, None, None),
 ("dubai", "دبي", 25.2048, 55.2708, "Asia/Dubai", 16, None, None, None),
 ("abudhabi", "أبوظبي", 24.4539, 54.3773, "Asia/Dubai", 16, None, None, None),
 ("doha", "الدوحة", 25.2854, 51.531, "Asia/Qatar", 10, None, None, None),
 ("kuwait", "الكويت", 29.3759, 47.9774, "Asia/Kuwait", 9, None, None, None),
 ("manama", "المنامة", 26.2285, 50.586, "Asia/Bahrain", 99, "0,0,0,1,0,0,0,0,0", "18.5,null,18", None),
 ("muscat", "مسقط", 23.588, 58.3829, "Asia/Muscat", 3, "0,0,1,5,6,6,0,4,0", None, None),
 ("sanaa", "صنعاء", 15.3694, 44.191, "Asia/Aden", 3, "0,0,0,0,0,8,0,-25,0", None, None),
 ("amman", "عمّان", 31.9539, 35.9106, "Asia/Amman", 23, "0,0,-1,0,1,0,0,0,0", None, None),
 ("quds", "القدس", 31.7683, 35.2137, "Asia/Jerusalem", 99, "0,0,0,0,0,3,0,1,0", "18,null,17.9", None),
 ("gaza", "غزة", 31.5017, 34.4668, "Asia/Gaza", 99, "0,0,0,0,0,3,0,1,0", "18,null,17.9", None),
 ("beirut", "بيروت", 33.8938, 35.5018, "Asia/Beirut", 3, "0,-6,-1,0,2,4,0,3,0", None, None),
 ("damascus", "دمشق", 33.5138, 36.2765, "Asia/Damascus", 3, "0,0,0,0,0,2,0,0,0", None, None),
 ("baghdad", "بغداد", 33.3152, 44.3661, "Asia/Baghdad", 3, "0,0,-1,5,3,3,0,0,0", None, None),
 ("tunis", "تونس", 36.8065, 10.1815, "Africa/Tunis", 18, "0,0,0,7,1,3,0,2,0", None, None),
 ("algiers", "الجزائر", 36.7538, 3.0588, "Africa/Algiers", 19, "0,0,0,1,1,4,0,1,0", None, None),
 ("rabat", "الرباط", 34.0138, -6.8498, "Africa/Casablanca", 21, "0,-1,0,0,0,0,0,0,0", None, None),
 ("tripoli", "طرابلس", 32.8872, 13.1913, "Africa/Tripoli", 5, None, None, None),
 ("istanbul", "إستانبول", 41.0082, 28.9784, "Europe/Istanbul", 13, "0,-1,0,4,0,0,0,0,0", None, None),
 ("london", "لندن", 51.5074, -0.1278, "Europe/London", 15, None, None, 1),
 ("paris", "باريس", 48.8566, 2.3522, "Europe/Paris", 12, None, None, None),
 ("berlin", "برلين", 52.52, 13.405, "Europe/Berlin", 99, "0,0,-7,5,4,7,0,0,0", "18,null,16", None),
 ("newyork", "نيويورك", 40.7128, -74.006, "America/New_York", 2, None, None, None),
 ("toronto", "تورونتو", 43.6532, -79.3832, "America/Toronto", 2, None, None, None),
 ("kualalumpur", "كوالالمبور", 3.139, 101.6869, "Asia/Kuala_Lumpur", 17, "0,11,0,2,1,2,0,1,0", None, None),
 ("jakarta", "جاكرتا", -6.2088, 106.8456, "Asia/Jakarta", 20, "0,3,-3,4,3,3,0,3,0", None, None),
 ("islamabad", "إسلام آباد", 33.6844, 73.0479, "Asia/Karachi", 1, None, None, 1),
 ("delhi", "دلهي", 28.6139, 77.209, "Asia/Kolkata", 1, None, None, 1),
]

def js_array(indent="      "):
    lines = ["var PRAYER_CITIES = ["]
    for i, (cid, name, lat, lng, tz, method, tune, ms, school) in enumerate(CITIES):
        parts = [f'id: "{cid}"', f'name: "{name}"', f'lat: {lat}', f'lng: {lng}', f'tz: "{tz}"', f'method: {method}']
        if tune: parts.append(f'tune: "{tune}"')
        if ms: parts.append(f'methodSettings: "{ms}"')
        if school: parts.append(f'school: {school}')
        comma = "," if i < len(CITIES) - 1 else ""
        lines.append(indent + "{ " + ", ".join(parts) + " }" + comma)
    lines.append("    ];")
    return "\n".join(lines)

def js_object():
    lines = ["const CITIES = {"]
    for (cid, name, lat, lng, tz, method, tune, ms, school) in CITIES:
        parts = [f"lat: {lat}", f"lng: {lng}", f"method: {method}"]
        if tune: parts.append(f'tune: "{tune}"')
        if ms: parts.append(f'methodSettings: "{ms}"')
        if school: parts.append(f"school: {school}")
        lines.append(f'  {cid}: {{ ' + ", ".join(parts) + " },")
    lines.append("};")
    return "\n".join(lines)

URL_OLD = '      if (city.tune) url += "&tune=" + encodeURIComponent(city.tune);'
URL_NEW = ('      if (city.tune) url += "&tune=" + encodeURIComponent(city.tune);\n'
           '      if (city.methodSettings) url += "&methodSettings=" + encodeURIComponent(city.methodSettings);\n'
           '      if (city.school) url += "&school=" + encodeURIComponent(city.school);')
TUNE_OLD = 'var cityTune = function (city) { return city && city.tune ? String(city.tune) : ""; };'
TUNE_NEW = 'var cityTune = function (city) { return city ? [city.method || "", city.tune || "", city.methodSettings || "", city.school || ""].join("|") : ""; };'

def patch_html(text):
    n = len(re.findall(r'var PRAYER_CITIES = \[.*?\];', text, flags=re.S))
    assert n == 1, f"PRAYER_CITIES blocks: {n}"
    text = re.sub(r'var PRAYER_CITIES = \[.*?\];', lambda m: js_array("      "), text, count=1, flags=re.S)
    assert text.count(URL_OLD) == 1, f"tune url lines: {text.count(URL_OLD)}"
    text = text.replace(URL_OLD, URL_NEW, 1)
    assert text.count(TUNE_OLD) == 1, f"cityTune defs: {text.count(TUNE_OLD)}"
    text = text.replace(TUNE_OLD, TUNE_NEW, 1)
    return text

def patch_mjs(text):
    n = len(re.findall(r'const CITIES = \{.*?\n\};', text, flags=re.S))
    assert n == 1, f"CITIES blocks: {n}"
    text = re.sub(r'const CITIES = \{.*?\n\};', lambda m: js_object(), text, count=1, flags=re.S)
    old_tune = '  if (city.tune) url += `&tune=${encodeURIComponent(city.tune)}`;'
    new_tune = (old_tune + '\n'
                '  if (city.methodSettings) url += `&methodSettings=${encodeURIComponent(city.methodSettings)}`;\n'
                '  if (city.school) url += `&school=${encodeURIComponent(city.school)}`;')
    assert text.count(old_tune) == 1, f"mjs tune line: {text.count(old_tune)}"
    text = text.replace(old_tune, new_tune, 1)
    return text

if __name__ == "__main__":
    for path, fn in [("prayer/index.html", patch_html), ("index.html", patch_html), (".github/scripts/send-fcm.mjs", patch_mjs)]:
        s = io.open(path, encoding="utf-8").read()
        out = fn(s)
        io.open(path, "w", encoding="utf-8").write(out)
        print("patched", path, len(s), "->", len(out))
