(function () {
  "use strict";
  var FIREBASE_CONFIG = {
    apiKey: "AIzaSyDhWNugKYu7u652mFaXLSRZCNWJNkSW-I8",
    authDomain: "lillah-namdi.firebaseapp.com",
    projectId: "lillah-namdi",
    storageBucket: "lillah-namdi.firebasestorage.app",
    messagingSenderId: "68591268858",
    appId: "1:68591268858:web:9ba5175b10f00fd58f6a43",
    measurementId: "G-G1Z465EETH"
  };
  var VAPID_KEY = "BOTDDcFwE69pkcjQQmVPJSPveGMLJStI7piw_vvJKZipWl9tvcO6lCEuyVid6pF1Cp0lBbLh5KAKuniTbL8zn88";
  var SDK_BASE = "https://www.gstatic.com/firebasejs/12.4.0/";

  /* الإشعارات تُطلب تلقائيًا عند فتح التطبيق؛ إيقاف نافذة الطلب القديمة */
  try { localStorage.setItem("lillah:notifPrompt", "1"); } catch (error) {}

  var loading = null;
  var started = false;

  /* إعدادات التذكيرات على الجهاز — لكل تذكير: مفعّل/متوقف ووقته */
  var REMINDER_DEFAULTS = {
    prayer: { enabled: true, mode: "prayer", prayer: "all", offset: 0, time: "" },
    salahAdhkar: { enabled: true, mode: "prayer", prayer: "all", offset: 20, time: "" },
    wake: { enabled: true, mode: "prayer", prayer: "Fajr", offset: -15, time: "" },
    morning: { enabled: true, mode: "fixed", time: "06:00" },
    wirdMorning: { enabled: true, mode: "fixed", time: "05:30" },
    evening: { enabled: true, mode: "fixed", time: "16:00" },
    wirdEvening: { enabled: true, mode: "fixed", time: "17:30" },
    sleep: { enabled: true, mode: "fixed", time: "23:00" },
    schedule: { enabled: true, mode: "fixed", time: "22:00" },
    qiyam: { enabled: true, mode: "lastThird", time: "" },
      ayah: { enabled: true, mode: "fixed", time: "07:00" },
      hadith: { enabled: true, mode: "fixed", time: "12:30" },
      dhikr: { enabled: true, mode: "fixed", time: "16:30" }
  };
  var REMINDER_IDS = Object.keys(REMINDER_DEFAULTS);
  var REMINDER_STORAGE_KEY = "lillah:reminders";
  var CITY_STORAGE_KEY = "lillah:city";

  function cleanCity(value) {
    var city = String(value || "").trim().toLowerCase();
    return /^[a-z0-9_-]{1,40}$/.test(city) ? city : "";
  }

  function readCity() {
    var raw = null;
    try { raw = localStorage.getItem(CITY_STORAGE_KEY); } catch (error) {}
    if (raw === null) return "";
    var parsed = raw;
    try {
      var value = JSON.parse(raw);
      if (typeof value === "string") parsed = value;
    } catch (error) {}
    return cleanCity(parsed);
  }

  function cleanTime(value) {
    var match = /^(\d{1,2}):(\d{2})$/.exec(String(value || "").trim());
    if (!match) return "";
    var h = Number(match[1]);
    var m = Number(match[2]);
    if (h < 0 || h > 23 || m < 0 || m > 59) return "";
    return (h < 10 ? "0" : "") + h + ":" + (m < 10 ? "0" : "") + m;
  }

  function normalizeReminderSettings(raw) {
    var source = raw;
    if (typeof source === "string") {
      try { source = JSON.parse(source); } catch (error) { source = null; }
    }
    if (!source || typeof source !== "object") source = {};
    var out = {};
    REMINDER_IDS.forEach(function (id) {
      var d = REMINDER_DEFAULTS[id];
      var r = source[id];
      var item = {};
      if (typeof r === "boolean") {
        item.enabled = r;
      } else if (r && typeof r === "object") {
        if (typeof r.enabled === "boolean") item.enabled = r.enabled;
        if (typeof r.mode === "string") item.mode = r.mode;
        if (typeof r.prayer === "string") item.prayer = r.prayer;
        if (r.offset !== undefined && r.offset !== null && !isNaN(Number(r.offset))) item.offset = Math.round(Number(r.offset));
        if (typeof r.time === "string") item.time = cleanTime(r.time);
      }
      var res = {
        enabled: typeof item.enabled === "boolean" ? item.enabled : d.enabled,
        mode: item.mode || d.mode
      };
      if (id === "wake" || id === "morning" || id === "evening" || id === "sleep") {
        res.mode = d.mode;
        if (d.mode === "fixed") {
          res.time = d.time;
        } else {
          res.prayer = d.prayer;
          res.offset = d.offset;
          res.time = "";
        }
      } else if (id === "prayer" || id === "salahAdhkar") {
        res.mode = "prayer";
        res.prayer = "all";
        res.offset = typeof item.offset === "number" ? item.offset : d.offset;
        res.time = "";
      } else if (d.mode === "fixed") {
        res.mode = "fixed";
        res.time = cleanTime(item.time) || d.time;
      } else if (d.mode === "prayer") {
        res.prayer = d.prayer;
        res.offset = typeof item.offset === "number" ? item.offset : d.offset;
        if (res.mode === "fixed" && cleanTime(item.time)) {
          res.mode = "fixed";
          res.time = cleanTime(item.time);
        } else {
          res.mode = "prayer";
          res.time = "";
        }
      } else if (d.mode === "lastThird") {
        if (res.mode === "fixed" && cleanTime(item.time)) {
          res.mode = "fixed";
          res.time = cleanTime(item.time);
        } else {
          res.mode = "lastThird";
          res.time = "";
        }
      }
      out[id] = res;
    });
    return out;
  }

  function readReminderSettings() {
    var raw = null;
    try { raw = localStorage.getItem(REMINDER_STORAGE_KEY); } catch (error) {}
    var parsed = null;
    if (raw !== null) {
      try { parsed = JSON.parse(raw); } catch (error) { parsed = null; }
    }
    var normalized = normalizeReminderSettings(parsed);
    if (raw !== null) {
      try {
        if (raw !== JSON.stringify(normalized)) localStorage.setItem(REMINDER_STORAGE_KEY, JSON.stringify(normalized));
      } catch (error) {}
    }
    return normalized;
  }

  function storedToken() {
    try { return localStorage.getItem("lillah:fcmToken") || ""; } catch (error) { return ""; }
  }

  function loadScript(src) {
    return new Promise(function (resolve) {
      if (document.querySelector('script[src="' + src + '"]')) { resolve(); return; }
      var tag = document.createElement("script");
      tag.src = src;
      tag.async = true;
      tag.onload = function () { resolve(); };
      tag.onerror = function () { resolve(); };
      document.head.appendChild(tag);
    });
  }

  function ensureFirebase() {
    if (loading) return loading;
    var chain = Promise.resolve();
    if (!window.firebase) {
      chain = chain.then(function () { return loadScript(SDK_BASE + "firebase-app-compat.js"); });
    }
    chain = chain.then(function () {
      if (!window.firebase) return null;
      if (!window.firebase.firestore) return loadScript(SDK_BASE + "firebase-firestore-compat.js");
    });
    chain = chain.then(function () {
      if (!window.firebase) return null;
      if (!window.firebase.messaging) return loadScript(SDK_BASE + "firebase-messaging-compat.js");
    });
    loading = chain.then(function () {
      if (!window.firebase || typeof window.firebase.initializeApp !== "function") return null;
      try {
        if (!window.firebase.apps || !window.firebase.apps.length) window.firebase.initializeApp(FIREBASE_CONFIG);
      } catch (error) {}
      return window.firebase;
    });
    return loading;
  }

  function writeReminders(token, settings) {
    if (!token) return Promise.resolve(false);
    return ensureFirebase().then(function (fb) {
      if (!fb || !fb.firestore) return false;
      var db = fb.firestore();
      var payload = {
        reminders: settings,
        remindersUpdatedAt: new Date().toISOString()
      };
      var city = readCity();
      if (city) {
        payload.city = city;
        payload.cityUpdatedAt = new Date().toISOString();
      }
      return db.collection("pushTokens").doc(token).set(payload, { merge: true }).then(function () { return true; }).catch(function () { return false; });
    }).catch(function () { return false; });
  }

  function syncCity(cityValue) {
    var city = cleanCity(cityValue) || readCity();
    if (!city) return Promise.resolve(false);
    var tk = storedToken();
    if (!tk) return Promise.resolve(false);
    return ensureFirebase().then(function (fb) {
      if (!fb || !fb.firestore) return false;
      return fb.firestore().collection("pushTokens").doc(tk).set({
        city: city,
        cityUpdatedAt: new Date().toISOString()
      }, { merge: true }).then(function () { return true; }).catch(function () { return false; });
    }).catch(function () { return false; });
  }

  function saveCity(cityValue) {
    var city = cleanCity(cityValue);
    if (!city) return Promise.resolve(false);
    try { localStorage.setItem(CITY_STORAGE_KEY, JSON.stringify(city)); } catch (error) {}
    return syncCity(city);
  }

  function syncReminders(token) {
    var tk = token || storedToken();
    if (!tk) return Promise.resolve(false);
    return writeReminders(tk, readReminderSettings());
  }

  function saveReminderSettings(raw) {
    var settings = normalizeReminderSettings(raw);
    try { localStorage.setItem(REMINDER_STORAGE_KEY, JSON.stringify(settings)); } catch (error) {}
    var promise = syncReminders();
    try { window.dispatchEvent(new CustomEvent("lillah:reminders-saved", { detail: settings })); } catch (error) {}
    return promise.then(function () { return settings; });
  }

  function saveToken(token) {
    if (!token) return Promise.resolve(false);
    try { localStorage.setItem("lillah:fcmToken", token); } catch (error) {}
    var reminders = readReminderSettings();
    return ensureFirebase().then(function (fb) {
      if (!fb || !fb.firestore) return false;
      var db = fb.firestore();
      var payload = {
        token: token,
        time: new Date().toISOString(),
        reminders: reminders
      };
      var city = readCity();
      if (city) {
        payload.city = city;
        payload.cityUpdatedAt = new Date().toISOString();
      }
      return db.collection("pushTokens").doc(token).set(payload, { merge: true }).then(function () { return true; }).catch(function () { return false; });
    }).catch(function () { return false; });
  }

  function showForeground(payload) {
    var data = (payload && payload.data) || {};
    var note = (payload && payload.notification) || {};
    var title = data.title || note.title || "لِله نمضي";
    var body = data.body || note.body || "";
    var link = data.url || "/";
    if (window.Notification.permission !== "granted") return;
    if (!navigator.serviceWorker || !navigator.serviceWorker.ready) return;
    navigator.serviceWorker.ready.then(function (reg) {
      if (reg && reg.showNotification) reg.showNotification(title, { body: body, data: { url: link } });
    }).catch(function () {});
  }

  function startMessaging() {
    if (started) return;
    if (!("Notification" in window) || window.Notification.permission !== "granted") return;
    if (!("serviceWorker" in navigator) || !window.isSecureContext) return;
    started = true;
    ensureFirebase().then(function (fb) {
      if (!fb || typeof fb.messaging !== "function") { started = false; return null; }
      return navigator.serviceWorker.register("/firebase-messaging-sw.js", { scope: "/" }).catch(function () { return null; }).then(function () {
        var messaging;
        try { messaging = fb.messaging(); } catch (error) { return null; }
        try { messaging.onMessage(showForeground); } catch (error) {}
        if (typeof messaging.onTokenRefresh === "function") {
          try {
            messaging.onTokenRefresh(function () {
              messaging.getToken({ vapidKey: VAPID_KEY }).then(saveToken).catch(function () {});
            });
          } catch (error) {}
        }
        return messaging.getToken({ vapidKey: VAPID_KEY }).then(function (token) {
          return saveToken(token);
        }).catch(function () { return false; });
      });
    }).catch(function () { started = false; });
  }

  function askPermission() {
    if (!("Notification" in window) || typeof window.Notification.requestPermission !== "function") return;
    if (!("serviceWorker" in navigator) || !window.isSecureContext) return;
    if (window.Notification.permission === "granted") { startMessaging(); return; }
    if (window.Notification.permission === "denied") return;
    var settled = false;
    var handle = function (state) {
      if (settled) return;
      settled = true;
      if (state === "granted" || window.Notification.permission === "granted") startMessaging();
    };
    try {
      var result = window.Notification.requestPermission(handle);
      if (result && typeof result.then === "function") result.then(handle).catch(function () {});
      else if (typeof result === "string") handle(result);
    } catch (error) {}
  }

  window.LillahReminders = {
    defaults: REMINDER_DEFAULTS,
    ids: REMINDER_IDS,
    normalize: normalizeReminderSettings,
    cleanTime: cleanTime,
    get: readReminderSettings,
    save: saveReminderSettings,
    sync: syncReminders,
    getCity: readCity,
    saveCity: saveCity,
    syncCity: syncCity
  };

  /* تأجيل عمل Firebase الثقيل بعد أول رسمة حتى لا يسبب تقطيعاً في التنقل */
  function scheduleIdle(fn, delay) {
    var run = function () {
      try {
        if (typeof window.requestIdleCallback === "function") window.requestIdleCallback(fn, { timeout: 2500 });
        else setTimeout(fn, 50);
      } catch (e) { try { fn(); } catch (e2) {} }
    };
    setTimeout(run, delay || 1200);
  }
  scheduleIdle(function () {
    try { if (storedToken()) { syncReminders(); syncCity(); } } catch (error) {}
  }, 1500);
  window.addEventListener("lillah:reminders-updated", function () { syncReminders(); });
  window.addEventListener("lillah:city-changed", function (event) { saveCity(event && event.detail ? event.detail : readCity()); });
  window.addEventListener("storage", function (event) { if (!event || event.key === CITY_STORAGE_KEY) syncCity(); });

  scheduleIdle(function () {
    if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", askPermission, { once: true });
    else askPermission();
  }, 1800);

  window.addEventListener("load", function () {
    setTimeout(function () {
      if (window.Notification && window.Notification.permission === "granted") startMessaging();
    }, 1400);
  });

  /* بعض المتصفحات لا تُظهر طلب الإذن إلا بعد أول لمسة على الصفحة */
  document.addEventListener("pointerdown", function firstTouch() {
    document.removeEventListener("pointerdown", firstTouch);
    if (window.Notification && window.Notification.permission === "default") askPermission();
  }, { passive: true });
})();
