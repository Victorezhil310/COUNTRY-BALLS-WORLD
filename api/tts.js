// Vercel Serverless TTS Endpoint with Microsoft Edge Neural Male Voices + Google TTS Fallback
import { MsEdgeTTS, OUTPUT_FORMAT } from "msedge-tts";

const MALE_VOICES = [
  "en-US-GuyNeural",
  "en-US-AndrewNeural",
  "en-US-BrianNeural",
  "en-GB-RyanNeural",
  "en-AU-WilliamNeural",
];

const TONE_PROSODY = {
  angry: { rate: "+10%", pitch: "+6Hz" },
  funny: { rate: "+11%", pitch: "+8Hz" },
  excited: { rate: "+9%", pitch: "+5Hz" },
  dramatic: { rate: "-3%", pitch: "-6Hz" },
  neutral: { rate: "+4%", pitch: "+0Hz" },
};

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

async function synthesizeEdgeMale(text, voice, tone) {
  const safeVoice = MALE_VOICES.includes(voice) ? voice : MALE_VOICES[0];
  const prosody = TONE_PROSODY[tone] || TONE_PROSODY.excited;
  const tts = new MsEdgeTTS();
  await tts.setMetadata(safeVoice, OUTPUT_FORMAT.AUDIO_24KHZ_48KBITRATE_MONO_MP3);

  return await new Promise((resolve, reject) => {
    const timer = setTimeout(() => {
      try { tts.close(); } catch {}
      reject(new Error("Edge TTS timeout"));
    }, 5500);

    try {
      const { audioStream } = tts.toStream(text, {
        rate: prosody.rate,
        pitch: prosody.pitch,
      });
      const chunks = [];
      audioStream.on("data", (d) => chunks.push(d));
      audioStream.on("end", () => {
        clearTimeout(timer);
        try { tts.close(); } catch {}
        const buf = Buffer.concat(chunks);
        if (buf.length < 200) reject(new Error("Empty Edge TTS audio"));
        else resolve(buf);
      });
      audioStream.on("error", (err) => {
        clearTimeout(timer);
        try { tts.close(); } catch {}
        reject(err);
      });
    } catch (err) {
      clearTimeout(timer);
      try { tts.close(); } catch {}
      reject(err);
    }
  });
}

async function synthesizeGoogleFallback(text, lang) {
  const safeLang = String(lang || "en").replace(/[^a-zA-Z-]/g, "").slice(0, 10) || "en";
  const chunks = chunkText(text, 175);
  const buffers = [];
  for (const chunk of chunks) {
    const url = `https://translate.google.com/translate_tts?ie=UTF-8&client=tw-ob&tl=${encodeURIComponent(safeLang)}&q=${encodeURIComponent(chunk)}`;
    const r = await fetch(url, {
      headers: {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
        "Referer": "https://translate.google.com/",
      },
    });
    if (!r.ok) throw new Error(`Google TTS HTTP ${r.status}`);
    buffers.push(Buffer.from(await r.arrayBuffer()));
  }
  return Buffer.concat(buffers);
}

export default async function handler(req, res) {
  res.setHeader("Access-Control-Allow-Origin", "*");
  res.setHeader("Access-Control-Allow-Methods", "GET, POST, OPTIONS");
  res.setHeader("Access-Control-Allow-Headers", "Content-Type");
  if (req.method === "OPTIONS") return res.status(204).end();

  let text = "";
  let lang = "en";
  let voice = "en-US-GuyNeural";
  let tone = "excited";

  if (req.method === "POST") {
    const body = typeof req.body === "string" ? JSON.parse(req.body || "{}") : (req.body || {});
    text = body.text || "";
    lang = body.lang || "en";
    voice = body.voice || voice;
    tone = body.tone || tone;
  } else {
    text = req.query?.text || "";
    lang = req.query?.lang || "en";
    voice = req.query?.voice || voice;
    tone = req.query?.tone || tone;
  }

  const clean = String(text || "").replace(/\s+/g, " ").trim().slice(0, 600);
  if (!clean) return res.status(400).json({ error: "Missing text parameter" });

  try {
    let audioBuf;
    let engineUsed = "edge_male";
    if (String(lang).startsWith("en")) {
      try {
        audioBuf = await synthesizeEdgeMale(clean, voice, tone);
      } catch {
        engineUsed = "google_fallback";
        audioBuf = await synthesizeGoogleFallback(clean, lang);
      }
    } else {
      engineUsed = "google_lang";
      audioBuf = await synthesizeGoogleFallback(clean, lang);
    }

    res.setHeader("Content-Type", "audio/mpeg");
    res.setHeader("X-TTS-Engine", engineUsed);
    res.setHeader("Cache-Control", "public, max-age=86400, s-maxage=86400");
    return res.status(200).send(audioBuf);
  } catch (err) {
    return res.status(502).json({ error: String(err?.message || err) });
  }
}
