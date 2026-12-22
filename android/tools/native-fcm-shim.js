/* Native app (APK): local reminder settings + Firestore sync through the Android bridge. */
(function () {
  "use strict";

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
    duha: { enabled: true, mode: "prayer", prayer: "Sunrise", offset: 15, time: "" },
    ayah: { enabled: true, mode: "fixed", time: "07:00" },
    hadith: { enabled: true, mode: "fixed", time: "12:30" },
    dhikr: { enabled: true, mode: "fixed", time: "16:30" }
  };
  var REMINDER_IDS = Object.keys(REMINDER_DEFAULTS);
  var REMINDER_STORAGE_KEY = "lillah:reminders";
  var CITY_STORAGE_KEY = "lillah:city";
  var PRAYER_PREFIX = "lillah:prayer:";
  var originalSetItem = null;
  try {
    if (window.Storage && Storage.prototype && typeof Storage.prototype.setItem === "function" && !Storage.prototype.__lillahNativeHooked) {
      originalSetItem = Storage.prototype.setItem;
    }
  } catch (error) {}

  function writeLocal(key, value) {
    try {
      if (originalSetItem) originalSetItem.call(window.localStorage, key, value);
      else window.localStorage.setItem(key, value);
    } catch (error) {}
  }

  function bridge() {
    try { return window.LillahNative || null; } catch (error) { return null; }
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
    if (raw === null) {
      try {
        var native = bridge();
        if (native && native.getReminders) {
          var stored = native.getReminders();
          if (stored) raw = stored;
        }
      } catch (error) {}
    }
    var parsed = null;
    if (raw !== null) {
      try { parsed = JSON.parse(raw); } catch (error) { parsed = null; }
    }
    var normalized = normalizeReminderSettings(parsed);
    if (raw !== null) {
      try {
        if (raw !== JSON.stringify(normalized)) {
          if (originalSetItem) originalSetItem.call(window.localStorage, REMINDER_STORAGE_KEY, JSON.stringify(normalized));
          else window.localStorage.setItem(REMINDER_STORAGE_KEY, JSON.stringify(normalized));
        }
      } catch (error) {}
    }
    return normalized;
  }

  function cleanCity(value) {
    var city = String(value || "").trim().toLowerCase();
    return /^[a-z0-9_-]{1,40}$/.test(city) ? city : "";
  }

  function readCity() {
    var raw = null;
    try { raw = localStorage.getItem(CITY_STORAGE_KEY); } catch (error) {}
    if (raw === null || raw === "") {
      try {
        var native = bridge();
        if (native && native.getCity) {
          var stored = native.getCity();
          if (stored) raw = stored;
        }
      } catch (error) {}
    }
    if (raw === null || raw === "") return "";
    var parsed = raw;
    try {
      var value = JSON.parse(raw);
      if (typeof value === "string") parsed = value;
    } catch (error) {}
    return cleanCity(parsed);
  }

  function pushCity(city) {
    var id = cleanCity(city);
    if (!id) return "";
    writeLocal(CITY_STORAGE_KEY, JSON.stringify(id));
    try {
      var native = bridge();
      if (native && native.saveCity) native.saveCity(id);
    } catch (error) {}
    return id;
  }

  function syncCity() {
    return Promise.resolve(pushCity(readCity()));
  }

  function saveCity(city) {
    var id = pushCity(city);
    try { window.dispatchEvent(new CustomEvent("lillah:city-saved", { detail: id })); } catch (error) {}
    return Promise.resolve(id);
  }

  function pushNative(settings) {
    var json = JSON.stringify(settings);
    writeLocal(REMINDER_STORAGE_KEY, json);
    try {
      var native = bridge();
      if (native && native.saveReminders) native.saveReminders(json);
    } catch (error) {}
    return json;
  }

  function syncReminders() {
    var settings = readReminderSettings();
    pushNative(settings);
    return Promise.resolve(true);
  }

  function saveReminderSettings(raw) {
    var settings = normalizeReminderSettings(raw);
    pushNative(settings);
    try { window.dispatchEvent(new CustomEvent("lillah:reminders-saved", { detail: settings })); } catch (error) {}
    return Promise.resolve(settings);
  }

  function pushPrayerCache(cityId, rawValue) {
    try {
      var id = cleanCity(cityId);
      if (!id || !rawValue) return;
      var native = bridge();
      if (native && native.savePrayerCache) native.savePrayerCache(id, String(rawValue));
    } catch (error) {}
  }

  function pushAllCachedPrayer() {
    try {
      var city = readCity();
      if (!city) return;
      var raw = null;
      try { raw = localStorage.getItem(PRAYER_PREFIX + city); } catch (error) {}
      if (raw) pushPrayerCache(city, raw);
    } catch (error) {}
  }

  function forwardFromStorageKey(key, value) {
    try {
      if (typeof key !== "string") return;
      if (key.indexOf(PRAYER_PREFIX) === 0) {
        pushPrayerCache(key.slice(PRAYER_PREFIX.length), value);
      } else if (key === CITY_STORAGE_KEY) {
        var cityValue = value;
        try {
          var parsedCity = JSON.parse(value);
          if (typeof parsedCity === "string") cityValue = parsedCity;
          else if (parsedCity && parsedCity.id) cityValue = parsedCity.id;
        } catch (error) {}
        var id = cleanCity(cityValue);
        if (id) {
          var nativeCity = bridge();
          if (nativeCity && nativeCity.saveCity) nativeCity.saveCity(id);
        }
      } else if (key === REMINDER_STORAGE_KEY) {
        var settings = normalizeReminderSettings(value);
        var nativeRem = bridge();
        if (nativeRem && nativeRem.saveReminders) nativeRem.saveReminders(JSON.stringify(settings));
      }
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

  try {
    if (window.Storage && Storage.prototype && typeof Storage.prototype.setItem === "function" && !Storage.prototype.__lillahNativeHooked) {
      var hookedOriginal = Storage.prototype.setItem;
      Storage.prototype.setItem = function (key, value) {
        hookedOriginal.call(this, key, value);
        forwardFromStorageKey(key, value);
      };
      Storage.prototype.__lillahNativeHooked = true;
    }
  } catch (error) {}

  /* At app open: push the saved settings (or defaults) and city for this device's FCM token. */
  try { syncReminders(); } catch (error) {}
  try { if (readCity()) syncCity(); } catch (error) {}
  setTimeout(pushAllCachedPrayer, 500);
  window.addEventListener("load", function () { setTimeout(pushAllCachedPrayer, 1200); });
  document.addEventListener("visibilitychange", function () { if (!document.hidden) pushAllCachedPrayer(); });
  window.addEventListener("lillah:reminders-updated", function () { syncReminders(); });
  window.addEventListener("lillah:city-changed", function (event) { saveCity(event && event.detail ? event.detail : readCity()); });
  window.addEventListener("storage", function (event) { if (!event || event.key === CITY_STORAGE_KEY) syncCity(); });
})();
