import crypto from "node:crypto";

const PROJECT_ID = "lillah-namdi";
const SCOPES = [
  "https://www.googleapis.com/auth/firebase.messaging",
  "https://www.googleapis.com/auth/datastore",
  "https://www.googleapis.com/auth/cloud-platform",
].join(" ");
const TIMEZONE = "Asia/Aden";
const PRAYER_CITY = "Makkah";
const PRAYER_COUNTRY = "Saudi Arabia";
const PRAYER_METHOD = 4;
const WINDOW_MINUTES = 45;

const rawSecret = process.env.FIREBASE_SERVICE_ACCOUNT || "";
if (!rawSecret) {
  console.error("FIREBASE_SERVICE_ACCOUNT secret is missing");
  process.exit(1);
}
let serviceAccount;
try {
  serviceAccount = JSON.parse(rawSecret);
} catch (error) {
  console.error("FIREBASE_SERVICE_ACCOUNT is not valid JSON");
  process.exit(1);
}
if (!serviceAccount.client_email || !serviceAccount.private_key) {
  console.error("FIREBASE_SERVICE_ACCOUNT is missing client_email or private_key");
  process.exit(1);
}

const REMINDERS = [
  { key: "fajr", type: "prayer", prayer: "Fajr", offset: 0, title: "صلاة الفجر", body: "حان الآن وقت صلاة الفجر 🌅", url: "/prayer" },
  { key: "dhuhr", type: "prayer", prayer: "Dhuhr", offset: 0, title: "صلاة الظهر", body: "حان الآن وقت صلاة الظهر", url: "/prayer" },
  { key: "asr", type: "prayer", prayer: "Asr", offset: 0, title: "صلاة العصر", body: "حان الآن وقت صلاة العصر", url: "/prayer" },
  { key: "maghrib", type: "prayer", prayer: "Maghrib", offset: 0, title: "صلاة المغرب", body: "حان الآن وقت صلاة المغرب 🌇", url: "/prayer" },
  { key: "isha", type: "prayer", prayer: "Isha", offset: 0, title: "صلاة العشاء", body: "حان الآن وقت صلاة العشاء", url: "/prayer" },
  { key: "wirdMorning", type: "fixed", time: "05:30", title: "ورد الصباح", body: "حان وقت ورد الصباح — قُم معي لله نمضي", url: "/wird" },
  { key: "wirdEvening", type: "fixed", time: "17:30", title: "ورد اليوم", body: "حان وقت ورد اليوم", url: "/wird" },
  { key: "wake", type: "prayer", prayer: "Fajr", offset: -15, title: "أذكار الاستيقاظ", body: "قبل الفجر — حان وقت أذكار الاستيقاظ 🌙", url: "/adhkar?cat=wake" },
  { key: "morning", type: "prayer", prayer: "Fajr", offset: 20, title: "أذكار الصباح", body: "حان وقت أذكار الصباح 🌿", url: "/adhkar?cat=morning" },
  { key: "evening", type: "prayer", prayer: "Asr", offset: 15, title: "أذكار المساء", body: "حان وقت أذكار المساء 🌆", url: "/adhkar?cat=evening" },
  { key: "sleep", type: "fixed", time: "21:30", title: "أذكار النوم", body: "حان وقت أذكار النوم 🌙", url: "/adhkar?cat=sleep" },
  { key: "schedule", type: "fixed", time: "22:00", title: "تذكير الجدول", body: "تذكير: راجع جدولك واكتب ما تريد إنجازه", url: "/checkin" },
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
  const now = Math.floor(Date.now() / 1000);
  const header = base64url(JSON.stringify({ alg: "RS256", typ: "JWT" }));
  const claim = base64url(JSON.stringify({
    iss: serviceAccount.client_email,
    scope: SCOPES,
    aud: "https://oauth2.googleapis.com/token",
    iat: now,
    exp: now + 3600,
  }));
  const unsigned = `${header}.${claim}`;
  const signature = crypto.createSign("RSA-SHA256").update(unsigned).sign(serviceAccount.private_key);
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
      const docToken = doc.fields && doc.fields.token && doc.fields.token.stringValue;
      const id = decodeURIComponent((doc.name || "").split("/").pop() || "");
      const token = docToken || id;
      if (token && token.length > 50 && token !== "__probe__") tokens.push({ token, id });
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

function adenNow(date = new Date()) {
  const formatter = new Intl.DateTimeFormat("en-CA", {
    timeZone: TIMEZONE,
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
  return {
    date: `${parts.year}-${parts.month}-${parts.day}`,
    minutes: Number(parts.hour) * 60 + Number(parts.minute),
    clock: `${parts.hour}:${parts.minute}`,
  };
}

function parseClock(value) {
  const match = /(\d{1,2}):(\d{2})/.exec(String(value || ""));
  if (!match) return null;
  return Number(match[1]) * 60 + Number(match[2]);
}

async function fetchPrayerTimings(adenDate) {
  const [year, month, day] = adenDate.split("-");
  const url = `https://api.aladhan.com/v1/timingsByCity/${day}-${month}-${year}?city=${encodeURIComponent(PRAYER_CITY)}&country=${encodeURIComponent(PRAYER_COUNTRY)}&method=${PRAYER_METHOD}`;
  const response = await fetch(url);
  if (!response.ok) throw new Error(`aladhan failed: ${response.status}`);
  const data = await response.json();
  const timings = data && data.data && data.data.timings;
  if (!timings) throw new Error("aladhan returned no timings");
  return timings;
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

async function main() {
  const accessToken = await getAccessToken();
  const tokens = await listTokens(accessToken);
  console.log(`pushTokens: ${tokens.length}`);

  const manualTitle = (process.env.INPUT_TITLE || "").trim();
  const manualBody = (process.env.INPUT_BODY || "").trim();
  if (manualTitle || manualBody) {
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

  const now = adenNow();
  console.log(`Aden time: ${now.date} ${now.clock}`);

  let timings = null;
  try {
    timings = await fetchPrayerTimings(now.date);
  } catch (error) {
    console.warn(`prayer timings unavailable: ${error.message}`);
  }

  const due = [];
  for (const reminder of REMINDERS) {
    let target = null;
    if (reminder.type === "fixed") {
      target = parseClock(reminder.time);
    } else if (reminder.type === "prayer" && timings) {
      const base = parseClock(timings[reminder.prayer]);
      if (base !== null) target = base + reminder.offset;
    }
    if (target === null) continue;
    if (now.minutes >= target && now.minutes < target + WINDOW_MINUTES) {
      due.push(reminder);
    }
  }

  if (!due.length) {
    console.log("no reminder due at this time");
    return;
  }

  for (const reminder of due) {
    const docId = `${now.date}_${reminder.key}`;
    if (await stateExists(accessToken, docId)) {
      console.log(`${reminder.key}: already sent today`);
      continue;
    }
    if (!tokens.length) {
      console.log(`${reminder.key}: no tokens yet`);
      continue;
    }
    const result = await broadcast(accessToken, tokens, {
      key: reminder.key,
      title: reminder.title,
      body: reminder.body,
      url: reminder.url,
    });
    console.log(`${reminder.key}: sent:${result.sent} failed:${result.failed} removed:${result.removed}`);
    if (result.sent > 0) {
      await markState(accessToken, docId, { key: reminder.key, date: now.date, sentAt: new Date().toISOString() });
    }
  }
}

main().catch((error) => {
  console.error(error && error.stack ? error.stack : String(error));
  process.exit(1);
});
