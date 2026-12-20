package app.lillahnamdi;

import android.util.Log;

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

    private static String escape(String value) {
        return value.replace("\\", "\\\\").replace("\"", "\\\"");
    }
}
