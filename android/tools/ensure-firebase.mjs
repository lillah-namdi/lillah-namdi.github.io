import crypto from "node:crypto";
import fs from "node:fs";
import path from "node:path";

const PROJECT = "lillah-namdi";
const PACKAGE = "app.lillahnamdi";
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

function sleep(ms) { return new Promise((resolve) => setTimeout(resolve, ms)); }

async function main() {
  const token = await getAccessToken();
  const base = `https://firebase.googleapis.com/v1beta1/projects/${PROJECT}`;

  const listed = await call(token, "GET", `${base}/androidApps`);
  if (!listed.ok) {
    console.error(`list androidApps failed: ${listed.status} ${listed.text.slice(0, 600)}`);
    process.exit(1);
  }
  let app = (listed.json.apps || []).find((item) => item.packageName === PACKAGE);
  if (!app) {
    console.log("no Android app for " + PACKAGE + " yet, creating it");
    const created = await call(token, "POST", `${base}/androidApps`, { packageName: PACKAGE, displayName: "لِله نمضي" });
    if (!created.ok) {
      console.error(`create androidApp failed: ${created.status} ${created.text.slice(0, 800)}`);
      process.exit(1);
    }
    for (let i = 0; i < 30 && !app; i += 1) {
      await sleep(2000);
      const again = await call(token, "GET", `${base}/androidApps`);
      if (again.ok) app = (again.json.apps || []).find((item) => item.packageName === PACKAGE);
    }
    if (!app) {
      console.error("android app not visible after create");
      process.exit(1);
    }
  }
  const appId = app.appId || (app.name || "").split("/").pop();

  let config = null;
  for (let i = 0; i < 15; i += 1) {
    config = await call(token, "GET", `${base}/androidApps/${encodeURIComponent(appId)}/config`);
    if (config.ok && config.json && config.json.configFileContents) break;
    await sleep(2000);
  }
  if (!config || !config.ok || !config.json.configFileContents) {
    console.error(`get config failed: ${config ? config.status : "?"} ${config ? config.text.slice(0, 600) : ""}`);
    process.exit(1);
  }
  const out = path.join(process.cwd(), "android/app/google-services.json");
  fs.writeFileSync(out, Buffer.from(config.json.configFileContents, "base64"));
  console.log(`google-services.json written for ${PACKAGE} (appId ${appId})`);
}

main().catch((error) => {
  console.error(error && error.stack ? error.stack : String(error));
  process.exit(1);
});
