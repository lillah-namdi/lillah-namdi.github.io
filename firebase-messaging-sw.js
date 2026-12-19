/* Firebase Cloud Messaging service worker — keeps notifications working while the app is closed/backgrounded */
importScripts("https://www.gstatic.com/firebasejs/12.4.0/firebase-app-compat.js");
importScripts("https://www.gstatic.com/firebasejs/12.4.0/firebase-messaging-compat.js");

firebase.initializeApp({
  apiKey: "AIzaSyDhWNugKYu7u652mFaXLSRZCNWJNkSW-I8",
  authDomain: "lillah-namdi.firebaseapp.com",
  projectId: "lillah-namdi",
  storageBucket: "lillah-namdi.firebasestorage.app",
  messagingSenderId: "68591268858",
  appId: "1:68591268858:web:9ba5175b10f00fd58f6a43"
});

var messaging = firebase.messaging();

messaging.onBackgroundMessage(function (payload) {
  var data = (payload && payload.data) || {};
  var note = (payload && payload.notification) || {};
  var title = data.title || note.title || "لِله نمضي";
  var body = data.body || note.body || "";
  var url = data.url || "/";
  var options = {
    body: body,
    data: { url: url }
  };
  if (data.tag) options.tag = data.tag;
  return self.registration.showNotification(title, options);
});

self.addEventListener("notificationclick", function (event) {
  event.notification.close();
  var data = event.notification.data || {};
  var target = data.url || "/";
  var absolute;
  try { absolute = new URL(target, self.location.origin).href; } catch (error) { absolute = self.location.origin + "/"; }
  event.waitUntil((async function () {
    var list = await clients.matchAll({ type: "window", includeUncontrolled: true });
    for (var i = 0; i < list.length; i += 1) {
      var client = list[i];
      if (client.url && client.url.indexOf(self.location.origin) === 0 && "focus" in client) {
        try {
          await client.focus();
          if (client.navigate) await client.navigate(absolute);
          return;
        } catch (error) {}
      }
    }
    if (clients.openWindow) return clients.openWindow(absolute);
  })());
});
