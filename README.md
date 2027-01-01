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

## Vercel + Render Deployment

Vercel hosts the public studio UI and a small API gateway. Render runs the full renderer and stores projects on its persistent disk. The Render service must be deployed and connected before generation works; the Vercel UI alone is not a rendering service.

1. In Render, create a Blueprint from this repository and review the service and 10 GB disk shown in `render.yaml`. The blueprint uses the `1c-2g` plan (about $25/month for compute plus about $2.50/month for the disk, before tax or plan changes). Do not deploy unless that cost is acceptable.
2. Set a long, random `RENDER_PROXY_TOKEN` in Render. Set the exact same value in Vercel, and set Vercel's `RENDER_BACKEND_URL` to the HTTPS URL Render assigns to the service. Keep both values private; do not commit them.
3. Deploy the Vercel project from this repository. Vercel's environment variables must be present for Production (and Preview if those deployments should connect) before redeploying.
4. Confirm Render's `/api/health` responds, then open the Vercel URL and verify the backend status and a short render.

Public mode is enabled by the Render blueprint. It disables YouTube/account integrations, dubbing, and paid AI engines. It allows up to 3 jobs per network and 5 jobs total per rolling 24 hours, with at most 2 queued or running; videos are limited to 60 seconds, 720p/1080p, and 24/30 FPS. Generated projects and media are public to visitors of the studio. The Vercel gateway fails closed when its Render URL or token is missing. Full local installations continue to use `requirements.txt`; Vercel only installs the small gateway dependencies from `pyproject.toml`.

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
