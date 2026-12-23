package app.lillahnamdi;

import android.Manifest;
import android.annotation.SuppressLint;
import android.app.Activity;
import android.app.AlertDialog;
import android.app.DownloadManager;
import android.content.BroadcastReceiver;
import android.content.ClipData;
import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.content.SharedPreferences;
import android.content.pm.PackageManager;
import android.content.pm.ShortcutInfo;
import android.content.pm.ShortcutManager;
import android.database.Cursor;
import android.graphics.drawable.Icon;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Environment;
import android.provider.Settings;
import android.view.Window;
import android.webkit.GeolocationPermissions;
import android.webkit.JavascriptInterface;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.Toast;

import androidx.core.app.ActivityCompat;
import androidx.core.content.ContextCompat;
import androidx.core.content.FileProvider;

import com.google.firebase.messaging.FirebaseMessaging;

import org.json.JSONObject;

import java.io.BufferedReader;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.InputStreamReader;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.ArrayList;
import java.util.Locale;
import java.util.zip.ZipEntry;
import java.util.zip.ZipFile;

public class MainActivity extends Activity {
    private static final String BASE = "file:///android_asset/www/";
    private static final String START_URL = BASE + "index.html";
    private static final int REQ_NOTIFICATIONS = 11;
    private static final int REQ_LOCATION = 12;

    private static final String[] UPDATE_URLS = new String[]{
            "https://lillah-namdi.web.app/version.json",
            "https://cdn.jsdelivr.net/gh/lillah-namdi/lillah-namdi.github.io@main/version.json",
            "https://lillah-namdi.github.io/version.json"
    };
    private static final String DEFAULT_APK_URL = "https://lillah-namdi.github.io/downloads/lillah-namdi.apk";
    private static final String[] FALLBACK_APK_URLS = new String[]{
            "https://lillah-namdi.github.io/downloads/lillah-namdi.apk",
            "https://raw.githubusercontent.com/lillah-namdi/lillah-namdi.github.io/main/downloads/lillah-namdi.apk",
            "https://lillah-namdi.web.app/downloads/lillah-namdi.apk"
    };
    private static final String PREFS = "lillah_updates";
    private static final String KEY_DOWNLOAD_ID = "downloadId";
    private static final String KEY_PENDING_PERMISSION = "pendingInstallPermission";
    private static final String KEY_REMOTE_APK_URL = "remoteApkUrl";
    private static final String KEY_REMOTE_VERSION_NAME = "remoteVersionName";
    private static final String KEY_REMOTE_APK_URLS = "remoteApkUrls";
    private static final String KEY_REMOTE_SHA256 = "remoteSha256";
    private static final String KEY_REMOTE_SIZE = "remoteSize";
    private static final String REMINDER_PREFS = "lillah_reminders";
    private static final String SCROLL_PREFS = "lillah_scroll";
    private static final long MIN_CHECK_GAP_MS = 5000L;
    private static final String UPDATE_FILE_NAME = "lillah-update.apk";
    private static final String SHARE_APK_FILE_NAME = "lillah-namdi.apk";
    private static final String SHORTCUT_ID = "lillah_home";
    private static final String PERMISSION_PROMPTS_PREFS = "lillah_permission_prompts";
    private static final String KEY_PROMPTED_BATTERY = "batteryAsked";
    private static final String KEY_PROMPTED_EXACT = "exactAlarmAsked";

    private WebView webView;
    private GeolocationPermissions.Callback pendingGeoCallback;
    private String pendingGeoOrigin;
    private boolean recovering = false;
    private boolean notificationDenied = false;
    private boolean permissionPromptShowing = false;
    private boolean lastExactAlarmAllowed = true;
    private boolean lastIgnoringBattery = true;

    private DownloadManager downloadManager;
    private BroadcastReceiver downloadReceiver;
    private long pendingDownloadId = -1;
    private boolean pendingInstallPermission = false;
    private String remoteApkUrl = DEFAULT_APK_URL;
    private String[] remoteApkUrls = FALLBACK_APK_URLS;
    private int apkUrlIndex = 0;
    private String remoteVersionName = "";
    private String remoteSha256 = "";
    private long remoteSize = 0;
    private boolean updateDialogShowing = false;
    private boolean updateCheckRunning = false;
    private boolean updateSnoozed = false;
    private long lastUpdateAttempt = 0;

    @SuppressLint("SetJavaScriptEnabled")
    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);

        updateSnoozed = false;

        Window window = getWindow();
        window.setStatusBarColor(0xFF0F4A37);
        window.setNavigationBarColor(0xFF0A3227);

        webView = new WebView(this);
        webView.setBackgroundColor(0xFF0F4A37);
        setContentView(webView);

        WebSettings settings = webView.getSettings();
        settings.setJavaScriptEnabled(true);
        settings.setDomStorageEnabled(true);
        settings.setDatabaseEnabled(true);
        settings.setAllowFileAccess(true);
        settings.setAllowContentAccess(true);
        settings.setGeolocationEnabled(true);
        settings.setJavaScriptCanOpenWindowsAutomatically(false);
        settings.setMediaPlaybackRequiresUserGesture(false);
        settings.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
        settings.setCacheMode(WebSettings.LOAD_DEFAULT);
        settings.setLoadWithOverviewMode(true);
        settings.setUseWideViewPort(true);

        webView.addJavascriptInterface(new NativeBridge(), "LillahNative");

        webView.setWebViewClient(new WebViewClient() {
            @Override
            public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
                Uri uri = request.getUrl();
                String scheme = uri.getScheme() == null ? "" : uri.getScheme();
                if ("file".equals(scheme)) return false;
                try {
                    startActivity(new Intent(Intent.ACTION_VIEW, uri));
                } catch (Exception ignored) {
                }
                return true;
            }

            @Override
            public void onReceivedError(WebView view, WebResourceRequest request, WebResourceError error) {
                if (request.isForMainFrame() && !recovering) {
                    String failed = request.getUrl() == null ? "" : request.getUrl().toString();
                    if (!failed.equals(START_URL)) {
                        recovering = true;
                        view.post(new Runnable() {
                            @Override
                            public void run() {
                                view.loadUrl(START_URL);
                            }
                        });
                    }
                }
            }

            @Override
            public void onPageFinished(WebView view, String url) {
                recovering = false;
            }
        });

        webView.setWebChromeClient(new WebChromeClient() {
            @Override
            public void onGeolocationPermissionsShowPrompt(String origin, GeolocationPermissions.Callback callback) {
                if (hasLocationPermission()) {
                    callback.invoke(origin, true, false);
                } else {
                    pendingGeoCallback = callback;
                    pendingGeoOrigin = origin;
                    ActivityCompat.requestPermissions(MainActivity.this,
                            new String[]{Manifest.permission.ACCESS_FINE_LOCATION, Manifest.permission.ACCESS_COARSE_LOCATION},
                            REQ_LOCATION);
                }
            }
        });

        webView.post(new Runnable() {
            @Override
            public void run() {
                requestNotificationPermissionIfNeeded();
            }
        });
        syncFcmToken();
        LocalReminderScheduler.rescheduleAsync(this);
        lastExactAlarmAllowed = LocalReminderScheduler.canScheduleExactAlarms(this);
        lastIgnoringBattery = LocalReminderScheduler.isIgnoringBatteryOptimizations(this);
        LocalReminderScheduler.ensurePeriodicJob(this);

        setupUpdater();

        webView.loadUrl(urlForRoute(getIntent() == null ? null : getIntent().getStringExtra("route")));
    }

    private void setupUpdater() {
        downloadManager = (DownloadManager) getSystemService(Context.DOWNLOAD_SERVICE);
        SharedPreferences prefs = getSharedPreferences(PREFS, MODE_PRIVATE);
        pendingDownloadId = prefs.getLong(KEY_DOWNLOAD_ID, -1);
        pendingInstallPermission = prefs.getBoolean(KEY_PENDING_PERMISSION, false);
        String savedUrl = prefs.getString(KEY_REMOTE_APK_URL, DEFAULT_APK_URL);
        remoteApkUrl = (savedUrl == null || savedUrl.trim().isEmpty()) ? DEFAULT_APK_URL : savedUrl.trim();
        String savedVersion = prefs.getString(KEY_REMOTE_VERSION_NAME, "");
        remoteVersionName = savedVersion == null ? "" : savedVersion;
        String savedSha = prefs.getString(KEY_REMOTE_SHA256, "");
        remoteSha256 = savedSha == null ? "" : savedSha.trim().toLowerCase(Locale.US);
        remoteSize = prefs.getLong(KEY_REMOTE_SIZE, 0);
        String savedUrls = prefs.getString(KEY_REMOTE_APK_URLS, "");
        ArrayList<String> list = new ArrayList<>();
        list.add(remoteApkUrl);
        if (savedUrls != null && !savedUrls.isEmpty()) {
            for (String entry : savedUrls.split("\n")) {
                String candidate = entry == null ? "" : entry.trim();
                if (!candidate.isEmpty() && !list.contains(candidate)) list.add(candidate);
            }
        }
        for (String fallback : FALLBACK_APK_URLS) {
            if (!list.contains(fallback)) list.add(fallback);
        }
        remoteApkUrls = list.toArray(new String[0]);
        apkUrlIndex = 0;
        remoteApkUrl = remoteApkUrls[0];

        downloadReceiver = new BroadcastReceiver() {
            @Override
            public void onReceive(Context context, Intent intent) {
                long id = intent.getLongExtra(DownloadManager.EXTRA_DOWNLOAD_ID, -1);
                if (id != -1 && id == pendingDownloadId) {
                    handleDownloadFinished(id);
                }
            }
        };
        IntentFilter filter = new IntentFilter(DownloadManager.ACTION_DOWNLOAD_COMPLETE);
        if (Build.VERSION.SDK_INT >= 33) {
            registerReceiver(downloadReceiver, filter, Context.RECEIVER_EXPORTED);
        } else {
            registerReceiver(downloadReceiver, filter);
        }
    }

    private void persistUpdateState() {
        StringBuilder urls = new StringBuilder();
        for (int i = 0; i < remoteApkUrls.length; i++) {
            if (i > 0) urls.append('\n');
            urls.append(remoteApkUrls[i]);
        }
        getSharedPreferences(PREFS, MODE_PRIVATE).edit()
                .putBoolean(KEY_PENDING_PERMISSION, pendingInstallPermission)
                .putString(KEY_REMOTE_APK_URL, remoteApkUrl)
                .putString(KEY_REMOTE_VERSION_NAME, remoteVersionName)
                .putString(KEY_REMOTE_APK_URLS, urls.toString())
                .putString(KEY_REMOTE_SHA256, remoteSha256)
                .putLong(KEY_REMOTE_SIZE, remoteSize)
                .commit();
    }

    @Override
    protected void onResume() {
        super.onResume();
        if (pendingInstallPermission && canInstallPackages()) {
            pendingInstallPermission = false;
            persistUpdateState();
            startUpdateDownload();
        }
        if (pendingDownloadId != -1) {
            checkPendingDownload();
        }
        boolean exactNow = LocalReminderScheduler.canScheduleExactAlarms(this);
        boolean batteryNow = LocalReminderScheduler.isIgnoringBatteryOptimizations(this);
        if (exactNow != lastExactAlarmAllowed || batteryNow != lastIgnoringBattery) {
            lastExactAlarmAllowed = exactNow;
            lastIgnoringBattery = batteryNow;
            LocalReminderScheduler.rescheduleAsync(this);
        }
        LocalReminderScheduler.rescheduleIfStaleAsync(this);
        maybeShowReliabilityPrompts();
        checkForUpdateIfDue();
    }

    @Override
    protected void onDestroy() {
        if (downloadReceiver != null) {
            try {
                unregisterReceiver(downloadReceiver);
            } catch (Exception ignored) {
            }
            downloadReceiver = null;
        }
        super.onDestroy();
    }

    private long currentVersionCode() {
        try {
            if (Build.VERSION.SDK_INT >= 28) {
                return getPackageManager().getPackageInfo(getPackageName(), 0).getLongVersionCode();
            }
            return getPackageManager().getPackageInfo(getPackageName(), 0).versionCode;
        } catch (Exception error) {
            return 0;
        }
    }

    private void checkForUpdateIfDue() {
        if (updateCheckRunning || updateDialogShowing || updateSnoozed || pendingDownloadId != -1) return;
        long now = System.currentTimeMillis();
        if (now - lastUpdateAttempt < MIN_CHECK_GAP_MS) return;
        lastUpdateAttempt = now;
        updateCheckRunning = true;
        new Thread(new Runnable() {
            @Override
            public void run() {
                try {
                    checkForUpdate();
                } finally {
                    updateCheckRunning = false;
                }
            }
        }).start();
    }

    private JSONObject fetchVersionJson(String updateUrl) {
        HttpURLConnection conn = null;
        try {
            URL url = new URL(updateUrl + "?t=" + System.currentTimeMillis());
            conn = (HttpURLConnection) url.openConnection();
            conn.setConnectTimeout(8000);
            conn.setReadTimeout(8000);
            conn.setUseCaches(false);
            conn.setRequestProperty("Cache-Control", "no-cache");
            conn.setRequestProperty("Accept", "application/json");
            int code = conn.getResponseCode();
            if (code != 200) return null;
            StringBuilder body = new StringBuilder();
            try (BufferedReader reader = new BufferedReader(new InputStreamReader(conn.getInputStream(), StandardCharsets.UTF_8))) {
                String line;
                while ((line = reader.readLine()) != null) body.append(line);
            }
            return new JSONObject(body.toString());
        } catch (Exception ignored) {
            return null;
        } finally {
            if (conn != null) conn.disconnect();
        }
    }

    private void checkForUpdate() {
        JSONObject json = null;
        for (String updateUrl : UPDATE_URLS) {
            json = fetchVersionJson(updateUrl);
            if (json != null) break;
        }
        if (json == null) return;
        try {
            int remoteCode = json.optInt("versionCode", 0);
            if (remoteCode <= currentVersionCode()) return;
            String apkUrl = json.optString("apkUrl", DEFAULT_APK_URL);
            if (apkUrl == null || apkUrl.isEmpty()) apkUrl = DEFAULT_APK_URL;
            final String finalUrl = apkUrl;
            final String versionName = json.optString("versionName", String.valueOf(remoteCode));
            final String sha256 = json.optString("sha256", "");
            final long size = json.optLong("size", 0);
            runOnUiThread(new Runnable() {
                @Override
                public void run() {
                    if (!updateSnoozed) showUpdateDialog(versionName, finalUrl, sha256, size);
                }
            });
        } catch (Exception ignored) {
        }
    }

    private void setApkUrls(String primary) {
        ArrayList<String> list = new ArrayList<>();
        if (primary != null && !primary.trim().isEmpty()) list.add(primary.trim());
        for (String fallback : FALLBACK_APK_URLS) {
            if (!list.contains(fallback)) list.add(fallback);
        }
        remoteApkUrls = list.toArray(new String[0]);
        apkUrlIndex = 0;
        remoteApkUrl = remoteApkUrls[0];
        persistUpdateState();
    }

    private void showUpdateDialog(String versionName, String apkUrl, String sha256, long size) {
        if (isFinishing() || isDestroyed() || updateDialogShowing) return;
        remoteVersionName = versionName;
        remoteSha256 = sha256 == null ? "" : sha256.trim().toLowerCase(Locale.US);
        remoteSize = size;
        setApkUrls(apkUrl);
        updateDialogShowing = true;
        new AlertDialog.Builder(this)
                .setTitle("يوجد تحديث جديد")
                .setMessage("الإصدار " + versionName + " متاح الآن.\nاضغط «تحديث الآن» لتنزيله وتثبيته فوق النسخة الحالية دون مسح بياناتك.")
                .setPositiveButton("تحديث الآن", (dialog, which) -> beginUpdate())
                .setNegativeButton("لاحقًا", (dialog, which) -> updateSnoozed = true)
                .setOnDismissListener(dialog -> updateDialogShowing = false)
                .setCancelable(true)
                .show();
    }

    private boolean canInstallPackages() {
        if (Build.VERSION.SDK_INT >= 26) {
            return getPackageManager().canRequestPackageInstalls();
        }
        return true;
    }

    private void beginUpdate() {
        if (!canInstallPackages()) {
            pendingInstallPermission = true;
            persistUpdateState();
            Toast.makeText(this, "اسمح للتطبيق بتثبيت التحديثات ثم ارجع للتطبيق", Toast.LENGTH_LONG).show();
            boolean opened = false;
            try {
                Intent intent = new Intent(Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES, Uri.parse("package:" + getPackageName()));
                startActivity(intent);
                opened = true;
            } catch (Exception error) {
                try {
                    startActivity(new Intent(Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES));
                    opened = true;
                } catch (Exception ignored) {
                }
            }
            if (!opened) {
                pendingInstallPermission = false;
                persistUpdateState();
                Toast.makeText(this, "تعذر فتح إعدادات السماح بالتثبيت", Toast.LENGTH_LONG).show();
            }
            return;
        }
        pendingInstallPermission = false;
        persistUpdateState();
        startUpdateDownload();
    }

    private void retryUpdateDownload() {
        if (apkUrlIndex + 1 < remoteApkUrls.length) {
            apkUrlIndex += 1;
            remoteApkUrl = remoteApkUrls[apkUrlIndex];
            persistUpdateState();
            Toast.makeText(this, "جارٍ تجربة رابط آخر للتحديث…", Toast.LENGTH_SHORT).show();
            startUpdateDownload();
        } else {
            Toast.makeText(this, "تعذر تنزيل التحديث، حاول مرة أخرى", Toast.LENGTH_LONG).show();
        }
    }

    private void startUpdateDownload() {
        try {
            if (downloadManager == null) {
                downloadManager = (DownloadManager) getSystemService(Context.DOWNLOAD_SERVICE);
            }
            if (downloadManager == null) {
                Toast.makeText(this, "تعذر بدء تنزيل التحديث", Toast.LENGTH_LONG).show();
                return;
            }
            if (remoteApkUrl == null || remoteApkUrl.trim().isEmpty()) {
                remoteApkUrl = DEFAULT_APK_URL;
                remoteApkUrls = FALLBACK_APK_URLS;
                apkUrlIndex = 0;
            }
            persistUpdateState();
            File dir = getExternalFilesDir(Environment.DIRECTORY_DOWNLOADS);
            if (dir != null) {
                File old = new File(dir, UPDATE_FILE_NAME);
                if (old.exists()) old.delete();
            }
            DownloadManager.Request request = new DownloadManager.Request(Uri.parse(remoteApkUrl));
            request.setTitle("تحديث لِله نمضي");
            request.setDescription("جارٍ تنزيل التحديث " + remoteVersionName);
            request.setMimeType("application/vnd.android.package-archive");
            request.setNotificationVisibility(DownloadManager.Request.VISIBILITY_VISIBLE_NOTIFY_COMPLETED);
            request.setDestinationInExternalFilesDir(this, Environment.DIRECTORY_DOWNLOADS, UPDATE_FILE_NAME);
            long id = downloadManager.enqueue(request);
            if (id == -1) {
                Toast.makeText(this, "تعذر بدء تنزيل التحديث", Toast.LENGTH_LONG).show();
                return;
            }
            setPendingDownloadId(id);
            Toast.makeText(this, "بدأ تنزيل التحديث…", Toast.LENGTH_SHORT).show();
        } catch (Exception error) {
            Toast.makeText(this, "تعذر بدء تنزيل التحديث", Toast.LENGTH_LONG).show();
        }
    }

    private void setPendingDownloadId(long id) {
        pendingDownloadId = id;
        getSharedPreferences(PREFS, MODE_PRIVATE).edit().putLong(KEY_DOWNLOAD_ID, id).commit();
    }

    private void checkPendingDownload() {
        DownloadManager.Query query = new DownloadManager.Query().setFilterById(pendingDownloadId);
        Cursor cursor = null;
        try {
            cursor = downloadManager.query(query);
            if (cursor == null || !cursor.moveToFirst()) {
                setPendingDownloadId(-1);
                return;
            }
            int status = cursor.getInt(cursor.getColumnIndexOrThrow(DownloadManager.COLUMN_STATUS));
            if (status == DownloadManager.STATUS_SUCCESSFUL) {
                setPendingDownloadId(-1);
                installDownloadedApk();
            } else if (status == DownloadManager.STATUS_FAILED) {
                setPendingDownloadId(-1);
                retryUpdateDownload();
            }
        } catch (Exception ignored) {
        } finally {
            if (cursor != null) cursor.close();
        }
    }

    private void handleDownloadFinished(long id) {
        DownloadManager.Query query = new DownloadManager.Query().setFilterById(id);
        Cursor cursor = null;
        try {
            cursor = downloadManager.query(query);
            if (cursor != null && cursor.moveToFirst()) {
                int status = cursor.getInt(cursor.getColumnIndexOrThrow(DownloadManager.COLUMN_STATUS));
                if (status == DownloadManager.STATUS_SUCCESSFUL) {
                    setPendingDownloadId(-1);
                    installDownloadedApk();
                } else if (status == DownloadManager.STATUS_FAILED) {
                    setPendingDownloadId(-1);
                    retryUpdateDownload();
                }
            }
        } catch (Exception ignored) {
        } finally {
            if (cursor != null) cursor.close();
        }
    }

    private boolean isDownloadedApkValid(File file) {
        if (file == null || !file.exists() || file.length() < 1024) return false;
        if (remoteSize > 0 && file.length() != remoteSize) return false;
        try (FileInputStream in = new FileInputStream(file)) {
            byte[] head = new byte[4];
            if (in.read(head) != 4 || head[0] != 'P' || head[1] != 'K') return false;
        } catch (Exception error) {
            return false;
        }
        if (remoteSha256 != null && !remoteSha256.isEmpty()) {
            try {
                MessageDigest md = MessageDigest.getInstance("SHA-256");
                try (FileInputStream in = new FileInputStream(file)) {
                    byte[] buffer = new byte[65536];
                    int count;
                    while ((count = in.read(buffer)) > 0) md.update(buffer, 0, count);
                }
                StringBuilder hex = new StringBuilder();
                for (byte b : md.digest()) hex.append(String.format("%02x", b & 0xff));
                if (!hex.toString().equalsIgnoreCase(remoteSha256)) return false;
            } catch (Exception error) {
                return false;
            }
        }
        try (ZipFile zip = new ZipFile(file)) {
            ZipEntry manifest = zip.getEntry("AndroidManifest.xml");
            if (manifest == null) return false;
        } catch (Exception error) {
            return false;
        }
        return true;
    }

    private void installDownloadedApk() {
        final File dir = getExternalFilesDir(Environment.DIRECTORY_DOWNLOADS);
        final File file = dir == null ? null : new File(dir, UPDATE_FILE_NAME);
        if (file == null || !file.exists()) {
            Toast.makeText(this, "تعذر العثور على ملف التحديث، حاول مرة أخرى", Toast.LENGTH_LONG).show();
            return;
        }
        new Thread(new Runnable() {
            @Override
            public void run() {
                final boolean valid = isDownloadedApkValid(file);
                runOnUiThread(new Runnable() {
                    @Override
                    public void run() {
                        if (!valid) {
                            if (file.exists()) file.delete();
                            retryUpdateDownload();
                            return;
                        }
                        try {
                            Uri uri = FileProvider.getUriForFile(MainActivity.this, getPackageName() + ".fileprovider", file);
                            Intent intent = new Intent(Intent.ACTION_VIEW);
                            intent.setDataAndType(uri, "application/vnd.android.package-archive");
                            intent.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION | Intent.FLAG_ACTIVITY_NEW_TASK);
                            startActivity(intent);
                        } catch (Exception error) {
                            Toast.makeText(MainActivity.this, "تعذر فتح مثبّت التحديث", Toast.LENGTH_SHORT).show();
                        }
                    }
                });
            }
        }).start();
    }

    private void pinAppShortcut() {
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

    @Override
    protected void onNewIntent(Intent intent) {
        super.onNewIntent(intent);
        setIntent(intent);
        if (webView != null && intent != null) {
            String route = intent.getStringExtra("route");
            if (route != null && !route.isEmpty()) {
                webView.loadUrl(urlForRoute(route));
            }
        }
    }

    private String urlForRoute(String route) {
        if (route == null || route.isEmpty() || route.equals("/")) return START_URL;
        String r = route.startsWith("/") ? route.substring(1) : route;
        String suffix = "";
        int cut = -1;
        int q = r.indexOf('?');
        int h = r.indexOf('#');
        if (q >= 0) cut = q;
        if (h >= 0 && (cut < 0 || h < cut)) cut = h;
        if (cut >= 0) {
            suffix = r.substring(cut);
            r = r.substring(0, cut);
        }
        if (r.isEmpty()) return START_URL + suffix;
        while (r.endsWith("/")) r = r.substring(0, r.length() - 1);
        if (!r.contains(".")) r = r + "/index.html";
        return BASE + r + suffix;
    }

    private boolean hasLocationPermission() {
        return ContextCompat.checkSelfPermission(this, Manifest.permission.ACCESS_FINE_LOCATION) == PackageManager.PERMISSION_GRANTED
                || ContextCompat.checkSelfPermission(this, Manifest.permission.ACCESS_COARSE_LOCATION) == PackageManager.PERMISSION_GRANTED;
    }

    private void requestNotificationPermissionIfNeeded() {
        if (Build.VERSION.SDK_INT >= 33
                && ContextCompat.checkSelfPermission(this, Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED) {
            ActivityCompat.requestPermissions(this, new String[]{Manifest.permission.POST_NOTIFICATIONS}, REQ_NOTIFICATIONS);
        }
    }

    @Override
    public void onRequestPermissionsResult(int requestCode, String[] permissions, int[] grantResults) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults);
        if (requestCode == REQ_LOCATION && pendingGeoCallback != null) {
            boolean granted = grantResults.length > 0 && grantResults[0] == PackageManager.PERMISSION_GRANTED;
            pendingGeoCallback.invoke(pendingGeoOrigin, granted, false);
            pendingGeoCallback = null;
            pendingGeoOrigin = null;
        } else if (requestCode == REQ_NOTIFICATIONS) {
            boolean granted = grantResults.length > 0 && grantResults[0] == PackageManager.PERMISSION_GRANTED;
            notificationDenied = !granted;
            if (granted) {
                LocalReminderScheduler.rescheduleAsync(this);
                maybeShowReliabilityPrompts();
            }
        }
    }

    private boolean hasNotificationPermission() {
        return Build.VERSION.SDK_INT < 33
                || ContextCompat.checkSelfPermission(this, Manifest.permission.POST_NOTIFICATIONS) == PackageManager.PERMISSION_GRANTED;
    }

    private void maybeShowReliabilityPrompts() {
        if (isFinishing() || isDestroyed() || permissionPromptShowing) return;
        if (!hasNotificationPermission()) return;
        SharedPreferences prefs = getSharedPreferences(PERMISSION_PROMPTS_PREFS, MODE_PRIVATE);
        if (!LocalReminderScheduler.isIgnoringBatteryOptimizations(this)
                && !prefs.getBoolean(KEY_PROMPTED_BATTERY, false)) {
            prefs.edit().putBoolean(KEY_PROMPTED_BATTERY, true).apply();
            permissionPromptShowing = true;
            new AlertDialog.Builder(this)
                    .setTitle("الإشعارات في وقتها")
                    .setMessage("عشان توصلك إشعارات الأذكار والصلوات في وقتها والتطبيق مسكّر، اسمح للتطبيق يشتغل في الخلفية بدون توفير البطارية.")
                    .setPositiveButton("فتح الإعدادات", (dialog, which) -> {
                        permissionPromptShowing = false;
                        openBatterySettings();
                    })
                    .setNegativeButton("لاحقًا", (dialog, which) -> permissionPromptShowing = false)
                    .setOnCancelListener(dialog -> permissionPromptShowing = false)
                    .show();
            return;
        }
        maybeShowExactAlarmPrompt();
    }

    private void maybeShowExactAlarmPrompt() {
        if (isFinishing() || isDestroyed() || permissionPromptShowing) return;
        if (Build.VERSION.SDK_INT < 31) return;
        if (LocalReminderScheduler.canScheduleExactAlarms(this)) return;
        SharedPreferences prefs = getSharedPreferences(PERMISSION_PROMPTS_PREFS, MODE_PRIVATE);
        if (prefs.getBoolean(KEY_PROMPTED_EXACT, false)) return;
        prefs.edit().putBoolean(KEY_PROMPTED_EXACT, true).apply();
        permissionPromptShowing = true;
        new AlertDialog.Builder(this)
                .setTitle("التنبيه في وقته")
                .setMessage("عشان يجيك التنبيه في وقته بالضبط، اسمح للتطبيق بالمنبهات الدقيقة.")
                .setPositiveButton("فتح الإعدادات", (dialog, which) -> {
                    permissionPromptShowing = false;
                    openExactAlarmSettings();
                })
                .setNegativeButton("لاحقًا", (dialog, which) -> permissionPromptShowing = false)
                .setOnCancelListener(dialog -> permissionPromptShowing = false)
                .show();
    }

    private void openBatterySettings() {
        try {
            Intent intent = new Intent(Settings.ACTION_REQUEST_IGNORE_BATTERY_OPTIMIZATIONS);
            intent.setData(Uri.parse("package:" + getPackageName()));
            startActivity(intent);
        } catch (Exception error) {
            try {
                startActivity(new Intent(Settings.ACTION_IGNORE_BATTERY_OPTIMIZATION_SETTINGS));
            } catch (Exception ignored) {
            }
        }
    }

    private void openExactAlarmSettings() {
        try {
            Intent intent = new Intent(Settings.ACTION_REQUEST_SCHEDULE_EXACT_ALARM);
            intent.setData(Uri.parse("package:" + getPackageName()));
            startActivity(intent);
        } catch (Exception error) {
            try {
                startActivity(new Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS,
                        Uri.parse("package:" + getPackageName())));
            } catch (Exception ignored) {
            }
        }
    }

    @Override
    public void onBackPressed() {
        if (webView != null && webView.canGoBack()) {
            webView.goBack();
        } else {
            super.onBackPressed();
        }
    }

    private void syncFcmToken() {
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
            String city = getSharedPreferences(REMINDER_PREFS, MODE_PRIVATE).getString("city", "");
            if (city != null && !city.isEmpty()) {
                FcmTokenStore.saveCity(token, city);
            }
            String reminders = getSharedPreferences(REMINDER_PREFS, MODE_PRIVATE).getString("reminders", "");
            if (reminders != null && !reminders.isEmpty()) {
                FcmTokenStore.saveReminders(token, reminders, city);
            }
        });
        t.start();
    }

    private void pushCityWithToken(final String city) {
        if (city == null || city.isEmpty()) return;
        String token = getSharedPreferences(REMINDER_PREFS, MODE_PRIVATE).getString("token", "");
        if (token != null && !token.isEmpty()) {
            Thread t = new Thread(() -> FcmTokenStore.saveCity(token, city));
            t.start();
            return;
        }
        try {
            FirebaseMessaging.getInstance().getToken().addOnSuccessListener(freshToken -> {
                if (freshToken == null || freshToken.isEmpty()) return;
                getSharedPreferences(REMINDER_PREFS, MODE_PRIVATE).edit().putString("token", freshToken).apply();
                Thread t = new Thread(() -> FcmTokenStore.saveCity(freshToken, city));
                t.start();
            });
        } catch (Exception ignored) {
        }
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
    }

    public class NativeBridge {
        @JavascriptInterface
        public String notificationPermission() {
            if (Build.VERSION.SDK_INT >= 33) {
                if (ContextCompat.checkSelfPermission(MainActivity.this, Manifest.permission.POST_NOTIFICATIONS) == PackageManager.PERMISSION_GRANTED) {
                    return "granted";
                }
                return notificationDenied ? "denied" : "default";
            }
            return "granted";
        }

        @JavascriptInterface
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
        public String getCity() {
            String city = getSharedPreferences(REMINDER_PREFS, MODE_PRIVATE).getString("city", "");
            return city == null ? "" : city;
        }

        @JavascriptInterface
        public void saveCity(String city) {
            if (city == null) return;
            final String clean = city.trim().toLowerCase();
            if (clean.isEmpty() || clean.length() > 40 || !clean.matches("[a-z0-9_-]+")) return;
            getSharedPreferences(REMINDER_PREFS, MODE_PRIVATE).edit().putString("city", clean).apply();
            LocalReminderScheduler.rescheduleAsync(MainActivity.this);
            pushCityWithToken(clean);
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
            LocalReminderScheduler.rescheduleAsync(MainActivity.this);
            pushRemindersWithToken(json);
        }

        @JavascriptInterface
        public String getScroll(String key) {
            if (key == null || key.isEmpty() || key.length() > 400) return "";
            try {
                String v = getSharedPreferences(SCROLL_PREFS, MODE_PRIVATE).getString(key, "");
                return v == null ? "" : v;
            } catch (Exception error) {
                return "";
            }
        }

        @JavascriptInterface
        public void setScroll(String key, String y) {
            if (key == null || key.isEmpty() || key.length() > 400) return;
            try {
                int value = Integer.parseInt(String.valueOf(y == null ? "0" : y).trim());
                if (value < 0) value = 0;
                getSharedPreferences(SCROLL_PREFS, MODE_PRIVATE).edit().putString(key, String.valueOf(value)).apply();
            } catch (Exception error) {
            }
        }

        @JavascriptInterface
        public void savePrayerCache(String city, String json) {
            if (city == null || json == null || json.isEmpty()) return;
            final String clean = city.trim().toLowerCase();
            if (clean.isEmpty() || clean.length() > 40 || !clean.matches("[a-z0-9_-]+")) return;
            try {
                JSONObject obj = new JSONObject(json);
                if (!obj.has("entries")) return;
            } catch (Exception error) {
                return;
            }
            getSharedPreferences("lillah_prayer_cache", MODE_PRIVATE).edit().putString("cache_" + clean, json).apply();
            LocalReminderScheduler.rescheduleAsync(MainActivity.this);
        }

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
    }
}
