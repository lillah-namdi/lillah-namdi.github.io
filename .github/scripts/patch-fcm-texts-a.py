import re
p = ".github/scripts/send-fcm.mjs"
s = open(p, encoding="utf-8").read()
old = 'import crypto from "node:crypto";\n'
if old in s and 'import path from "node:path";' not in s:
    s = s.replace(old, old + 'import path from "node:path";\nimport { fileURLToPath } from "node:url";\n', 1)
a = s.index('const rawSecret = process.env.FIREBASE_SERVICE_ACCOUNT || "";')
b = s.index('/* إعدادات التذكيرات لكل جهاز')
loader = '''const PREVIEW = process.argv.includes("--preview") || process.env.FCM_PREVIEW === "1";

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

'''
s = s[:a] + loader + s[b:]
anchor = '/* إعدادات التذكيرات لكل جهاز'
content = '''/* نصوص الإشعارات: الذكر/النص الأصلي مع معنى مختصر. */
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
  return `${quoted}${source}\\nأي: ${item.meaning}`;
}

'''
assert anchor in s
s = s.replace(anchor, content + anchor, 1)
open(p, "w", encoding="utf-8").write(s)
print("part A ok")
