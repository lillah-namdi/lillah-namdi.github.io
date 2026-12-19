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

  function saveToken(token) {
    if (!token) return Promise.resolve(false);
    try { localStorage.setItem("lillah:fcmToken", token); } catch (error) {}
    return ensureFirebase().then(function (fb) {
      if (!fb || !fb.firestore) return false;
      var db = fb.firestore();
      return db.collection("pushTokens").doc(token).set({
        token: token,
        time: new Date().toISOString()
      }, { merge: true }).then(function () { return true; }).catch(function () { return false; });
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

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", askPermission);
  else askPermission();

  window.addEventListener("load", function () {
    if (window.Notification && window.Notification.permission === "granted") startMessaging();
  });

  /* بعض المتصفحات لا تُظهر طلب الإذن إلا بعد أول لمسة على الصفحة */
  document.addEventListener("pointerdown", function firstTouch() {
    document.removeEventListener("pointerdown", firstTouch);
    if (window.Notification && window.Notification.permission === "default") askPermission();
  }, { passive: true });
})();
