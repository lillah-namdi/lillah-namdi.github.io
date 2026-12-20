#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import os
import sys

ROOT = sys.argv[1] if len(sys.argv) > 1 else "."
MORE = os.path.join(ROOT, "more", "index.html")
ACTIVITY = os.path.join(ROOT, "android", "app", "src", "main", "java", "app", "lillahnamdi", "MainActivity.java")


def replace_once(text, old, new, label):
    count = text.count(old)
    if count != 1:
        raise SystemExit(f"{label}: expected 1 match, found {count}")
    return text.replace(old, new, 1)


# ---------- more/index.html ----------
with open(MORE, "r", encoding="utf-8") as f:
    html = f.read()

old_install = '''<section class="card" id="install">
  <div class="card-head"><h2>إضافة إلى الشاشة الرئيسية</h2><svg class="ic" aria-hidden="true" focusable="false"><use href="#i-download"></use></svg></div>
  <ol class="steps">
    <li>افتح التطبيق من متصفح هاتفك.</li>
    <li>على أندرويد: قائمة المتصفح ← «إضافة إلى الشاشة الرئيسية».</li>
    <li>على آيفون في سفاري: زر المشاركة ← «إضافة إلى الشاشة الرئيسية».</li>
    <li>سيفتح التطبيق بعدها بأيقونته واسمه، وتبقى أذكارك محفوظة على جهازك.</li>
  </ol>
  <button type="button" class="btn" data-install hidden>تثبيت التطبيق</button>
</section>'''
new_install = '''<section class="card" id="install">
  <div class="card-head"><h2>إضافة إلى الشاشة الرئيسية</h2><svg class="ic" aria-hidden="true" focusable="false"><use href="#i-download"></use></svg></div>
  <button type="button" class="btn gold-btn" data-install style="width:100%">تثبيت التطبيق</button>
  <p class="muted small" data-install-msg role="status" hidden></p>
</section>'''
if old_install in html:
    html = replace_once(html, old_install, new_install, "install card")

old_share = '''<section class="card">
  <div class="card-head"><h2>مشاركة التطبيق</h2><svg class="ic" aria-hidden="true" focusable="false"><use href="#i-share"></use></svg></div>
  <p class="muted small">شارك الرابط مع من تحب.</p>
  <div class="row">
    <button type="button" class="btn" data-share>مشاركة</button>
    <button type="button" class="btn ghost" data-copy-link>نسخ الرابط</button>
  </div>
</section>'''
new_share = '''<section class="card">
  <div class="card-head"><h2>مشاركة التطبيق</h2><svg class="ic" aria-hidden="true" focusable="false"><use href="#i-share"></use></svg></div>
  <button type="button" class="btn gold-btn" data-share style="width:100%">مشاركة</button>
</section>'''
if old_share in html:
    html = replace_once(html, old_share, new_share, "share card")

start_marker = '  var installEvent = null;'
end_marker = '  var notifyBtn = one("[data-notify]");'
if 'window.LillahNative.pinShortcut' not in html:
    start = html.index(start_marker)
    end = html.index(end_marker)
    new_js = '''  var installEvent = null;
  window.addEventListener("beforeinstallprompt", function (event) {
    event.preventDefault();
    installEvent = event;
  });
  var installBtn = one("[data-install]");
  var installMsg = one("[data-install-msg]");
  if (installBtn) installBtn.addEventListener("click", function () {
    if (window.LillahNative && typeof window.LillahNative.pinShortcut === "function") {
      try { window.LillahNative.pinShortcut(); } catch (e) {}
      return;
    }
    if (installEvent) { installEvent.prompt(); installEvent = null; return; }
    if (installMsg) {
      installMsg.textContent = "افتح التطبيق من متصفح هاتفك ثم اختر «إضافة إلى الشاشة الرئيسية».";
      installMsg.hidden = false;
    }
  });

  var shareBtn = one("[data-share]");
  if (shareBtn) shareBtn.addEventListener("click", function () {
    if (window.LillahNative && typeof window.LillahNative.shareApk === "function") {
      try { window.LillahNative.shareApk(); } catch (e) {}
      return;
    }
    var link = window.location.origin + "/";
    if (navigator.share) navigator.share({ title: document.title, url: link }).catch(function () {});
  });
'''
    html = html[:start] + new_js + html[end:]

with open(MORE, "w", encoding="utf-8") as f:
    f.write(html)

# ---------- MainActivity.java ----------
with open(ACTIVITY, "r", encoding="utf-8") as f:
    java = f.read()

if "public void pinShortcut()" not in java:
    java = replace_once(
        java,
        "import android.content.BroadcastReceiver;\nimport android.content.Context;",
        "import android.content.BroadcastReceiver;\nimport android.content.ClipData;\nimport android.content.Context;",
        "import ClipData",
    )
    java = replace_once(
        java,
        "import android.content.pm.PackageManager;\nimport android.database.Cursor;",
        "import android.content.pm.PackageManager;\nimport android.content.pm.ShortcutInfo;\nimport android.content.pm.ShortcutManager;\nimport android.database.Cursor;\nimport android.graphics.drawable.Icon;",
        "import shortcuts and Icon",
    )
    java = replace_once(
        java,
        "import java.io.File;\nimport java.io.InputStreamReader;",
        "import java.io.File;\nimport java.io.FileInputStream;\nimport java.io.FileOutputStream;\nimport java.io.InputStreamReader;",
        "import streams",
    )
    java = replace_once(
        java,
        '    private static final String UPDATE_FILE_NAME = "lillah-update.apk";\n',
        '    private static final String UPDATE_FILE_NAME = "lillah-update.apk";\n'
        '    private static final String SHARE_APK_FILE_NAME = "lillah-namdi.apk";\n'
        '    private static final String SHORTCUT_ID = "lillah_home";\n',
        "constants",
    )

    methods = '''    private void pinAppShortcut() {
        try {
            if (Build.VERSION.SDK_INT < 26) {
                Toast.makeText(this, "تثبيت الاختصار غير مدعوم في هذا الإصدار", Toast.LENGTH_SHORT).show();
                return;
            }
            ShortcutManager shortcutManager = (ShortcutManager) getSystemService(Context.SHORTCUT_SERVICE);
            if (shortcutManager == null || !shortcutManager.isRequestPinShortcutSupported()) {
                Toast.makeText(this, "هذا الجهاز لا يدعم تثبيت الاختصار على الشاشة الرئيسية", Toast.LENGTH_LONG).show();
                return;
            }
            Intent launchIntent = new Intent(this, MainActivity.class);
            launchIntent.setAction(Intent.ACTION_MAIN);
            launchIntent.addCategory(Intent.CATEGORY_LAUNCHER);
            launchIntent.setFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_CLEAR_TOP);
            String label = getString(R.string.app_name);
            ShortcutInfo shortcut = new ShortcutInfo.Builder(this, SHORTCUT_ID)
                    .setShortLabel(label)
                    .setLongLabel(label)
                    .setIcon(Icon.createWithResource(this, R.mipmap.ic_launcher))
                    .setIntent(launchIntent)
                    .build();
            boolean requested = shortcutManager.requestPinShortcut(shortcut, null);
            if (!requested) {
                Toast.makeText(this, "تعذر تثبيت الاختصار على هذا الجهاز", Toast.LENGTH_LONG).show();
            }
        } catch (Exception error) {
            Toast.makeText(this, "تعذر تثبيت الاختصار على هذا الجهاز", Toast.LENGTH_LONG).show();
        }
    }

    private void shareApkFile() {
        final String apkPath = getPackageCodePath();
        final File source = apkPath == null ? null : new File(apkPath);
        if (source == null || !source.exists()) {
            Toast.makeText(this, "تعذر العثور على ملف التطبيق", Toast.LENGTH_LONG).show();
            return;
        }
        new Thread(new Runnable() {
            @Override
            public void run() {
                try {
                    File dir = new File(getExternalFilesDir(null), "share");
                    if (!dir.exists()) dir.mkdirs();
                    final File out = new File(dir, SHARE_APK_FILE_NAME);
                    if (!out.exists() || out.length() != source.length()) {
                        try (FileInputStream in = new FileInputStream(source);
                             FileOutputStream os = new FileOutputStream(out)) {
                            byte[] buffer = new byte[65536];
                            int count;
                            while ((count = in.read(buffer)) > 0) {
                                os.write(buffer, 0, count);
                            }
                            os.flush();
                        }
                    }
                    final Uri uri = FileProvider.getUriForFile(MainActivity.this, getPackageName() + ".fileprovider", out);
                    runOnUiThread(new Runnable() {
                        @Override
                        public void run() {
                            try {
                                Intent share = new Intent(Intent.ACTION_SEND);
                                share.setType("application/vnd.android.package-archive");
                                share.putExtra(Intent.EXTRA_STREAM, uri);
                                share.putExtra(Intent.EXTRA_SUBJECT, getString(R.string.app_name));
                                share.setClipData(ClipData.newRawUri(SHARE_APK_FILE_NAME, uri));
                                share.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
                                Intent chooser = Intent.createChooser(share, "مشاركة التطبيق");
                                chooser.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
                                startActivity(chooser);
                            } catch (Exception error) {
                                Toast.makeText(MainActivity.this, "تعذر مشاركة ملف التطبيق", Toast.LENGTH_LONG).show();
                            }
                        }
                    });
                } catch (Exception error) {
                    runOnUiThread(new Runnable() {
                        @Override
                        public void run() {
                            Toast.makeText(MainActivity.this, "تعذر مشاركة ملف التطبيق", Toast.LENGTH_LONG).show();
                        }
                    });
                }
            }
        }).start();
    }

'''
    java = replace_once(
        java,
        "    @Override\n    protected void onNewIntent(Intent intent) {",
        methods + "    @Override\n    protected void onNewIntent(Intent intent) {",
        "insert methods",
    )

    bridge_methods = '''
        @JavascriptInterface
        public void pinShortcut() {
            runOnUiThread(new Runnable() {
                @Override
                public void run() {
                    pinAppShortcut();
                }
            });
        }

        @JavascriptInterface
        public void shareApk() {
            runOnUiThread(new Runnable() {
                @Override
                public void run() {
                    shareApkFile();
                }
            });
        }
'''
    java = replace_once(
        java,
        '''            getSharedPreferences(REMINDER_PREFS, MODE_PRIVATE).edit().putString("reminders", json).apply();
            pushRemindersWithToken(json);
        }
    }
}
''',
        '''            getSharedPreferences(REMINDER_PREFS, MODE_PRIVATE).edit().putString("reminders", json).apply();
            pushRemindersWithToken(json);
        }
''' + bridge_methods + '''    }
}
''',
        "insert bridge methods",
    )

with open(ACTIVITY, "w", encoding="utf-8") as f:
    f.write(java)

print("patched:", MORE, ACTIVITY)
