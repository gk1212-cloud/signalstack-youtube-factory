# SignalStack — Autonomous Dual-Track YouTube Factory (\$0, No LLM Required)

Two **completely separate, autonomous pipelines** running free on **GitHub Actions**, uploading directly to **YouTube** via the official YouTube Data API v3, with **zero overlap** between Long-Form Videos and Shorts.

## Two Independent Tracks (Separate Workflows, Topics, State & Artifacts)

| Track | Workflow | Format | Parts / Series | Schedule | State Memory | Output Folder |
|---|---|---|---|---|---|---|
| **Long-Form Video** | [longform_video_factory.yml](.github/workflows/longform_video_factory.yml) | `16:9` (`1280×720`) | **5 Parts** (exceeds 4 parts! Deep 8-scene episodes) | Daily **`22:45 UTC`** (`5:45 PM EST` / `2:45 PM PST` / `4:15 AM IST`) | `state/longform_state.json` | `output/longform/` |
| **Shorts Series** | [shorts_factory.yml](.github/workflows/shorts_factory.yml) | `9:16` (`720×1280`) | **3 Parts** (punchy part-by-part vertical scripted series) | Daily **`19:30 UTC`** (`2:30 PM EST` / `11:30 AM PST` / `1:00 AM IST`) | `state/shorts_state.json` | `output/shorts/` |

**Cross-Track Topic Isolation:** Each track reads the other track's state file read-only and excludes its active & completed topics — so **Long-Form Videos and Shorts ALWAYS cover DIFFERENT topics**!

**Alternating Turn Baton (`state/turn_controller.json`):**
Both workflows stay completely separate, coordinated by one tiny baton:
1. **Shorts Story A:** `Part 1/3` → `Part 2/3` → `Part 3/3` *(story complete → baton flips to `longform`!)*
2. **Long-Form Video:** **1 episode** (`Ep. 1/5`, on a DIFFERENT topic → baton immediately flips back to `shorts`!)
3. **Shorts Story B:** `Part 1/3` → `Part 2/3` → `Part 3/3` *(story complete → baton flips to `longform`!)*
4. **Long-Form Video:** **1 episode** (`Ep. 2/5` → baton flips back to `shorts`!) — *repeats forever!*

*(Pass `force_run: true` in GitHub Actions or `--force` in CLI to run either track immediately out of turn.)*

## Autonomous Channel Agent Brain (`brain/`)
- **Free Live Research** (`brain/live_researcher.py`): pulls fresh topics beyond history from Wikipedia, Reddit (`r/psychology`, `r/explainlikeimfive`, `r/todayilearned`, `r/science`, `r/technology`, `r/Economics`), Hacker News & Google Trends US.
- **Human-Like Channel Manager** (`brain/channel_agent.py`): rotates 8 hook archetypes, drafts 5-part escalating long-form arcs or 3-part punchy Shorts arcs, and runs a `/100` self-critique pass.
- **Multi-Voice Character Cast Director** (`brain/character_director.py` + `renderer/character_engine.html`): Alex, Sam, Dr. Maya & Exec act out every video in distinct free neural US voices with lip-sync, gestures, speech bubbles & dynamic boards.
- **4-Tier Algorithmic SEO Engine** (`brain/seo_engine.py`): mines live US YouTube autocomplete, packs tags under 500 chars & scores SEO `/100`.
- **UCB1 Learning Loop** (`brain/algo_brain.py` + `uploader/analytics_sync.py`): pulls real YouTube views/likes/comments and adapts future niche/style/hook selection automatically.

## Connect GitHub → YouTube (One-Time 5-Minute Setup)
Google requires your personal consent screen to authorize uploads to your YouTube channel:
1. Open [Google Cloud Console](https://console.cloud.google.com/) (free, no billing card required) → create a project → enable **YouTube Data API v3**.
2. Go to **APIs & Services → OAuth consent screen** → External → add your Gmail as a **Test User**.
3. Go to **Credentials → Create Credentials → OAuth client ID → Desktop app** → download JSON as `client_secret.json`.
4. Run locally:
   ```bash
   pip install google-auth-oauthlib google-api-python-client google-auth-httplib2
   python3 scripts/get_youtube_token.py
   ```
5. Open **GitHub → Settings → Secrets and variables → Actions**:
   https://github.com/gk1212-cloud/signalstack-youtube-factory/settings/secrets/actions
   Add these **3 Repository Secrets**:
   - `YOUTUBE_CLIENT_ID`
   - `YOUTUBE_CLIENT_SECRET`
   - `YOUTUBE_REFRESH_TOKEN`
6. Click **Actions → Verify YouTube Connection → Run workflow** to confirm your channel connects cleanly (costs only **1** quota unit out of 10,000 daily).
7. *(YouTube policy note)* New unaudited Google API apps default uploads to **`private`** visibility. Flip videos public in YouTube Studio while testing, or submit Google's free API compliance audit to set repo variable `YOUTUBE_PRIVACY=public`.

## Local CLI Commands
```bash
# Preview next Long-Form episode (16:9, 5-part series)
python3 scripts/jarvis.py briefing --track longform

# Preview next Short episode (9:16, 3-part series — guaranteed DIFFERENT topic!)
python3 scripts/jarvis.py briefing --track shorts

# Render locally without uploading
python3 scripts/jarvis.py run --track longform --no-upload
python3 scripts/jarvis.py run --track shorts --no-upload

# Verify YouTube OAuth connection
python3 scripts/verify_youtube_connection.py
```
