import re
p = ".github/scripts/send-fcm.mjs"
s = open(p, encoding="utf-8").read()

old_def = '  schedule: { enabled: true, mode: "fixed", time: "22:00" },\n  qiyam: { enabled: true, mode: "lastThird", time: "" },\n};'
new_def = '  schedule: { enabled: true, mode: "fixed", time: "22:00" },\n  qiyam: { enabled: true, mode: "lastThird", time: "" },\n  ayah: { enabled: true, mode: "fixed", time: "07:00" },\n  hadith: { enabled: true, mode: "fixed", time: "12:30" },\n  dhikr: { enabled: true, mode: "fixed", time: "16:30" },\n};'
assert old_def in s
s = s.replace(old_def, new_def, 1)
out = []
for line in s.split("\n"):
    if any(k in line for k in ['{ key: "wake"', '{ key: "morning"', '{ key: "evening"', '{ key: "sleep"']):
        line = re.sub(r', body: "[^"]*"', '', line)
    out.append(line)
s = "\n".join(out)
i = s.index('const REMINDERS = [')
j = s.index('\n];', i)
added = ('\n  { key: "ayah", setting: "ayah", type: "fixed", time: "07:00", title: "آية اليوم", url: "/" },'
         '\n  { key: "hadith", setting: "hadith", type: "fixed", time: "12:30", title: "حديث اليوم", url: "/" },'
         '\n  { key: "dhikr", setting: "dhikr", type: "fixed", time: "16:30", title: "ذكر اليوم", url: "/" },')
s = s[:j] + added + s[j:]
s = s.replace('async function getAccessToken() {\n  const now = Math.floor(Date.now() / 1000);', 'async function getAccessToken() {\n  const account = loadServiceAccount();\n  const now = Math.floor(Date.now() / 1000);', 1)
s = s.replace('iss: serviceAccount.client_email,', 'iss: account.client_email,', 1)
s = s.replace('.sign(serviceAccount.private_key)', '.sign(account.private_key)', 1)
old_main = 'async function main() {\n  const accessToken = await getAccessToken();\n  const tokens = await listTokens(accessToken);\n  console.log(`pushTokens: ${tokens.length}`);'
new_main = '''async function main() {
  if (PREVIEW) {
    for (const reminder of REMINDERS) {
      const body = bodyForKey(reminder);
      console.log(`[${reminder.key}] ${reminder.title} :: ${body.replace(/\\n/g, " / ")} :: chars=${body.length}`);
    }
    return;
  }
  const accessToken = await getAccessToken();
  const tokens = await listTokens(accessToken);
  console.log(`pushTokens: ${tokens.length}`);'''
assert old_main in s
s = s.replace(old_main, new_main, 1)
assert 'body: reminder.body,' in s
s = s.replace('body: reminder.body,', 'body: bodyForKey(reminder),', 1)
old_tail = 'main().catch((error) => {\n  console.error(error && error.stack ? error.stack : String(error));\n  process.exit(1);\n});'
new_tail = '''const isMain = process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url);
if (isMain) {
  main().catch((error) => {
    console.error(error && error.stack ? error.stack : String(error));
    process.exit(1);
  });
}'''
assert old_tail in s
s = s.replace(old_tail, new_tail, 1)
open(p, "w", encoding="utf-8").write(s)
print("patched", p)
