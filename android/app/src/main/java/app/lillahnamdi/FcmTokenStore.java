package app.lillahnamdi;

import android.util.Log;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.net.URLEncoder;
import java.nio.charset.StandardCharsets;
import java.time.Instant;

public final class FcmTokenStore {
    private static final String API_KEY = "AIzaSyDhWNugKYu7u652mFaXLSRZCNWJNkSW-I8";
    private static final String PROJECT = "lillah-namdi";
    private static final String TAG = "LillahFcm";

    private FcmTokenStore() {
    }

    public static void save(String token) {
        if (token == null || token.isEmpty()) return;
        String docId = URLEncoder.encode(token, StandardCharsets.UTF_8);
        String url = "https://firestore.googleapis.com/v1/projects/" + PROJECT
                + "/databases/(default)/documents/pushTokens?documentId=" + docId
                + "&key=" + API_KEY;
        String body = "{\"fields\":{\"token\":{\"stringValue\":\"" + escape(token)
                + "\"},\"time\":{\"stringValue\":\"" + Instant.now().toString() + "\"}}}";

        for (int attempt = 0; attempt < 3; attempt++) {
            HttpURLConnection conn = null;
            try {
                conn = (HttpURLConnection) new URL(url).openConnection();
                conn.setRequestMethod("POST");
                conn.setConnectTimeout(15000);
                conn.setReadTimeout(15000);
                conn.setDoOutput(true);
                conn.setRequestProperty("Content-Type", "application/json");
                byte[] bytes = body.getBytes(StandardCharsets.UTF_8);
                conn.setFixedLengthStreamingMode(bytes.length);
                try (OutputStream os = conn.getOutputStream()) {
                    os.write(bytes);
                }
                int code = conn.getResponseCode();
                if ((code >= 200 && code < 300) || code == 409) {
                    return;
                }
                Log.w(TAG, "token save returned " + code);
            } catch (Exception error) {
                Log.w(TAG, "token save failed", error);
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

    public static void saveCity(String token, String city) {
        if (token == null || token.isEmpty() || city == null || city.isEmpty()) return;
        String docId = URLEncoder.encode(token, StandardCharsets.UTF_8);
        String url = "https://firestore.googleapis.com/v1/projects/" + PROJECT
                + "/databases/(default)/documents/pushTokens/" + docId
                + "?key=" + API_KEY
                + "&updateMask.fieldPaths=token"
                + "&updateMask.fieldPaths=time"
                + "&updateMask.fieldPaths=city";
        JSONObject body = new JSONObject();
        try {
            JSONObject fields = new JSONObject();
            fields.put("token", stringValue(token));
            fields.put("time", stringValue(Instant.now().toString()));
            fields.put("city", stringValue(city));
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
                if (code >= 200 && code < 300) return;
                Log.w(TAG, "city save returned " + code);
            } catch (Exception error) {
                Log.w(TAG, "city save failed", error);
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

    public static void saveReminders(String token, String remindersJson) {
        saveReminders(token, remindersJson, null);
    }

    public static void saveReminders(String token, String remindersJson, String city) {
        if (token == null || token.isEmpty() || remindersJson == null || remindersJson.isEmpty()) return;
        JSONObject reminders;
        try {
            reminders = new JSONObject(remindersJson);
        } catch (Exception error) {
            return;
        }
        boolean hasCity = city != null && !city.isEmpty();
        String docId = URLEncoder.encode(token, StandardCharsets.UTF_8);
        String url = "https://firestore.googleapis.com/v1/projects/" + PROJECT
                + "/databases/(default)/documents/pushTokens/" + docId
                + "?key=" + API_KEY
                + "&updateMask.fieldPaths=token"
                + "&updateMask.fieldPaths=time"
                + "&updateMask.fieldPaths=reminders"
                + "&updateMask.fieldPaths=remindersUpdatedAt"
                + (hasCity ? "&updateMask.fieldPaths=city" : "");
        JSONObject body = new JSONObject();
        try {
            JSONObject fields = new JSONObject();
            fields.put("token", stringValue(token));
            fields.put("time", stringValue(Instant.now().toString()));
            fields.put("reminders", mapValue(reminders));
            fields.put("remindersUpdatedAt", stringValue(Instant.now().toString()));
            if (hasCity) fields.put("city", stringValue(city));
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

    private static String escape(String value) {
        return value.replace("\\", "\\\\").replace("\"", "\\\"");
    }
}
