// Lightweight zero-dependency Node.js Serverless TTS endpoint for Vercel
// Synthesizes natural spoken English (or dubbed language) audio as audio/mpeg

function chunkText(text, maxLen = 175) {
  const clean = String(text || "").replace(/\s+/g, " ").trim();
  if (!clean) return [];
  if (clean.length <= maxLen) return [clean];
  const words = clean.split(" ");
  const chunks = [];
  let cur = "";
  for (const w of words) {
    if ((cur ? cur.length + 1 : 0) + w.length <= maxLen) {
      cur = cur ? `${cur} ${w}` : w;
    } else {
      if (cur) chunks.push(cur);
      cur = w.slice(0, maxLen);
    }
  }
  if (cur) chunks.push(cur);
  return chunks;
}

export default async function handler(req, res) {
  res.setHeader("Access-Control-Allow-Origin", "*");
  res.setHeader("Access-Control-Allow-Methods", "GET, POST, OPTIONS");
  res.setHeader("Access-Control-Allow-Headers", "Content-Type");
  if (req.method === "OPTIONS") {
    return res.status(204).end();
  }

  let text = "";
  let lang = "en";
  if (req.method === "POST") {
    const body = typeof req.body === "string" ? JSON.parse(req.body || "{}") : (req.body || {});
    text = body.text || "";
    lang = body.lang || "en";
  } else {
    text = req.query?.text || "";
    lang = req.query?.lang || "en";
  }

  const safeLang = String(lang).replace(/[^a-zA-Z-]/g, "").slice(0, 10) || "en";
  const chunks = chunkText(text, 175);
  if (!chunks.length) {
    return res.status(400).json({ error: "Missing text parameter" });
  }

  try {
    const buffers = [];
    for (const chunk of chunks) {
      const url = `https://translate.google.com/translate_tts?ie=UTF-8&client=tw-ob&tl=${encodeURIComponent(safeLang)}&q=${encodeURIComponent(chunk)}`;
      const r = await fetch(url, {
        headers: {
          "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
          "Referer": "https://translate.google.com/",
        },
      });
      if (!r.ok) {
        return res.status(502).json({ error: `Upstream TTS returned ${r.status}` });
      }
      const ab = await r.arrayBuffer();
      buffers.push(Buffer.from(ab));
    }

    const combined = Buffer.concat(buffers);
    res.setHeader("Content-Type", "audio/mpeg");
    res.setHeader("Cache-Control", "public, max-age=86400, s-maxage=86400");
    return res.status(200).send(combined);
  } catch (err) {
    return res.status(502).json({ error: String(err?.message || err) });
  }
}
