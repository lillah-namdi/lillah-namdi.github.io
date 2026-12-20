import crypto from "node:crypto";

const PROJECT = "lillah-namdi";
const SITE = "lillah-namdi";
const SCOPES = [
  "https://www.googleapis.com/auth/firebase",
  "https://www.googleapis.com/auth/cloud-platform",
].join(" ");

const raw = process.env.FIREBASE_SERVICE_ACCOUNT || "";
if (!raw) {
  console.error("FIREBASE_SERVICE_ACCOUNT secret is missing");
  process.exit(1);
}
let sa;
try {
  sa = JSON.parse(raw);
} catch (error) {
  console.error("FIREBASE_SERVICE_ACCOUNT is not valid JSON");
  process.exit(1);
}
if (!sa.client_email || !sa.private_key) {
  console.error("FIREBASE_SERVICE_ACCOUNT is missing client_email or private_key");
  process.exit(1);
}

function b64url(input) {
  return Buffer.from(input).toString("base64").replace(/=/g, "").replace(/\+/g, "-").replace(/\//g, "_");
}

async function getAccessToken() {
  const now = Math.floor(Date.now() / 1000);
  const header = b64url(JSON.stringify({ alg: "RS256", typ: "JWT" }));
  const claim = b64url(JSON.stringify({
    iss: sa.client_email,
    scope: SCOPES,
    aud: "https://oauth2.googleapis.com/token",
    iat: now,
    exp: now + 3600,
  }));
  const unsigned = `${header}.${claim}`;
  const signature = crypto.createSign("RSA-SHA256").update(unsigned).sign(sa.private_key);
  const assertion = `${unsigned}.${b64url(signature)}`;
  const response = await fetch("https://oauth2.googleapis.com/token", {
    method: "POST",
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
    body: new URLSearchParams({ grant_type: "urn:ietf:params:oauth:grant-type:jwt-bearer", assertion }),
  });
  const text = await response.text();
  if (!response.ok) throw new Error(`oauth token failed: ${response.status} ${text.slice(0, 400)}`);
  const data = JSON.parse(text);
  if (!data.access_token) throw new Error("oauth token response has no access_token");
  return data.access_token;
}

async function call(token, method, url, body) {
  const response = await fetch(url, {
    method,
    headers: {
      Authorization: `Bearer ${token}`,
      "Content-Type": "application/json",
    },
    body: body ? JSON.stringify(body) : undefined,
  });
  const text = await response.text();
  let json = null;
  try { json = JSON.parse(text); } catch (error) {}
  return { ok: response.ok, status: response.status, json, text };
}

async function main() {
  const token = await getAccessToken();
  const base = `https://firebasehosting.googleapis.com/v1beta1/projects/${PROJECT}`;
  const listed = await call(token, "GET", `${base}/sites?pageSize=100`);
  if (listed.ok) {
    const sites = (listed.json && listed.json.sites) || [];
    console.log("hosting sites: " + sites.map((s) => (s.name || "").split("/").pop()).join(", "));
    if (sites.some((s) => (s.name || "").split("/").pop() === SITE)) {
      console.log("hosting site exists: " + SITE);
      return;
    }
  } else {
    console.log(`list sites failed: ${listed.status} ${listed.text.slice(0, 500)}`);
  }
  const created = await call(token, "POST", `${base}/sites?siteId=${encodeURIComponent(SITE)}`, {});
  if (created.ok) {
    console.log("created hosting site " + SITE);
  } else if (created.status === 409) {
    console.log("hosting site already exists: " + SITE);
  } else {
    console.error(`create hosting site failed: ${created.status} ${created.text.slice(0, 600)}`);
    process.exit(1);
  }
}

main().catch((error) => {
  console.error(error && error.stack ? error.stack : String(error));
  process.exit(1);
});
