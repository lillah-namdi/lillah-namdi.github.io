import pathlib, sys

root = pathlib.Path('.')

def patch(path, pairs):
    p = root / path
    text = p.read_text(encoding='utf-8')
    for old, new in pairs:
        if old not in text:
            print('MISSING anchor in', path, '::', old.splitlines()[0][:100])
            sys.exit(1)
        if text.count(old) != 1:
            print('NON-UNIQUE anchor in', path, '::', old.splitlines()[0][:100])
            sys.exit(1)
        text = text.replace(old, new)
    p.write_text(text, encoding='utf-8')
    print('patched', path)

main_old1 = """    private static final String PREFS = "lillah_updates";
    private static final long MIN_CHECK_GAP_MS = 5000L;"""
main_new1 = """    private static final String PREFS = "lillah_updates";
    private static final String REMINDER_PREFS = "lillah_reminders";
    private static final long MIN_CHECK_GAP_MS = 5000L;"""

main_old2 = """    private void syncFcmToken() {
        try {
            FirebaseMessaging.getInstance().getToken().addOnSuccessListener(token -> {
                if (token == null || token.isEmpty()) return;
                Thread t = new Thread(() -> FcmTokenStore.save(token));
                t.start();
            });
        } catch (Exception ignored) {
        }
    }"""
main_new2 = """    private void syncFcmToken() {
        try {
            FirebaseMessaging.getInstance().getToken().addOnSuccessListener(token -> {
                if (token == null || token.isEmpty()) return;
                getSharedPreferences(REMINDER_PREFS, MODE_PRIVATE).edit().putString("token", token).apply();
                pushTokenAndReminders(token);
            });
        } catch (Exception ignored) {
        }
    }

    private void pushTokenAndReminders(final String token) {
        if (token == null || token.isEmpty()) return;
        Thread t = new Thread(() -> {
            FcmTokenStore.save(token);
            String reminders = getSharedPreferences(REMINDER_PREFS, MODE_PRIVATE).getString("reminders", "");
            if (reminders != null && !reminders.isEmpty()) {
                FcmTokenStore.saveReminders(token, reminders);
            }
        });
        t.start();
    }

    private void pushRemindersWithToken(final String remindersJson) {
        if (remindersJson == null || remindersJson.isEmpty()) return;
        String token = getSharedPreferences(REMINDER_PREFS, MODE_PRIVATE).getString("token", "");
        if (token != null && !token.isEmpty()) {
            pushTokenAndReminders(token);
            return;
        }
        try {
            FirebaseMessaging.getInstance().getToken().addOnSuccessListener(freshToken -> {
                if (freshToken == null || freshToken.isEmpty()) return;
                getSharedPreferences(REMINDER_PREFS, MODE_PRIVATE).edit().putString("token", freshToken).apply();
                pushTokenAndReminders(freshToken);
            });
        } catch (Exception ignored) {
        }
    }"""

main_old3 = """        @JavascriptInterface
        public void requestNotificationPermission() {
            runOnUiThread(new Runnable() {
                @Override
                public void run() {
                    notificationDenied = false;
                    requestNotificationPermissionIfNeeded();
                }
            });
        }
    }
}"""
main_new3 = """        @JavascriptInterface
        public void requestNotificationPermission() {
            runOnUiThread(new Runnable() {
                @Override
                public void run() {
                    notificationDenied = false;
                    requestNotificationPermissionIfNeeded();
                }
            });
        }

        @JavascriptInterface
        public String getFcmToken() {
            String token = getSharedPreferences(REMINDER_PREFS, MODE_PRIVATE).getString("token", "");
            return token == null ? "" : token;
        }

        @JavascriptInterface
        public String getReminders() {
            String reminders = getSharedPreferences(REMINDER_PREFS, MODE_PRIVATE).getString("reminders", "");
            return reminders == null ? "" : reminders;
        }

        @JavascriptInterface
        public void saveReminders(String json) {
            if (json == null || json.isEmpty()) return;
            try {
                new JSONObject(json);
            } catch (Exception error) {
                return;
            }
            getSharedPreferences(REMINDER_PREFS, MODE_PRIVATE).edit().putString("reminders", json).apply();
            pushRemindersWithToken(json);
        }
    }
}"""

patch('android/app/src/main/java/app/lillahnamdi/MainActivity.java', [
    (main_old1, main_new1),
    (main_old2, main_new2),
    (main_old3, main_new3),
])

store_imports_old = """import android.util.Log;

import java.io.OutputStream;"""
store_imports_new = """import android.util.Log;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.OutputStream;"""

store_methods_anchor = """    private static String escape(String value) {"""
store_methods_new = """    public static void saveReminders(String token, String remindersJson) {
        if (token == null || token.isEmpty() || remindersJson == null || remindersJson.isEmpty()) return;
        JSONObject reminders;
        try {
            reminders = new JSONObject(remindersJson);
        } catch (Exception error) {
            return;
        }
        String docId = URLEncoder.encode(token, StandardCharsets.UTF_8);
        String url = "https://firestore.googleapis.com/v1/projects/" + PROJECT
                + "/databases/(default)/documents/pushTokens/" + docId
                + "?key=" + API_KEY
                + "&updateMask.fieldPaths=token"
                + "&updateMask.fieldPaths=time"
                + "&updateMask.fieldPaths=reminders"
                + "&updateMask.fieldPaths=remindersUpdatedAt";
        JSONObject body = new JSONObject();
        try {
            JSONObject fields = new JSONObject();
            fields.put("token", stringValue(token));
            fields.put("time", stringValue(Instant.now().toString()));
            fields.put("reminders", mapValue(reminders));
            fields.put("remindersUpdatedAt", stringValue(Instant.now().toString()));
            body.put("fields", fields);
        } catch (Exception error) {
            return;
        }

        for (int attempt = 0; attempt < 3; attempt++) {
            HttpURLConnection conn = null;
            try {
                conn = (HttpURLConnection) new URL(url).openConnection();
                conn.setRequestMethod("PATCH");
                conn.setConnectTimeout(15000);
                conn.setReadTimeout(15000);
                conn.setDoOutput(true);
                conn.setRequestProperty("Content-Type", "application/json");
                byte[] bytes = body.toString().getBytes(StandardCharsets.UTF_8);
                conn.setFixedLengthStreamingMode(bytes.length);
                try (OutputStream os = conn.getOutputStream()) {
                    os.write(bytes);
                }
                int code = conn.getResponseCode();
                if (code >= 200 && code < 300) {
                    return;
                }
                Log.w(TAG, "reminders save returned " + code);
            } catch (Exception error) {
                Log.w(TAG, "reminders save failed", error);
            } finally {
                if (conn != null) conn.disconnect();
            }
            try {
                Thread.sleep(2000);
            } catch (InterruptedException interrupted) {
                return;
            }
        }
    }

    private static JSONObject stringValue(String value) throws Exception {
        JSONObject node = new JSONObject();
        node.put("stringValue", value == null ? "" : value);
        return node;
    }

    private static JSONObject mapValue(JSONObject object) throws Exception {
        JSONObject fields = new JSONObject();
        java.util.Iterator<String> keys = object.keys();
        while (keys.hasNext()) {
            String key = keys.next();
            fields.put(key, toFirestoreValue(object.opt(key)));
        }
        JSONObject inner = new JSONObject();
        inner.put("fields", fields);
        JSONObject wrapper = new JSONObject();
        wrapper.put("mapValue", inner);
        return wrapper;
    }

    private static JSONObject arrayValue(JSONArray array) throws Exception {
        JSONArray values = new JSONArray();
        for (int i = 0; i < array.length(); i++) {
            values.put(toFirestoreValue(array.opt(i)));
        }
        JSONObject inner = new JSONObject();
        inner.put("values", values);
        JSONObject wrapper = new JSONObject();
        wrapper.put("arrayValue", inner);
        return wrapper;
    }

    private static JSONObject toFirestoreValue(Object value) throws Exception {
        if (value == null || value == JSONObject.NULL) {
            JSONObject node = new JSONObject();
            node.put("nullValue", JSONObject.NULL);
            return node;
        }
        if (value instanceof Boolean) {
            JSONObject node = new JSONObject();
            node.put("booleanValue", (Boolean) value);
            return node;
        }
        if (value instanceof Integer || value instanceof Long || value instanceof Short || value instanceof Byte) {
            JSONObject node = new JSONObject();
            node.put("integerValue", String.valueOf(((Number) value).longValue()));
            return node;
        }
        if (value instanceof Number) {
            JSONObject node = new JSONObject();
            node.put("doubleValue", ((Number) value).doubleValue());
            return node;
        }
        if (value instanceof JSONObject) {
            return mapValue((JSONObject) value);
        }
        if (value instanceof JSONArray) {
            return arrayValue((JSONArray) value);
        }
        JSONObject node = new JSONObject();
        node.put("stringValue", String.valueOf(value));
        return node;
    }

    private static String escape(String value) {"""

patch('android/app/src/main/java/app/lillahnamdi/FcmTokenStore.java', [
    (store_imports_old, store_imports_new),
    (store_methods_anchor, store_methods_new),
])

assets_old = """const fcmStub = path.join(dest, "fcm-client.js");
if (fs.existsSync(fcmStub)) {
  fs.writeFileSync(fcmStub, "/* Native app: notifications are handled by the Android service. */\\n", "utf8");
}"""
assets_new = """const fcmStub = path.join(dest, "fcm-client.js");
if (fs.existsSync(fcmStub)) {
  const nativeFcm = path.join(repo, "android/tools/native-fcm-shim.js");
  if (fs.existsSync(nativeFcm)) {
    fs.copyFileSync(nativeFcm, fcmStub);
    console.log("replaced assets/www/fcm-client.js with native reminder shim");
  } else {
    fs.writeFileSync(fcmStub, "/* Native app: notifications are handled by the Android service. */\\n", "utf8");
  }
}"""

patch('android/tools/prepare-assets.mjs', [(assets_old, assets_new)])

shim = pathlib.Path('android/tools/native-fcm-shim.js').read_text(encoding='utf-8')
print('native shim ready', len(shim))

apk_old = """          unzip -l "$APK" | grep -q "assets/www/prayer/index.html"
          ls -lh "$APK\""""
apk_new = """          unzip -l "$APK" | grep -q "assets/www/prayer/index.html"
          unzip -l "$APK" | grep -q "assets/www/more/index.html"
          unzip -p "$APK" assets/www/fcm-client.js | grep -q "window.LillahReminders"
          unzip -p "$APK" assets/www/more/index.html | grep -q "data-rem-toggle"
          unzip -p "$APK" assets/www/fcm-client.js | grep -q "saveReminders"
          ls -lh "$APK\""""

patch('.github/workflows/build-apk.yml', [(apk_old, apk_new)])
print('all patches applied')
