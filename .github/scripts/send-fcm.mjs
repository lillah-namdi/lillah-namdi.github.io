import crypto from "node:crypto";
import path from "node:path";
import { fileURLToPath } from "node:url";

const PROJECT_ID = "lillah-namdi";
const SCOPES = [
  "https://www.googleapis.com/auth/firebase.messaging",
  "https://www.googleapis.com/auth/datastore",
  "https://www.googleapis.com/auth/cloud-platform",
].join(" ");
const TIMEZONE = "Asia/Aden";
const DEFAULT_CITY = "makkah";
/* نافذة التسامح: الإشعار يُرسل خلال ١٥ دقيقة من وقته فقط (السكربت يفحص كل دقيقة داخل التشغيل) */
const WINDOW_MINUTES = 15;

/* مدن التطبيق (نفس قائمة صفحة الصلاة والرئيسية). tune لصنعاء: الظهر +10 (12:12) والعصر -4 (15:10) والمغرب +8 (17:46) والعشاء -19 (18:32). */
const CITIES = {
  makkah: { lat: 21.4225, lng: 39.8262, method: 4 },
  madinah: { lat: 24.4672, lng: 39.6111, method: 4 },
  riyadh: { lat: 24.7136, lng: 46.6753, method: 4 },
  jeddah: { lat: 21.4858, lng: 39.1925, method: 4 },
  dammam: { lat: 26.4207, lng: 50.0888, method: 4 },
  abha: { lat: 18.2164, lng: 42.5053, method: 4 },
  cairo: { lat: 30.0444, lng: 31.2357, method: 5 },
  alexandria: { lat: 31.2001, lng: 29.9187, method: 5 },
  khartoum: { lat: 15.5007, lng: 32.5599, method: 5 },
  dubai: { lat: 25.2048, lng: 55.2708, method: 16, tune: "0,0,-3,0,0,0,0,0,0" },
  abudhabi: { lat: 24.4539, lng: 54.3773, method: 16, tune: "0,0,-3,-1,0,0,0,-1,0" },
  doha: { lat: 25.2854, lng: 51.531, method: 10 },
  kuwait: { lat: 29.3759, lng: 47.9774, method: 9 },
  manama: { lat: 26.2285, lng: 50.586, method: 99, tune: "0,0,0,1,0,0,0,0,0", methodSettings: "18.5,null,18" },
  muscat: { lat: 23.588, lng: 58.3829, method: 3, tune: "0,0,1,5,6,6,0,4,0" },
  sanaa: { lat: 15.3694, lng: 44.191, method: 3, tune: "0,0,0,10,-4,8,0,-19,0" },
  aden: { lat: 12.7797, lng: 45.0368, method: 3, tune: "0,0,0,11,1,6,0,-4,0" },
  hodeidah: { lat: 14.7979, lng: 42.9545, method: 3, tune: "0,1,0,10,1,6,0,-4,0" },
  hadramout: { lat: 14.5425, lng: 49.1242, method: 3, tune: "0,1,0,10,0,6,0,-4,0" },
  taiz: { lat: 13.5795, lng: 44.0209, method: 3, tune: "0,1,0,11,1,10,0,-4,0" },
  amman: { lat: 31.9539, lng: 35.9106, method: 23, tune: "0,-1,-7,0,1,1,0,0,0" },
  quds: { lat: 31.7683, lng: 35.2137, method: 99, tune: "0,0,0,0,0,3,0,1,0", methodSettings: "18,null,17.9" },
  gaza: { lat: 31.5017, lng: 34.4668, method: 99, tune: "0,0,0,0,0,3,0,1,0", methodSettings: "18,null,17.9" },
  beirut: { lat: 33.8938, lng: 35.5018, method: 3, tune: "0,-6,-1,0,2,4,0,3,0" },
  damascus: { lat: 33.5138, lng: 36.2765, method: 3, tune: "0,0,0,0,0,2,0,0,0" },
  baghdad: { lat: 33.3152, lng: 44.3661, method: 3, tune: "0,0,-1,5,3,3,0,0,0" },
  tunis: { lat: 36.8065, lng: 10.1815, method: 18, tune: "0,0,0,7,1,3,0,2,0" },
  algiers: { lat: 36.7538, lng: 3.0588, method: 19, tune: "0,0,0,1,1,4,0,1,0" },
  rabat: { lat: 34.0138, lng: -6.8498, method: 21, tune: "0,-1,-3,0,0,-1,0,0,0" },
  tripoli: { lat: 32.8872, lng: 13.1913, method: 5 },
  istanbul: { lat: 41.0082, lng: 28.9784, method: 13, tune: "0,0,0,4,0,0,0,0,0" },
  london: { lat: 51.5074, lng: -0.1278, method: 15, school: 1 },
  paris: { lat: 48.8566, lng: 2.3522, method: 12 },
  berlin: { lat: 52.52, lng: 13.405, method: 99, tune: "0,0,-7,5,4,6,0,0,0", methodSettings: "18,null,16" },
  newyork: { lat: 40.7128, lng: -74.006, method: 2 },
  toronto: { lat: 43.6532, lng: -79.3832, method: 2 },
  kualalumpur: { lat: 3.139, lng: 101.6869, method: 17, tune: "0,11,0,2,1,2,0,1,0" },
  jakarta: { lat: -6.2088, lng: 106.8456, method: 20, tune: "0,3,-3,4,3,3,0,3,0" },
  islamabad: { lat: 33.6844, lng: 73.0479, method: 1, school: 1 },
  delhi: { lat: 28.6139, lng: 77.209, method: 1, school: 1 },
};


const CITY_TZ = {
  makkah: "Asia/Riyadh", madinah: "Asia/Riyadh", riyadh: "Asia/Riyadh", jeddah: "Asia/Riyadh", dammam: "Asia/Riyadh", abha: "Asia/Riyadh",
  cairo: "Africa/Cairo", alexandria: "Africa/Cairo", khartoum: "Africa/Khartoum",
  dubai: "Asia/Dubai", abudhabi: "Asia/Dubai", doha: "Asia/Qatar", kuwait: "Asia/Kuwait", manama: "Asia/Bahrain", muscat: "Asia/Muscat",
  sanaa: "Asia/Aden", aden: "Asia/Aden", hodeidah: "Asia/Aden", hadramout: "Asia/Aden", taiz: "Asia/Aden", amman: "Asia/Amman", quds: "Asia/Jerusalem", gaza: "Asia/Gaza", beirut: "Asia/Beirut", damascus: "Asia/Damascus", baghdad: "Asia/Baghdad",
  tunis: "Africa/Tunis", algiers: "Africa/Algiers", rabat: "Africa/Casablanca", tripoli: "Africa/Tripoli",
  istanbul: "Europe/Istanbul", london: "Europe/London", paris: "Europe/Paris", berlin: "Europe/Berlin",
  newyork: "America/New_York", toronto: "America/Toronto",
  kualalumpur: "Asia/Kuala_Lumpur", jakarta: "Asia/Jakarta", islamabad: "Asia/Karachi", delhi: "Asia/Kolkata"
};

function normalizeCityId(value) {
  const id = String(value || "").trim().toLowerCase();
  return CITIES[id] ? id : DEFAULT_CITY;
}

const PREVIEW = process.argv.includes("--preview") || process.env.FCM_PREVIEW === "1";

let serviceAccount = null;
function loadServiceAccount() {
  if (serviceAccount) return serviceAccount;
  const rawSecret = process.env.FIREBASE_SERVICE_ACCOUNT || "";
  if (!rawSecret) throw new Error("FIREBASE_SERVICE_ACCOUNT secret is missing");
  let parsed;
  try {
    parsed = JSON.parse(rawSecret);
  } catch (error) {
    throw new Error("FIREBASE_SERVICE_ACCOUNT is not valid JSON");
  }
  if (!parsed.client_email || !parsed.private_key) {
    throw new Error("FIREBASE_SERVICE_ACCOUNT is missing client_email or private_key");
  }
  serviceAccount = parsed;
  return serviceAccount;
}

/* نصوص الإشعارات: الذكر/النص الأصلي مع معنى مختصر. */
const NOTIFICATION_CONTENT = {
  wake: { text: "الْحَمْدُ لِلَّهِ الَّذِي أَحْيَانَا بَعْدَ مَا أَمَاتَنَا وَإِلَيْهِ النُّشُورُ", meaning: "الحمد لله الذي ردّ إلينا الحياة بعد النوم، وإليه البعث." },
  morning: { text: "اللَّهُمَّ بِكَ أَصْبَحْنَا، وَبِكَ أَمْسَيْنَا، وَبِكَ نَحْيَا، وَبِكَ نَمُوتُ، وَإِلَيْكَ النُّشُورُ", meaning: "باسمك نُصبح ونُمسي ونحيا ونموت، وإليك البعث." },
  evening: { text: "اللَّهُمَّ بِكَ أَمْسَيْنَا، وَبِكَ أَصْبَحْنَا، وَبِكَ نَحْيَا، وَبِكَ نَمُوتُ، وَإِلَيْكَ الْمَصِيرُ", meaning: "باسمك نُمسي ونُصبح ونحيا ونموت، وإليك المصير." },
  sleep: { text: "بِاسْمِكَ اللَّهُمَّ أَمُوتُ وَأَحْيَا", meaning: "باسمك أنام وأستيقظ؛ فأنت المحيي والمميت." },
  ayah: { text: "وَاصْبِرْ فَإِنَّ اللَّهَ لَا يُضِيعُ أَجْرَ الْمُحْسِنِينَ", source: "هود ١١٥", meaning: "اصبر على الطاعة والمصائب، فإن الله لا يُضيع ثواب المحسنين.", quran: true },
  hadith: { text: "إِنَّمَا الأَعْمَالُ بِالنِّيَّاتِ، وَإِنَّمَا لِكُلِّ امْرِئٍ مَا نَوَى", source: "متفق عليه", meaning: "قبول العمل وثوابه بحسب النية، ولكل امرئ ما قصده بعمله." },
  dhikr: { text: "أَسْتَغْفِرُ اللَّهَ وَأَتُوبُ إِلَيْهِ", source: "متفق عليه", meaning: "أطلب المغفرة من الله وأرجع إليه تاركًا الذنب." },
};

function bodyForKey(reminder) {
  const item = NOTIFICATION_CONTENT[reminder.key];
  if (!item) return reminder.body || "";
  const quoted = item.quran ? `﴿${item.text}﴾` : `«${item.text}»`;
  const source = item.source ? ` (${item.source})` : "";
  return `${quoted}${source}\nأي: ${item.meaning}`;
}

/* إعدادات التذكيرات لكل جهاز (تُكتب من التطبيق في pushTokens/{token}.reminders).
   القيم هنا هي الافتراضية لأي توكن قديم بلا إعدادات. */
const REMINDER_DEFAULTS = {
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
  dhikr: { enabled: true, mode: "fixed", time: "16:30" },
};
const REMINDER_IDS = Object.keys(REMINDER_DEFAULTS);

const REMINDERS = [
  { key: "fajr", setting: "prayer", type: "prayer", prayer: "Fajr", offset: 0, title: "صلاة الفجر", body: "حان الآن وقت صلاة الفجر 🌅", url: "/prayer" },
  { key: "dhuhr", setting: "prayer", type: "prayer", prayer: "Dhuhr", offset: 0, title: "صلاة الظهر", body: "حان الآن وقت صلاة الظهر", url: "/prayer" },
  { key: "asr", setting: "prayer", type: "prayer", prayer: "Asr", offset: 0, title: "صلاة العصر", body: "حان الآن وقت صلاة العصر", url: "/prayer" },
  { key: "maghrib", setting: "prayer", type: "prayer", prayer: "Maghrib", offset: 0, title: "صلاة المغرب", body: "حان الآن وقت صلاة المغرب 🌇", url: "/prayer" },
  { key: "isha", setting: "prayer", type: "prayer", prayer: "Isha", offset: 0, title: "صلاة العشاء", body: "حان الآن وقت صلاة العشاء", url: "/prayer" },
  { key: "salahAdhkarFajr", setting: "salahAdhkar", type: "prayer", prayer: "Fajr", offset: 0, title: "أذكار الصلاة", body: "حان وقت أذكار الصلاة بعد صلاة الفجر", url: "/salah-adhkar" },
  { key: "salahAdhkarDhuhr", setting: "salahAdhkar", type: "prayer", prayer: "Dhuhr", offset: 0, title: "أذكار الصلاة", body: "حان وقت أذكار الصلاة بعد صلاة الظهر", url: "/salah-adhkar" },
  { key: "salahAdhkarAsr", setting: "salahAdhkar", type: "prayer", prayer: "Asr", offset: 0, title: "أذكار الصلاة", body: "حان وقت أذكار الصلاة بعد صلاة العصر", url: "/salah-adhkar" },
  { key: "salahAdhkarMaghrib", setting: "salahAdhkar", type: "prayer", prayer: "Maghrib", offset: 0, title: "أذكار الصلاة", body: "حان وقت أذكار الصلاة بعد صلاة المغرب", url: "/salah-adhkar" },
  { key: "salahAdhkarIsha", setting: "salahAdhkar", type: "prayer", prayer: "Isha", offset: 0, title: "أذكار الصلاة", body: "حان وقت أذكار الصلاة بعد صلاة العشاء", url: "/salah-adhkar" },
  { key: "wake", setting: "wake", type: "prayer", prayer: "Fajr", offset: -15, title: "أذكار الاستيقاظ", url: "/adhkar?cat=wake" },
  { key: "morning", setting: "morning", type: "fixed", time: "06:00", title: "أذكار الصباح", url: "/adhkar?cat=morning" },
  { key: "wirdMorning", setting: "wirdMorning", type: "fixed", time: "05:30", title: "ورد الصباح", body: "حان وقت ورد الصباح — قُم معي لله نمضي", url: "/mushaf?resume=1" },
  { key: "evening", setting: "evening", type: "fixed", time: "16:00", title: "أذكار المساء", url: "/adhkar?cat=evening" },
  { key: "wirdEvening", setting: "wirdEvening", type: "fixed", time: "17:30", title: "ورد اليوم", body: "حان وقت ورد اليوم", url: "/mushaf?resume=1" },
  { key: "sleep", setting: "sleep", type: "fixed", time: "23:00", title: "أذكار النوم", url: "/adhkar?cat=sleep" },
  { key: "schedule", setting: "schedule", type: "fixed", time: "22:00", title: "تذكير الجدول", body: "تذكير: راجع جدولك واكتب ما تريد إنجازه", url: "/checkin" },
  { key: "qiyam", setting: "qiyam", type: "lastThird", title: "قيام الليل", body: "حان الثلث الأخير من الليل — قُم لقيام الليل 🌙", url: "/" },
  { key: "ayah", setting: "ayah", type: "fixed", time: "07:00", title: "آية اليوم", url: "/" },
  { key: "hadith", setting: "hadith", type: "fixed", time: "12:30", title: "حديث اليوم", url: "/" },
  { key: "dhikr", setting: "dhikr", type: "fixed", time: "16:30", title: "ذكر اليوم", url: "/" },
];

const FS_BASE = `https://firestore.googleapis.com/v1/projects/${PROJECT_ID}/databases/(default)/documents`;

function base64url(input) {
  return Buffer.from(input)
    .toString("base64")
    .replace(/=/g, "")
    .replace(/\+/g, "-")
    .replace(/\//g, "_");
}

async function getAccessToken() {
  const account = loadServiceAccount();
  const now = Math.floor(Date.now() / 1000);
  const header = base64url(JSON.stringify({ alg: "RS256", typ: "JWT" }));
  const claim = base64url(JSON.stringify({
    iss: account.client_email,
    scope: SCOPES,
    aud: "https://oauth2.googleapis.com/token",
    iat: now,
    exp: now + 3600,
  }));
  const unsigned = `${header}.${claim}`;
  const signature = crypto.createSign("RSA-SHA256").update(unsigned).sign(account.private_key);
  const assertion = `${unsigned}.${base64url(signature)}`;
  const response = await fetch("https://oauth2.googleapis.com/token", {
    method: "POST",
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
    body: new URLSearchParams({
      grant_type: "urn:ietf:params:oauth:grant-type:jwt-bearer",
      assertion,
    }),
  });
  if (!response.ok) {
    throw new Error(`oauth token failed: ${response.status} ${await response.text()}`);
  }
  const data = await response.json();
  if (!data.access_token) throw new Error("oauth token response has no access_token");
  return data.access_token;
}

/* التوكن صالح ساعة؛ نجدده كل ٤٠ دقيقة داخل التشغيل الطويل */
let cachedToken = { value: "", at: 0 };
async function getCachedAccessToken() {
  const now = Date.now();
  if (cachedToken.value && now - cachedToken.at < 40 * 60 * 1000) return cachedToken.value;
  const token = await getAccessToken();
  cachedToken = { value: token, at: now };
  return token;
}

function cleanTime(value) {
  const match = /^(\d{1,2}):(\d{2})$/.exec(String(value || "").trim());
  if (!match) return "";
  const h = Number(match[1]);
  const m = Number(match[2]);
  if (h < 0 || h > 23 || m < 0 || m > 59) return "";
  return (h < 10 ? "0" : "") + h + ":" + (m < 10 ? "0" : "") + m;
}

function normalizeReminderSettings(raw) {
  let source = raw;
  if (typeof source === "string") {
    try { source = JSON.parse(source); } catch (error) { source = null; }
  }
  if (!source || typeof source !== "object") source = {};
  const out = {};
  for (const id of REMINDER_IDS) {
    const d = REMINDER_DEFAULTS[id];
    const r = source[id];
    const item = {};
    if (typeof r === "boolean") {
      item.enabled = r;
    } else if (r && typeof r === "object") {
      if (typeof r.enabled === "boolean") item.enabled = r.enabled;
      if (typeof r.mode === "string") item.mode = r.mode;
      if (typeof r.prayer === "string") item.prayer = r.prayer;
      if (r.offset !== undefined && r.offset !== null && !isNaN(Number(r.offset))) item.offset = Math.round(Number(r.offset));
      if (typeof r.time === "string") item.time = cleanTime(r.time);
    }
    const res = {
      enabled: typeof item.enabled === "boolean" ? item.enabled : d.enabled,
      mode: item.mode || d.mode,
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
  }
  return out;
}

function firestoreValue(value) {
  if (!value || typeof value !== "object") return null;
  if ("stringValue" in value) return value.stringValue;
  if ("booleanValue" in value) return Boolean(value.booleanValue);
  if ("integerValue" in value) return Number(value.integerValue);
  if ("doubleValue" in value) return Number(value.doubleValue);
  if ("nullValue" in value) return null;
  if ("mapValue" in value) {
    const fields = (value.mapValue && value.mapValue.fields) || {};
    const obj = {};
    for (const key of Object.keys(fields)) obj[key] = firestoreValue(fields[key]);
    return obj;
  }
  if ("arrayValue" in value) {
    return ((value.arrayValue && value.arrayValue.values) || []).map(firestoreValue);
  }
  return null;
}

async function listTokens(accessToken) {
  const tokens = [];
  let pageToken = "";
  for (let page = 0; page < 20; page += 1) {
    const url = `${FS_BASE}/pushTokens?pageSize=300${pageToken ? `&pageToken=${encodeURIComponent(pageToken)}` : ""}`;
    const response = await fetch(url, { headers: { Authorization: `Bearer ${accessToken}` } });
    if (response.status === 404) return tokens;
    if (!response.ok) {
      throw new Error(`firestore list failed: ${response.status} ${await response.text()}`);
    }
    const data = await response.json();
    for (const doc of data.documents || []) {
      const fields = doc.fields || {};
      const docToken = fields.token && fields.token.stringValue;
      const id = decodeURIComponent((doc.name || "").split("/").pop() || "");
      const token = docToken || id;
      const reminders = fields.reminders ? firestoreValue(fields.reminders) : null;
      const cityRaw = fields.city && fields.city.stringValue ? fields.city.stringValue : "";
      const localOnly = fields.localOnly ? firestoreValue(fields.localOnly) === true : false;
      if (token && token.length > 50 && token !== "__probe__") tokens.push({ token, id, reminders, city: normalizeCityId(cityRaw), localOnly });
    }
    pageToken = data.nextPageToken || "";
    if (!pageToken) break;
  }
  return tokens;
}

async function stateExists(accessToken, docId) {
  const response = await fetch(`${FS_BASE}/notifyState/${encodeURIComponent(docId)}`, {
    headers: { Authorization: `Bearer ${accessToken}` },
  });
  return response.status === 200;
}

async function markState(accessToken, docId, fields) {
  const body = {
    fields: Object.fromEntries(Object.entries(fields).map(([key, value]) => [key, { stringValue: String(value) }])),
  };
  const response = await fetch(`${FS_BASE}/notifyState/${encodeURIComponent(docId)}`, {
    method: "PATCH",
    headers: { Authorization: `Bearer ${accessToken}`, "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!response.ok) {
    console.warn(`state write failed for ${docId}: ${response.status}`);
  }
}

async function deleteToken(accessToken, id) {
  try {
    const response = await fetch(`${FS_BASE}/pushTokens/${encodeURIComponent(id)}`, {
      method: "DELETE",
      headers: { Authorization: `Bearer ${accessToken}` },
    });
    return response.ok;
  } catch (error) {
    return false;
  }
}

async function sendToToken(accessToken, token, message) {
  const payload = {
    message: {
      token,
      data: {
        title: String(message.title || ""),
        body: String(message.body || ""),
        url: String(message.url || "/"),
        tag: String(message.key || "lillah"),
      },
      android: {
        priority: "HIGH",
        ttl: "3600s",
      },
      webpush: {
        headers: { Urgency: "high", TTL: "3600" },
      },
    },
  };
  const response = await fetch(`https://fcm.googleapis.com/v1/projects/${PROJECT_ID}/messages:send`, {
    method: "POST",
    headers: { Authorization: `Bearer ${accessToken}`, "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  const text = await response.text();
  return { ok: response.ok, status: response.status, text };
}

function zoneNow(tz, date = new Date()) {
  const formatter = new Intl.DateTimeFormat("en-CA", {
    timeZone: tz || TIMEZONE,
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    hourCycle: "h23",
  });
  const parts = {};
  for (const part of formatter.formatToParts(date)) {
    if (part.type !== "literal") parts[part.type] = part.value;
  }
  const dateStr = `${parts.year}-${parts.month}-${parts.day}`;
  const minutes = Number(parts.hour) * 60 + Number(parts.minute);
  return {
    date: dateStr,
    minutes,
    clock: `${parts.hour}:${parts.minute}`,
    abs: dayNumber(dateStr) * 1440 + minutes,
  };
}

function parseClock(value) {
  const match = /(\d{1,2}):(\d{2})/.exec(String(value || ""));
  if (!match) return null;
  return Number(match[1]) * 60 + Number(match[2]);
}

function dayNumber(dateStr) {
  const [y, m, d] = dateStr.split("-").map(Number);
  return Math.round(Date.UTC(y, m - 1, d) / 86400000);
}

function addDays(dateStr, delta) {
  const [y, m, d] = dateStr.split("-").map(Number);
  return new Date(Date.UTC(y, m - 1, d) + delta * 86400000).toISOString().slice(0, 10);
}

function dateFromAbs(abs) {
  return new Date(Math.floor(abs / 1440) * 86400000).toISOString().slice(0, 10);
}

async function fetchPrayerTimings(cityId, adenDate) {
  const city = CITIES[cityId] || CITIES[DEFAULT_CITY];
  const [year, month, day] = adenDate.split("-");
  let url = `https://api.aladhan.com/v1/timings/${day}-${month}-${year}?latitude=${city.lat}&longitude=${city.lng}&method=${city.method}`;
  if (city.tune) url += `&tune=${encodeURIComponent(city.tune)}`;
  if (city.methodSettings) url += `&methodSettings=${encodeURIComponent(city.methodSettings)}`;
  if (city.school) url += `&school=${encodeURIComponent(city.school)}`;
  const response = await fetch(url);
  if (!response.ok) throw new Error(`aladhan failed: ${response.status}`);
  const data = await response.json();
  const timings = data && data.data && data.data.timings;
  if (!timings) throw new Error("aladhan returned no timings");
  return timings;
}

/* مواقيت المدن تُجلب مرة لكل مدينة/تاريخ وتُعاد استخدامها في فحص كل دقيقة */
const timingsCache = new Map();
async function fetchTimingsCached(cityId, date) {
  const key = `${cityId}:${date}`;
  if (timingsCache.has(key)) return timingsCache.get(key);
  const timings = await fetchPrayerTimings(cityId, date);
  timingsCache.set(key, timings);
  return timings;
}

function reminderSetting(settings, reminder) {
  if (reminder.setting === "prayer" || reminder.setting === "salahAdhkar") {
    const base = settings[reminder.setting] || REMINDER_DEFAULTS[reminder.setting];
    return {
      enabled: base.enabled !== false,
      mode: "prayer",
      prayer: reminder.prayer,
      offset: (Number(base.offset) || 0) + (reminder.offset || 0),
    };
  }
  const s = settings[reminder.setting] || REMINDER_DEFAULTS[reminder.setting] || {};
  return {
    enabled: s.enabled !== false,
    mode: s.mode || reminder.type,
    prayer: s.prayer || reminder.prayer,
    offset: typeof s.offset === "number" ? s.offset : (reminder.offset || 0),
    time: s.time || reminder.time || "",
  };
}

/* يعيد مواعيد هذا التذكير (بالدقائق من بداية اليوم 1970) لجهاز معيّن، وقد ترجع أكثر من واجهة (اليوم/أمس) */
function dueTargets(reminder, setting, ctx, nowAbs) {
  const targets = [];
  const pushFixed = (timeValue) => {
    const mins = parseClock(timeValue);
    if (mins === null) return;
    for (const date of [ctx.today, ctx.yesterday]) {
      targets.push({ abs: dayNumber(date) * 1440 + mins, date });
    }
  };

  if (reminder.type === "fixed") {
    pushFixed(setting.time || reminder.time);
    return targets;
  }
  if (setting.mode === "fixed" && setting.time) {
    pushFixed(setting.time);
    return targets;
  }
  if (reminder.type === "prayer") {
    const prayer = setting.prayer || reminder.prayer;
    const offset = Number.isFinite(setting.offset) ? setting.offset : (reminder.offset || 0);
    for (const date of [ctx.today, ctx.yesterday]) {
      const timings = ctx.timings[date];
      if (!timings) continue;
      const base = parseClock(timings[prayer]);
      if (base === null) continue;
      targets.push({ abs: dayNumber(date) * 1440 + base + offset, date });
    }
    return targets;
  }
  if (reminder.type === "lastThird") {
    const todayFajr = ctx.timings[ctx.today] ? parseClock(ctx.timings[ctx.today].Fajr) : null;
    let start = null;
    let end = null;
    if (todayFajr !== null && nowAbs < dayNumber(ctx.today) * 1440 + todayFajr) {
      const yesterdayTimings = ctx.timings[ctx.yesterday];
      const maghrib = yesterdayTimings ? parseClock(yesterdayTimings.Maghrib) : null;
      if (maghrib !== null) {
        start = dayNumber(ctx.yesterday) * 1440 + maghrib;
        end = dayNumber(ctx.today) * 1440 + todayFajr;
      }
    } else {
      const todayTimings = ctx.timings[ctx.today];
      const tomorrowTimings = ctx.timings[ctx.tomorrow];
      const maghrib = todayTimings ? parseClock(todayTimings.Maghrib) : null;
      const tomorrowFajr = tomorrowTimings ? parseClock(tomorrowTimings.Fajr) : null;
      if (maghrib !== null && tomorrowFajr !== null) {
        start = dayNumber(ctx.today) * 1440 + maghrib;
        end = dayNumber(ctx.tomorrow) * 1440 + tomorrowFajr;
      }
    }
    if (start !== null && end !== null && end > start) {
      const target = Math.round(end - (end - start) / 3);
      targets.push({ abs: target, date: dateFromAbs(target) });
    }
    return targets;
  }
  return targets;
}

function tokenHash(token) {
  return crypto.createHash("sha1").update(String(token)).digest("hex").slice(0, 12);
}

async function broadcast(accessToken, tokens, message) {
  let sent = 0;
  let failed = 0;
  let removed = 0;
  for (const item of tokens) {
    let result;
    try {
      result = await sendToToken(accessToken, item.token, message);
    } catch (error) {
      failed += 1;
      continue;
    }
    if (result.ok) {
      sent += 1;
      continue;
    }
    failed += 1;
    const text = result.text || "";
    if (result.status === 404 || text.includes("UNREGISTERED")) {
      const deleted = await deleteToken(accessToken, item.id);
      if (deleted) removed += 1;
    } else if (failed <= 3) {
      console.warn(`fcm send failed: status=${result.status} ${text.slice(0, 300)}`);
    }
  }
  return { sent, failed, removed };
}

async function runOnce(accessToken) {
  const baseNow = new Date();
  const tokens = await listTokens(accessToken);

  /* مواقيت كل مدينة/يوم تُجلب مرة وتُعاد في الفحص التالي */
  const ctxByCity = new Map();
  const loadCityCtx = async (cityId, cityNow) => {
    const key = `${cityId}:${cityNow.date}`;
    if (ctxByCity.has(key)) return ctxByCity.get(key);
    const ctx = {
      today: cityNow.date,
      yesterday: addDays(cityNow.date, -1),
      tomorrow: addDays(cityNow.date, 1),
      timings: {},
    };
    for (const date of [ctx.yesterday, ctx.today, ctx.tomorrow]) {
      try {
        ctx.timings[date] = await fetchTimingsCached(cityId, date);
      } catch (error) {
        console.warn(`prayer timings unavailable for ${cityId} ${date}: ${error.message}`);
      }
    }
    const todayTimings = ctx.timings[ctx.today];
    if (todayTimings) {
      console.log(`timings ${cityId} ${ctx.today}: Fajr ${String(todayTimings.Fajr || "").split(" ")[0]} Maghrib ${String(todayTimings.Maghrib || "").split(" ")[0]} Isha ${String(todayTimings.Isha || "").split(" ")[0]}`);
    }
    ctxByCity.set(key, ctx);
    return ctx;
  };

  const stats = {};
  let sentTotal = 0;
  let failedTotal = 0;
  let removedTotal = 0;

  const cityCounts = {};
  let localOnlySkipped = 0;
  for (const item of tokens) {
    if (item.localOnly) { localOnlySkipped += 1; continue; }
    const cityId = normalizeCityId(item.city);
    cityCounts[cityId] = (cityCounts[cityId] || 0) + 1;
    const cityNow = zoneNow(CITY_TZ[cityId] || TIMEZONE, baseNow);
    const ctx = await loadCityCtx(cityId, cityNow);
    const settings = normalizeReminderSettings(item.reminders);
    const hash = tokenHash(item.token);
    let tokenDead = false;

    for (const reminder of REMINDERS) {
      if (tokenDead) break;
      const setting = reminderSetting(settings, reminder);
      if (!setting.enabled) continue;
      const targets = dueTargets(reminder, setting, ctx, cityNow.abs);
      for (const target of targets) {
        if (!(cityNow.abs >= target.abs && cityNow.abs < target.abs + WINDOW_MINUTES)) continue;
        const docId = `${target.date}_${reminder.key}_${hash}`;
        if (await stateExists(accessToken, docId)) continue;

        let result;
        try {
          result = await sendToToken(accessToken, item.token, {
            key: reminder.key,
            title: reminder.title,
            body: bodyForKey(reminder),
            url: reminder.url,
          });
        } catch (error) {
          failedTotal += 1;
          stats[reminder.key] = stats[reminder.key] || { sent: 0, failed: 0 };
          stats[reminder.key].failed += 1;
          continue;
        }
        if (result.ok) {
          sentTotal += 1;
          stats[reminder.key] = stats[reminder.key] || { sent: 0, failed: 0 };
          stats[reminder.key].sent += 1;
          await markState(accessToken, docId, {
            key: reminder.key,
            date: target.date,
            sentAt: new Date().toISOString(),
          });
        } else {
          failedTotal += 1;
          stats[reminder.key] = stats[reminder.key] || { sent: 0, failed: 0 };
          stats[reminder.key].failed += 1;
          const text = result.text || "";
          if (result.status === 404 || text.includes("UNREGISTERED")) {
            const deleted = await deleteToken(accessToken, item.id);
            if (deleted) removedTotal += 1;
            tokenDead = true;
            break;
          }
          if (failedTotal <= 3) {
            console.warn(`fcm send failed: status=${result.status} ${text.slice(0, 300)}`);
          }
        }
      }
    }
  }

  return { tokens: tokens.length, cityCounts, stats, sentTotal, failedTotal, removedTotal };
}

async function main() {
  if (PREVIEW) {
    for (const reminder of REMINDERS) {
      const body = bodyForKey(reminder);
      console.log(`[${reminder.key}] ${reminder.title} :: ${body.replace(/\n/g, " / ")} :: chars=${body.length}`);
    }
    return;
  }

  const manualTitle = (process.env.INPUT_TITLE || "").trim();
  const manualBody = (process.env.INPUT_BODY || "").trim();

  /* GitHub schedule لا يلتزم كل ٥ دقائق دائمًا (يتأخر أحيانًا لعشرات الدقائق)،
     فالتشغيل الواحد يظل يفحص كل دقيقة حتى FCM_LOOP_MINUTES ثم ينتهي ويتسلم التشغيل المجدول التالي. */
  const loopMinutes = Number(process.env.FCM_LOOP_MINUTES || 0);
  const loopMs = Number.isFinite(loopMinutes) && loopMinutes > 0 ? loopMinutes * 60 * 1000 : 0;
  const deadline = loopMs ? Date.now() + loopMs : 0;

  while (true) {
    const cycleStarted = Date.now();
    try {
      const accessToken = await getCachedAccessToken();
      if (manualTitle || manualBody) {
        const tokens = await listTokens(accessToken);
        const message = {
          key: "manual",
          title: manualTitle || "إشعار تجريبي",
          body: manualBody || "اختبار الإشعارات من لِله نمضي",
          url: "/",
        };
        const result = await broadcast(accessToken, tokens, message);
        console.log(`manual send -> sent:${result.sent} failed:${result.failed} removed:${result.removed}`);
        return;
      }
      const r = await runOnce(accessToken);
      console.log(`[${new Date().toISOString()}] tokens:${r.tokens} sent:${r.sentTotal} failed:${r.failedTotal} removed:${r.removedTotal}`);
      if (r.sentTotal || r.failedTotal || r.removedTotal) {
        console.log(`cities: ${JSON.stringify(r.cityCounts)}`);
  console.log(`localOnly skipped: ${localOnlySkipped}`);
        for (const key of Object.keys(r.stats)) {
          console.log(`${key}: sent:${r.stats[key].sent} failed:${r.stats[key].failed}`);
        }
        console.log(`done: sent:${r.sentTotal} failed:${r.failedTotal} removed:${r.removedTotal}`);
      }
    } catch (error) {
      console.error(`[${new Date().toISOString()}] cycle failed: ${error && error.message ? error.message : String(error)}`);
      cachedToken = { value: "", at: 0 };
    }
    if (!loopMs) return;
    const remaining = deadline - Date.now();
    if (remaining <= 0) return;
    const wait = Math.min(60000 - (Date.now() - cycleStarted), remaining);
    await new Promise((resolve) => setTimeout(resolve, Math.max(1000, wait)));
  }
}

const isMain = process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url);
if (isMain) {
  main().catch((error) => {
    console.error(error && error.stack ? error.stack : String(error));
    process.exit(1);
  });
}
