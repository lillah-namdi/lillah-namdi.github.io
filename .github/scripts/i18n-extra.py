import json, os, re, sys

EXTRA = {
    "en": {"التقدم": "Progress", "الأسبوع": "Week", "الشهر": "Month", "السنة": "Year",
           "إجمالي ما أنجزت": "Total completed", "أيام الإنجاز": "Active days", "الإعدادات": "Settings",
           "يناير": "January", "فبراير": "February", "مارس": "March", "أبريل": "April", "مايو": "May", "يونيو": "June",
           "يوليو": "July", "أغسطس": "August", "سبتمبر": "September", "أكتوبر": "October", "نوفمبر": "November", "ديسمبر": "December"},
    "ur": {"التقدم": "پیش رفت", "الأسبوع": "ہفتہ", "الشهر": "مہینہ", "السنة": "سال",
           "إجمالي ما أنجزت": "کل مکمل", "أيام الإنجاز": "کارنامے کے دن", "الإعدادات": "ترتیبات",
           "يناير": "جنوری", "فبراير": "فروری", "مارس": "مارچ", "أبريل": "اپریل", "مايو": "مئی", "يونيو": "جون",
           "يوليو": "جولائی", "أغسطس": "اگست", "سبتمبر": "ستمبر", "أكتوبر": "اکتوبر", "نوفمبر": "نومبر", "ديسمبر": "دسمبر"},
    "ru": {"التقدم": "Прогресс", "الأسبوع": "Неделя", "الشهر": "Месяц", "السنة": "Год",
           "إجمالي ما أنجزت": "Всего выполнено", "أيام الإنجاز": "Дней с делами", "الإعدادات": "Настройки",
           "يناير": "Январь", "فبراير": "Февраль", "مارس": "Март", "أبريل": "Апрель", "مايو": "Май", "يونيو": "Июнь",
           "يوليو": "Июль", "أغسطس": "Август", "سبتمبر": "Сентябрь", "أكتوبر": "Октябрь", "نوفمبر": "Ноябрь", "ديسمبر": "Декабрь"},
    "zh": {"التقدم": "进度", "الأسبوع": "本周", "الشهر": "本月", "السنة": "本年",
           "إجمالي ما أنجزت": "已完成总数", "أيام الإنجاز": "完成天数", "الإعدادات": "设置",
           "يناير": "一月", "فبراير": "二月", "مارس": "三月", "أبريل": "四月", "مايو": "五月", "يونيو": "六月",
           "يوليو": "七月", "أغسطس": "八月", "سبتمبر": "九月", "أكتوبر": "十月", "نوفمبر": "十一月", "ديسمبر": "十二月"},
}

PATTERN_ANCHOR = "    if ((m = /^سورة (.+) · الآية (.+)$/.exec(s))) {"
PATTERN_ADD = """    if ((m = /^([٠-٩0-9]+) – ([٠-٩0-9]+) (.+)$/.exec(s))) {
      var moRange = tr(m[3], l);
      if (moRange) return num(m[1], l) + " – " + num(m[2], l) + " " + moRange;
    }
    if ((m = /^(.+) ([٠-٩0-9]+)$/.exec(s))) {
      var moY = tr(m[1], l);
      if (moY) return moY + " " + num(m[2], l);
    }
"""


def patch(root):
    p = os.path.join(root, "i18n.js")
    s = open(p, encoding="utf-8").read()
    if "/*EXTRA_I18N*/" not in s:
        anchor = "  var SKIP_SEL = "
        assert anchor in s
        inject = "  /*EXTRA_I18N*/(function(){var x=" + json.dumps(EXTRA, ensure_ascii=False, separators=(",", ":")) + ";for(var l in x){for(var k in x[l]){D[l][k]=x[l][k];}}})();\n"
        s = s.replace(anchor, inject + anchor, 1)
    if "moRange" not in s:
        assert PATTERN_ANCHOR in s
        s = s.replace(PATTERN_ANCHOR, PATTERN_ADD + PATTERN_ANCHOR, 1)
    open(p, "w", encoding="utf-8").write(s)

    skip = {".git", ".github", "android", "node_modules", "downloads", "lillah-namdi"}
    pages = []
    for dp, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in skip]
        if "index.html" in files:
            pages.append(os.path.relpath(os.path.join(dp, "index.html"), root).replace(os.sep, "/"))
    missing = []
    fixed = 0
    for rel in sorted(pages):
        fp = os.path.join(root, rel)
        t = open(fp, encoding="utf-8").read()
        if "/i18n.js" not in t:
            marker = '<script src="/fcm-client.js'
            if marker in t:
                t = t.replace(marker, '<script src="/i18n.js?v=1"></script>\n' + marker, 1)
                open(fp, "w", encoding="utf-8").write(t)
                fixed += 1
            else:
                missing.append(rel)
    print("pages", len(pages), "fixed_missing_i18n", fixed, "still_missing", missing)
    assert not missing, missing


if __name__ == "__main__":
    patch(sys.argv[1] if len(sys.argv) > 1 else ".")
