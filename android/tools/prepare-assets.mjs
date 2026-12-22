import fs from "node:fs";
import path from "node:path";

const repo = process.cwd();
const dest = path.join(repo, "android/app/src/main/assets/www");
const EXCLUDE_DIRS = new Set(["android", ".github", ".git", "results", "tmp", "inbox", "node_modules", "people", "memory", "days"]);
const ROOT_FILES = [
  "index.html",
  "manifest.webmanifest",
  "icon-192.png",
  "icon-512.png",
  "icon.svg",
  "sw.js",
  "fcm-client.js",
  "i18n.js",
  "app-perf.js",
  "firebase-messaging-sw.js",
  "favicon.ico",
];

fs.rmSync(dest, { recursive: true, force: true });
fs.mkdirSync(dest, { recursive: true });

function copyFile(absSrc, relDest) {
  const out = path.join(dest, relDest);
  fs.mkdirSync(path.dirname(out), { recursive: true });
  fs.copyFileSync(absSrc, out);
}

function copyDir(relDir) {
  const absSrc = path.join(repo, relDir);
  for (const entry of fs.readdirSync(absSrc, { withFileTypes: true })) {
    const rel = path.join(relDir, entry.name);
    if (entry.isDirectory()) copyDir(rel);
    else copyFile(path.join(repo, rel), rel);
  }
}

for (const file of ROOT_FILES) {
  const abs = path.join(repo, file);
  if (fs.existsSync(abs)) copyFile(abs, file);
}

const dirs = [];
for (const entry of fs.readdirSync(repo, { withFileTypes: true })) {
  if (!entry.isDirectory() || EXCLUDE_DIRS.has(entry.name)) continue;
  if (fs.existsSync(path.join(repo, entry.name, "index.html"))) {
    copyDir(entry.name);
    dirs.push(entry.name);
  }
}

const SHIM = "<script>(function(){try{var NativeNotification={get permission(){try{var p=(window.LillahNative&&window.LillahNative.notificationPermission)?window.LillahNative.notificationPermission():\"granted\";return p===\"denied\"?\"denied\":\"granted\";}catch(e){return \"granted\";}},requestPermission:function(){try{if(window.LillahNative&&window.LillahNative.requestNotificationPermission)window.LillahNative.requestNotificationPermission();}catch(e){}return Promise.resolve(NativeNotification.permission);}};window.Notification=NativeNotification;}catch(e){}})();</script>";

function transformHtml(relPath) {
  const abs = path.join(dest, relPath);
  let text = fs.readFileSync(abs, "utf8");
  const depth = relPath.split("/").length - 1;
  const prefix = depth === 0 ? "" : "../".repeat(depth);
  let rewrites = 0;

  function mapUrl(rest) {
    if (rest.startsWith("api/") || rest === "api") return null;
    let pathPart = rest;
    let suffix = "";
    let cut = -1;
    const q = pathPart.indexOf("?");
    const h = pathPart.indexOf("#");
    if (q >= 0) cut = q;
    if (h >= 0 && (cut < 0 || h < cut)) cut = h;
    if (cut >= 0) {
      suffix = pathPart.slice(cut);
      pathPart = pathPart.slice(0, cut);
    }
    let p = pathPart.replace(/^\/+/, "");
    while (p.endsWith("/")) p = p.slice(0, -1);
    if (!p) return prefix + "index.html" + suffix;
    const lastSeg = p.split("/").pop();
    if (lastSeg.includes(".")) return prefix + p + suffix;
    return prefix + p + "/index.html" + suffix;
  }

  function rewrite(regex) {
    text = text.replace(regex, (match, head, quote, rest) => {
      const mapped = mapUrl(rest);
      if (mapped === null) return match;
      rewrites += 1;
      return head + quote + mapped + quote;
    });
  }

  rewrite(/(\b(?:href|src|action)\s*=\s*)(["'])\/(?!\/)([^"']*)\2/g);
  rewrite(/(location\.(?:assign|replace)\(\s*)(["'])\/(?!\/)([^"']*)\2/g);
  rewrite(/(window\.open\(\s*)(["'])\/(?!\/)([^"']*)\2/g);

  if (text.includes("</head>")) {
    text = text.replace("</head>", SHIM + "\n</head>");
  } else {
    text = SHIM + "\n" + text;
  }
  fs.writeFileSync(abs, text, "utf8");
  return rewrites;
}

const htmlFiles = [];
function collectHtml(dir) {
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    const abs = path.join(dir, entry.name);
    if (entry.isDirectory()) collectHtml(abs);
    else if (entry.name.endsWith(".html")) htmlFiles.push(abs);
  }
}
collectHtml(dest);

let totalRewrites = 0;
for (const abs of htmlFiles) {
  const rel = path.relative(dest, abs).split(path.sep).join("/");
  totalRewrites += transformHtml(rel);
}

const llRoot = path.join(dest, "library-lillah");
const llDataDir = path.join(llRoot, "data");
let llConverted = 0;
let llJsonLeft = 0;
if (fs.existsSync(llDataDir)) {
  const llJsonFiles = [];
  function collectLibraryJson(dir) {
    for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
      const abs = path.join(dir, entry.name);
      if (entry.isDirectory()) collectLibraryJson(abs);
      else if (entry.name.toLowerCase().endsWith(".json")) llJsonFiles.push(abs);
    }
  }
  collectLibraryJson(llDataDir);
  for (const abs of llJsonFiles) {
    const dataPath = path.relative(llRoot, abs).split(path.sep).join("/");
    let raw = fs.readFileSync(abs, "utf8");
    if (raw.charCodeAt(0) === 0xfeff) raw = raw.slice(1);
    try {
      JSON.parse(raw);
    } catch (err) {
      throw new Error("invalid JSON in " + dataPath + ": " + err.message);
    }
    raw = raw.replace(/\u2028/g, "\\u2028").replace(/\u2029/g, "\\u2029");
    const js = "window.__llJsonp && window.__llJsonp(" + JSON.stringify(dataPath) + "," + raw + ");\n";
    fs.writeFileSync(abs.replace(/\.json$/i, ".js"), js, "utf8");
    fs.rmSync(abs, { force: true });
    llConverted += 1;
  }
  const leftover = [];
  function checkLibraryJsonLeft(dir) {
    for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
      const abs = path.join(dir, entry.name);
      if (entry.isDirectory()) checkLibraryJsonLeft(abs);
      else if (entry.name.toLowerCase().endsWith(".json")) leftover.push(abs);
    }
  }
  checkLibraryJsonLeft(llDataDir);
  llJsonLeft = leftover.length;
}
console.log(`converted ${llConverted} library-lillah JSON files to JSONP scripts (.json left in APK assets: ${llJsonLeft})`);
if (llJsonLeft) throw new Error("library-lillah JSON files still present in APK assets");

const fcmStub = path.join(dest, "fcm-client.js");
if (fs.existsSync(fcmStub)) {
  const nativeFcm = path.join(repo, "android/tools/native-fcm-shim.js");
  if (fs.existsSync(nativeFcm)) {
    fs.copyFileSync(nativeFcm, fcmStub);
    console.log("replaced assets/www/fcm-client.js with native reminder shim");
  } else {
    fs.writeFileSync(fcmStub, "/* Native app: notifications are handled by the Android service. */\n", "utf8");
  }
}

const leftovers = new Set();
const missing = new Set();
for (const abs of htmlFiles) {
  const text = fs.readFileSync(abs, "utf8");
  for (const match of text.matchAll(/(?:href|src|action)\s*=\s*["']\/(?!\/)([^"']*)["']/g)) {
    leftovers.add(match[0].slice(0, 120));
  }
  for (const match of text.matchAll(/(["'(])\/(?!\/)([A-Za-z_][^"'()\s]*)/g)) {
    const value = match[2];
    if (value.startsWith("api/") || value.startsWith("sw.js")) continue;
    leftovers.add(match[0].slice(0, 120));
  }
  for (const match of text.matchAll(/(?:href|src)\s*=\s*["']([^"']+)["']/g)) {
    const raw = match[1];
    if (!raw || raw.startsWith("#") || raw.startsWith("http") || raw.startsWith("//") || raw.startsWith("data:") || raw.startsWith("mailto:") || raw.startsWith("tel:") || raw.startsWith("javascript:")) continue;
    let target = raw.split("#")[0].split("?")[0];
    if (!target) continue;
    let resolved = path.resolve(path.dirname(abs), target);
    if (target.endsWith("/") || (fs.existsSync(resolved) && fs.statSync(resolved).isDirectory())) resolved = path.join(resolved, "index.html");
    if (!fs.existsSync(resolved)) {
      missing.add(path.relative(dest, resolved).split(path.sep).join("/"));
    }
  }
}

console.log(`copied ${dirs.length} page folders, ${htmlFiles.length} html files`);
console.log(`rewrote ${totalRewrites} root-absolute urls`);
if (leftovers.size) {
  console.log(`remaining absolute strings (${leftovers.size}):`);
  for (const item of [...leftovers].slice(0, 40)) console.log("  " + item);
}
if (missing.size) {
  console.log(`missing targets (${missing.size}):`);
  for (const item of [...missing].slice(0, 60)) console.log("  " + item);
}
console.log("index.html present:", fs.existsSync(path.join(dest, "index.html")));
