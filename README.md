# SignalStack — JARVIS Autonomous YouTube Video Factory (\$0, No LLM)

A **100% free, code-only, USA-niche YouTube automation factory** powered by a **pure algorithmic JARVIS brain** (zero neural LLM models, zero paid API keys), scheduled free on **GitHub Actions**, with direct **YouTube Data API v3** uploads.

## Why It's Built Like JARVIS (Without Any LLM Model)
- **UCB1 Multi-Armed Bandit (`brain/algo_brain.py`)**: Balances exploiting winning USA niches, styles, and hook formulas while mathematically exploring under-tested arms.
- **US Demand Trend Radar (`brain/trend_radar.py`)**: Mines live free Google Trends US RSS, Hacker News, and YouTube Autocomplete, then ranks topics by lexical curiosity + US high-RPM affinity.
- **Genetic Hook Tournament**: Generates competing 3-second cold-open hooks, penalizes dead intros (*"welcome back"*), and picks the highest retention score.
- **Smart Series Finite State Machine (`state/series_state.json`)**:
  - **Run 1:** Generates/selects a fresh US topic → renders **Part 1**.
  - **Run 2:** Automatically continues that exact series → renders **Part 2** (with 5-second recap bridge, deeper proof, and Part 3 cliffhanger).
  - **Run 3 (Finale):** Renders **Part 3** + automatically emits a **One-Shot `9:16` Short (NO parts)** covering the whole story for cold discovery!
  - **Run 4:** Archives the topic (never repeats!) and starts a brand-new US topic as **Part 1**.
- **Executive Director (`brain/jarvis.py`)**: Runs pre-flight diagnostics, guards the free 10,000-unit daily YouTube quota, auto-queues failed/offline uploads to `state/upload_queue.json`, flags underperformers with A/B title-swap pivots, and writes `output/jarvis_briefing.md`.

## All 9 Built-In Code Video Styles
1. `history_story` — Invention & History Sagas (e.g., Steam Engine, animated pistons/gears/timeline)
2. `what_if` — Escalating "What If" domino scenarios (e.g., 30-day US grid failure)
3. `what_would_you_do` — High-stakes A/B/C dilemmas with countdown timer (huge comment velocity!)
4. `fireship` — Fast tech/coding explainers with animated IDE typing
5. `vox` — Investigative US corridor maps, charts & doc highlights
6. `3b1b` — Smooth math waves, geometry & physics systems
7. `dataviz` — Animated bar-chart races & scaling counters
8. `sysdesign` — Connected architecture node flows
9. `shorts_quiz` — High-retention vertical hooks & trivia cards

## Local Commands
```bash
# Executive briefing & next-run decision preview (no render)
python3 scripts/jarvis.py briefing

# Render locally without uploading
python3 scripts/jarvis.py run --no-upload

# Force a specific style or emit BOTH part + one-shot Short
python3 scripts/jarvis.py run --style what_would_you_do --mode both --no-upload

# Inspect algorithmic pivot recommendations
python3 scripts/jarvis.py pivot
```

## \$0 Scheduled Cloud Instance (GitHub Actions)
1. Push this folder to a **public GitHub repository** (unlimited free Actions minutes; private gets 2,000 min/month free).
2. The workflow [youtube_factory.yml](.github/workflows/youtube_factory.yml) automatically runs **every day at `16:30 UTC` (`11:30 AM EST` / `10:00 PM IST`)**—peak US YouTube viewing time.
3. After each run it:
   - Renders MP4 + `1280x720` thumbnail + synced chapters + SEO JSON
   - Uploads directly to YouTube (if OAuth secrets are set)
   - Saves workflow artifacts for 14 days
   - Commits updated `state/` memory back to git so the next run picks up **Part N+1** automatically!

## One-Time Direct YouTube Upload Setup (Free)
1. Open Google Cloud Console → create a free project (no billing needed for Data API v3) → enable **YouTube Data API v3**.
2. Create an **OAuth 2.0 Client ID** (Desktop app) and download `client_secret.json` to the repo root.
3. Run:
   ```bash
   python3 scripts/get_youtube_token.py
   ```
4. Add the 3 printed values in **GitHub Repo → Settings → Secrets and variables → Actions**:
   - `YOUTUBE_CLIENT_ID`
   - `YOUTUBE_CLIENT_SECRET`
   - `YOUTUBE_REFRESH_TOKEN`
5. *(Important YouTube caveat)* New unaudited Google API apps default uploads to **`private`** visibility. Flip videos public in YouTube Studio while testing, or submit Google's free YouTube API compliance audit to enable automatic `public` publishing.
