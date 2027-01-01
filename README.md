# Country World AI — Automated Countryballs & History Shorts Studio

A production-grade, automated 9:16 YouTube Shorts production platform powered by Gemini, Natural Earth + Historical Basemaps GeoJSON, authentic SVG flags, neural TTS + word-level captions, original audio synthesis, FFmpeg 7.1 native rendering (720p–4K, 24–120 FPS), and official YouTube Data API v3 OAuth 2.0 uploading.

## Quick Start

1. Install dependencies (already installed if running in this environment):
   ```powershell
   pip install -r requirements.txt
   ```
2. Configure your Gemini API key (either via `.env` or inside **Settings & Connections** in the UI):
   ```powershell
   copy .env.example .env
   # Add GEMINI_API_KEY=...
   ```
3. Launch the studio:
   ```powershell
   python run.py
   ```
4. Open `http://localhost:8000` in your browser, select **Resolution** & **FPS**, and press **GENERATE VIDEO**.

## Vercel

Vercel serves the studio UI and lightweight API only. Video generation and retry endpoints are explicitly disabled there because the renderer exceeds Vercel's function bundle limit and requires a durable background worker. Runtime state uses temporary `/tmp` storage, so settings and secrets may not persist across function instances. Use a persistent host with durable storage and a worker process for video generation, project history, and downloads. Full local installations continue to use `requirements.txt`; the `studio` optional dependency group in `pyproject.toml` lists the renderer dependencies omitted from Vercel.

## API Keys, Credits & External Services

- **Zero-API-Key Mode (Enabled by Default)**:
  - Press **GENERATE VIDEO** immediately with **no API key required**!
  - Uses the **Built-in Countryballs & Wikipedia History Engine**, **Natural Earth 50m + 15 Historical Basemaps**, **278 SVG Flags projected onto 3D spherical Countryballs**, **Microsoft Edge Neural Voices**, **Original Procedural Studio Synth & Foley Audio**, **MyMemory key-free dubbing translation**, and **FFmpeg 7.1 native rendering (720p–4K, 24–120 FPS)**.
- **Gemini API Key (`GEMINI_API_KEY`) — Optional Upgrade**:
  - Unlocks live `gemini-helium` LLM topic invention + Google Search grounding, plus Paid-tier `gemini-3.8-flash-tts`, `gemini-nano-banana-3` backdrops, and `lyria-4` ($0.10/song) AI music.
- **YouTube Data API v3 OAuth 2.0 — Optional (for Auto Upload)**:
  - Create an OAuth 2.0 Web Client in Google Cloud Console with redirect URI `http://localhost:8000/api/youtube/oauth/callback`.
  - Upload `client_secrets.json` in **Settings & Connections** and click **Connect YouTube**.
  - Default upload visibility is **PRIVATE** until you explicitly select Unlisted or Public.
