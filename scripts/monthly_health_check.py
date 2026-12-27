#!/usr/bin/env python3
"""Monthly Factory Health Check ("Android-style monthly update").

Runs non-destructive diagnostics across:
  1. YouTube OAuth & channel connectivity (1 API quota unit)
  2. State JSON & Turn Baton integrity
  3. YAML config validation
  4. Python syntax compilation across all modules
  5. Core brain/engine smoke test (no state mutations, no uploads)
  6. Live free research & trend feeds
  7. Runtime dependencies & FFmpeg/Edge-TTS/Playwright availability
  8. GitHub Actions 30-day workflow run audit (via GITHUB_TOKEN)
  9. Workflow deprecation & hygiene audit (e.g. Node.js 20 action pins)

Outputs:
  - Human-readable Markdown scorecard to stdout and $GITHUB_STEP_SUMMARY
  - Optional JSON + Markdown report files in --output-dir
  - Sets GitHub Actions outputs (has_critical, has_warnings, overall_status, report_month)
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import py_compile
import re
import shutil
import sys
import urllib.error
import urllib.request
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

PASS = "PASS"
WARN = "WARN"
FAIL = "FAIL"
SKIP = "SKIP"

STATUS_ICON = {
    PASS: "✅",
    WARN: "⚠️",
    FAIL: "❌",
    SKIP: "⏭️",
}


@dataclass
class CheckResult:
    category: str
    name: str
    status: str
    summary: str
    details: str = ""
    fix_hint: str = ""


def _utc_now() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


def _parse_iso(ts: str | None) -> dt.datetime | None:
    if not ts:
        return None
    try:
        return dt.datetime.fromisoformat(ts.replace("Z", "+00:00"))
    except ValueError:
        return None


def _http_get(url: str, timeout: int = 12, headers: dict[str, str] | None = None) -> tuple[int, str]:
    req_headers = {"User-Agent": "SignalStack-MonthlyHealthCheck/1.0"}
    if headers:
        req_headers.update(headers)
    req = urllib.request.Request(url, headers=req_headers)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return int(resp.status), resp.read().decode("utf-8", errors="replace")


def check_youtube_oauth(skip: bool = False) -> CheckResult:
    if skip:
        return CheckResult(
            category="YouTube API",
            name="OAuth & Channel Connection",
            status=SKIP,
            summary="Skipped via --skip-youtube",
        )
    required_env = ["YOUTUBE_CLIENT_ID", "YOUTUBE_CLIENT_SECRET", "YOUTUBE_REFRESH_TOKEN"]
    missing = [k for k in required_env if not os.environ.get(k)]
    if missing:
        return CheckResult(
            category="YouTube API",
            name="OAuth & Channel Connection",
            status=FAIL,
            summary=f"Missing GitHub secrets: {', '.join(missing)}",
            fix_hint="Add the missing secrets under Repo Settings -> Secrets and variables -> Actions.",
        )
    try:
        from uploader.youtube_uploader import verify_youtube_connection

        res = verify_youtube_connection()
    except Exception as exc:  # pragma: no cover - defensive runtime check
        return CheckResult(
            category="YouTube API",
            name="OAuth & Channel Connection",
            status=FAIL,
            summary=f"OAuth check crashed: {type(exc).__name__}",
            details=str(exc),
            fix_hint="Check Google Cloud OAuth status (In production) and YOUTUBE_REFRESH_TOKEN.",
        )
    if res.get("connected"):
        title = res.get("channel_title", "unknown")
        subs = res.get("subscribers", "?")
        cid = res.get("channel_id", "unknown")
        return CheckResult(
            category="YouTube API",
            name="OAuth & Channel Connection",
            status=PASS,
            summary=f"Connected to {title} ({subs} subs, id={cid})",
        )
    err = res.get("error") or json.dumps(res)
    return CheckResult(
        category="YouTube API",
        name="OAuth & Channel Connection",
        status=FAIL,
        summary="YouTube OAuth connection failed",
        details=str(err)[:300],
        fix_hint="Confirm OAuth app is In production on Google Auth Audience, then refresh YOUTUBE_REFRESH_TOKEN.",
    )


def check_configs() -> list[CheckResult]:
    results: list[CheckResult] = []
    try:
        import yaml
    except ImportError:
        return [
            CheckResult(
                category="Config",
                name="YAML Parser",
                status=FAIL,
                summary="PyYAML is not installed",
                fix_hint="Install requirements.txt",
            )
        ]

    for rel in ("config/factory_config.yaml", "config/styles.yaml"):
        path = ROOT / rel
        if not path.exists():
            results.append(CheckResult("Config", rel, FAIL, "Missing configuration file"))
            continue
        try:
            data = yaml.safe_load(path.read_text(encoding="utf-8"))
            if not isinstance(data, dict):
                results.append(CheckResult("Config", rel, FAIL, "YAML root is not a mapping"))
                continue
            extra = []
            if rel.endswith("factory_config.yaml"):
                tracks = list((data.get("tracks") or {}).keys())
                niches = len(data.get("niches") or [])
                privacy = (data.get("youtube") or {}).get("default_privacy", "unknown")
                extra.append(f"tracks={tracks}, niches={niches}, privacy={privacy}")
                if privacy != "public":
                    results.append(
                        CheckResult(
                            "Config",
                            "Default Upload Privacy",
                            WARN,
                            f"default_privacy is '{privacy}' (expected 'public')",
                            fix_hint="Check config/factory_config.yaml if public uploads are intended.",
                        )
                    )
            else:
                extra.append(f"styles={len(data.get('styles', data))}")
            results.append(CheckResult("Config", rel, PASS, "; ".join(extra)))
        except Exception as exc:
            results.append(CheckResult("Config", rel, FAIL, f"Invalid YAML: {exc}"))
    return results


def check_state_files() -> list[CheckResult]:
    results: list[CheckResult] = []
    now = _utc_now()
    loaded: dict[str, Any] = {}

    schemas = {
        "state/longform_state.json": ["track", "active_series", "completed_topics", "style_queue", "run_count"],
        "state/shorts_state.json": ["track", "active_series", "completed_topics", "style_queue", "run_count"],
        "state/turn_controller.json": [
            "next_turn",
            "shorts_stories_completed",
            "longform_videos_generated",
            "turn_history",
        ],
        "state/analytics_memory.json": ["niche_scores", "style_scores", "hook_scores", "videos"],
        "state/jarvis_log.json": ["quota_by_date", "decisions", "pivots"],
    }

    for rel, required_keys in schemas.items():
        path = ROOT / rel
        if not path.exists():
            results.append(CheckResult("State", rel, FAIL, "Missing state file"))
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except Exception as exc:
            results.append(CheckResult("State", rel, FAIL, f"Corrupt JSON: {exc}"))
            continue
        loaded[rel] = data
        missing = [k for k in required_keys if k not in data]
        if missing:
            results.append(CheckResult("State", rel, FAIL, f"Missing keys: {', '.join(missing)}"))
            continue
        results.append(CheckResult("State", rel, PASS, "Valid JSON and schema"))

    # Turn baton sanity
    baton = loaded.get("state/turn_controller.json")
    if isinstance(baton, dict):
        next_turn = baton.get("next_turn")
        if next_turn not in ("shorts", "longform"):
            results.append(
                CheckResult(
                    "State",
                    "Turn Baton Value",
                    FAIL,
                    f"Unexpected next_turn='{next_turn}' (must be 'shorts' or 'longform')",
                )
            )
        else:
            updated = _parse_iso(baton.get("updated_utc"))
            age_days = (now - updated).total_seconds() / 86400.0 if updated else None
            msg = (
                f"next_turn={next_turn}, "
                f"shorts_done={baton.get('shorts_stories_completed', 0)}, "
                f"longform_done={baton.get('longform_videos_generated', 0)}"
            )
            if age_days is not None and age_days > 7:
                results.append(
                    CheckResult(
                        "State",
                        "Turn Baton Freshness",
                        WARN,
                        f"Baton has not advanced in {age_days:.1f} days ({msg})",
                        fix_hint="Check recent workflow runs to ensure scheduled jobs are running.",
                    )
                )
            else:
                age_str = f", updated {age_days:.1f}d ago" if age_days is not None else ""
                results.append(CheckResult("State", "Turn Baton Freshness", PASS, msg + age_str))

    # Cross-track isolation check
    lf = (loaded.get("state/longform_state.json") or {}).get("active_series") or {}
    sh = (loaded.get("state/shorts_state.json") or {}).get("active_series") or {}
    if lf and sh and lf.get("topic_id") and lf.get("topic_id") == sh.get("topic_id"):
        results.append(
            CheckResult(
                "State",
                "Cross-Track Topic Isolation",
                WARN,
                f"Both tracks share active topic_id '{lf.get('topic_id')}'",
                fix_hint="Verify GrowthAgent cross-track exclusion.",
            )
        )
    else:
        results.append(
            CheckResult(
                "State",
                "Cross-Track Topic Isolation",
                PASS,
                f"Distinct topics (longform={lf.get('topic_id') or 'none'}, shorts={sh.get('topic_id') or 'none'})",
            )
        )

    # Active series bounds
    for rel, label in (
        ("state/longform_state.json", "Long-Form Active Series"),
        ("state/shorts_state.json", "Shorts Active Series"),
    ):
        series = (loaded.get(rel) or {}).get("active_series")
        if not series:
            continue
        last_part = int(series.get("last_completed_part", 0) or 0)
        total_parts = int(series.get("total_parts", 0) or 0)
        if total_parts <= 0 or last_part < 0 or last_part > total_parts:
            results.append(
                CheckResult(
                    "State",
                    label,
                    FAIL,
                    f"Invalid part counter: {last_part}/{total_parts}",
                )
            )
        else:
            results.append(
                CheckResult(
                    "State",
                    label,
                    PASS,
                    f"Part {last_part}/{total_parts} — {series.get('title', 'untitled')[:60]}",
                )
            )

    # Recent upload check in analytics_memory.json
    am = loaded.get("state/analytics_memory.json")
    if isinstance(am, dict):
        videos = am.get("videos") or []
        uploaded = [v for v in videos if v.get("youtube_video_id")]
        if uploaded:
            latest = uploaded[-1]
            ts = _parse_iso(latest.get("created_utc"))
            age_days = (now - ts).total_seconds() / 86400.0 if ts else None
            if age_days is not None and age_days > 10:
                results.append(
                    CheckResult(
                        "State",
                        "Recent YouTube Upload",
                        WARN,
                        f"Last recorded upload was {age_days:.1f} days ago ({latest.get('youtube_video_id')})",
                        fix_hint="Check Shorts & Long-Form GitHub Actions logs for upload failures.",
                    )
                )
            else:
                age_str = f"{age_days:.1f}d ago" if age_days is not None else "unknown time"
                results.append(
                    CheckResult(
                        "State",
                        "Recent YouTube Upload",
                        PASS,
                        f"{len(uploaded)} total uploads; latest id={latest.get('youtube_video_id')} ({age_str})",
                    )
                )
        else:
            results.append(
                CheckResult(
                    "State",
                    "Recent YouTube Upload",
                    WARN,
                    "No uploaded YouTube video IDs recorded in analytics_memory.json yet",
                )
            )

    return results


def check_python_syntax() -> CheckResult:
    targets = []
    for folder in ("brain", "audio", "renderer", "uploader", "scripts"):
        p = ROOT / folder
        if p.exists():
            targets.extend(sorted(p.rglob("*.py")))
    errors = []
    for py_file in targets:
        try:
            py_compile.compile(str(py_file), doraise=True)
        except py_compile.PyCompileError as exc:
            errors.append(f"{py_file.relative_to(ROOT)}: {exc.msg}")
    if errors:
        return CheckResult(
            category="Codebase",
            name="Python Syntax Check",
            status=FAIL,
            summary=f"{len(errors)} syntax error(s) in {len(targets)} files",
            details="\n".join(errors[:10]),
        )
    return CheckResult(
        category="Codebase",
        name="Python Syntax Check",
        status=PASS,
        summary=f"All {len(targets)} Python files compiled cleanly",
    )


def check_brain_smoke() -> list[CheckResult]:
    results: list[CheckResult] = []
    modules = [
        "brain.algo_brain",
        "brain.trend_radar",
        "brain.live_researcher",
        "brain.channel_agent",
        "brain.topic_engine",
        "brain.bean_director",
        "brain.character_director",
        "brain.seo_engine",
        "brain.growth_agent",
        "brain.turn_controller",
        "brain.story_queue_manager",
        "brain.visual_critic",
        "brain.jarvis",
        "audio.tts_engine",
        "audio.sound_design",
        "renderer.video_renderer",
        "renderer.character_renderer",
        "renderer.bean_world_renderer",
        "renderer.thumbnail_renderer",
        "uploader.youtube_uploader",
        "uploader.analytics_sync",
    ]
    failed = []
    for mod in modules:
        try:
            __import__(mod)
        except Exception as exc:
            failed.append(f"{mod}: {type(exc).__name__}: {exc}")
    if failed:
        results.append(
            CheckResult(
                category="Codebase",
                name="Module Import Smoke Test",
                status=FAIL,
                summary=f"{len(failed)}/{len(modules)} module imports failed",
                details="\n".join(failed[:8]),
            )
        )
    else:
        results.append(
            CheckResult(
                category="Codebase",
                name="Module Import Smoke Test",
                status=PASS,
                summary=f"All {len(modules)} core modules imported cleanly",
            )
        )

    # Confirm renderer HTML assets exist
    missing_assets = [
        rel
        for rel in ("renderer/scene_engine.html", "renderer/character_engine.html", "renderer/bean_world_engine.html")
        if not (ROOT / rel).exists()
    ]
    if missing_assets:
        results.append(
            CheckResult(
                category="Codebase",
                name="Renderer HTML Assets",
                status=FAIL,
                summary=f"Missing: {', '.join(missing_assets)}",
            )
        )
    else:
        results.append(
            CheckResult(
                category="Codebase",
                name="Renderer HTML Assets",
                status=PASS,
                summary="scene_engine.html, character_engine.html, and bean_world_engine.html present",
            )
        )

    return results


def check_dependencies() -> list[CheckResult]:
    results: list[CheckResult] = []
    py_packages = [
        ("numpy", "numpy"),
        ("requests", "requests"),
        ("pyyaml", "yaml"),
        ("edge-tts", "edge_tts"),
        ("playwright", "playwright"),
        ("Pillow", "PIL"),
        ("google-api-python-client", "googleapiclient"),
        ("google-auth-oauthlib", "google_auth_oauthlib"),
    ]
    missing_pkgs = []
    for pkg_name, import_name in py_packages:
        try:
            __import__(import_name)
        except ImportError:
            missing_pkgs.append(pkg_name)
    if missing_pkgs:
        results.append(
            CheckResult(
                category="Environment",
                name="Python Packages",
                status=WARN,
                summary=f"Missing package(s): {', '.join(missing_pkgs)}",
                fix_hint="Run pip install -r requirements.txt",
            )
        )
    else:
        results.append(
            CheckResult(
                category="Environment",
                name="Python Packages",
                status=PASS,
                summary=f"All {len(py_packages)} required packages importable",
            )
        )

    bins = [b for b in ("ffmpeg", "ffprobe") if shutil.which(b) is None]
    if bins:
        results.append(
            CheckResult(
                category="Environment",
                name="System Binaries (FFmpeg)",
                status=WARN,
                summary=f"Not found in PATH: {', '.join(bins)}",
            )
        )
    else:
        results.append(
            CheckResult(
                category="Environment",
                name="System Binaries (FFmpeg)",
                status=PASS,
                summary="ffmpeg and ffprobe available",
            )
        )
    return results


def check_research_sources(skip: bool = False) -> list[CheckResult]:
    if skip:
        return [CheckResult("Research Feeds", "Live Source Reachability", SKIP, "Skipped via --skip-network")]
    feeds = [
        ("Wikipedia REST API", "https://en.wikipedia.org/api/rest_v1/page/summary/Steam_engine"),
        ("Hacker News API", "https://hacker-news.firebaseio.com/v0/topstories.json"),
        ("Google Trends US RSS", "https://trends.google.com/trending/rss?geo=US"),
        ("YouTube Autocomplete", "https://suggestqueries.google.com/complete/search?client=firefox&ds=yt&q=us%20money"),
        ("Reddit Public JSON", "https://www.reddit.com/r/todayilearned/hot.json?limit=2"),
    ]
    results: list[CheckResult] = []
    for name, url in feeds:
        try:
            code, body = _http_get(url, timeout=12)
            if 200 <= code < 300 and len(body) > 20:
                results.append(CheckResult("Research Feeds", name, PASS, f"HTTP {code} ({len(body)} bytes)"))
            else:
                results.append(CheckResult("Research Feeds", name, WARN, f"HTTP {code}, short body ({len(body)} bytes)"))
        except urllib.error.HTTPError as exc:
            # Reddit frequently 403/429s cloud runner IPs; treat as WARN since fallbacks exist
            results.append(
                CheckResult(
                    "Research Feeds",
                    name,
                    WARN,
                    f"HTTP {exc.code} (fallback feeds remain active)",
                    details=str(exc.reason),
                )
            )
        except Exception as exc:
            results.append(
                CheckResult(
                    "Research Feeds",
                    name,
                    WARN,
                    f"Unreachable: {type(exc).__name__}",
                    details=str(exc)[:180],
                )
            )
    return results


def check_workflow_hygiene() -> list[CheckResult]:
    results: list[CheckResult] = []
    wf_dir = ROOT / ".github" / "workflows"
    if not wf_dir.exists():
        return [CheckResult("Workflows", "Directory", FAIL, "Missing .github/workflows/")]

    node20_pattern = re.compile(
        r"uses:\s*(actions/(?:checkout|setup-python|upload-artifact|cache)@v[1-4]|actions/setup-python@v5)\b"
    )
    deprecated_hits: list[str] = []
    missing_timeout: list[str] = []
    wf_files = sorted(wf_dir.glob("*.yml")) + sorted(wf_dir.glob("*.yaml"))

    for wf in wf_files:
        text = wf.read_text(encoding="utf-8")
        for m in node20_pattern.finditer(text):
            deprecated_hits.append(f"{wf.name}: {m.group(1)}")
        if "timeout-minutes:" not in text:
            missing_timeout.append(wf.name)

    if deprecated_hits:
        unique_hits = sorted(set(deprecated_hits))
        results.append(
            CheckResult(
                category="Workflows",
                name="GitHub Actions Deprecations",
                status=WARN,
                summary=f"{len(unique_hits)} action pin(s) targeting deprecated Node.js 20 runtime",
                details=", ".join(unique_hits),
                fix_hint="Consider upgrading pinned actions (e.g. checkout@v5+, setup-python@v6+) when convenient.",
            )
        )
    else:
        results.append(
            CheckResult(
                category="Workflows",
                name="GitHub Actions Deprecations",
                status=PASS,
                summary=f"No deprecated Node.js 20 action pins detected across {len(wf_files)} workflows",
            )
        )

    if missing_timeout:
        results.append(
            CheckResult(
                category="Workflows",
                name="Job Timeout Guards",
                status=WARN,
                summary=f"Missing timeout-minutes in: {', '.join(missing_timeout)}",
            )
        )
    else:
        results.append(
            CheckResult(
                category="Workflows",
                name="Job Timeout Guards",
                status=PASS,
                summary=f"All {len(wf_files)} workflows define timeout-minutes",
            )
        )
    return results


def check_github_runs(days: int = 30) -> list[CheckResult]:
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    repo = os.environ.get("GITHUB_REPOSITORY")
    if not token or not repo:
        return [
            CheckResult(
                category="Run Audit",
                name=f"Last {days}-Day Workflow Runs",
                status=SKIP,
                summary="Skipped outside GitHub Actions (no GITHUB_TOKEN / GITHUB_REPOSITORY)",
            )
        ]

    cutoff = _utc_now() - dt.timedelta(days=days)
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    url = f"https://api.github.com/repos/{repo}/actions/runs?per_page=100"
    try:
        _, raw = _http_get(url, timeout=15, headers=headers)
        payload = json.loads(raw)
    except Exception as exc:
        return [
            CheckResult(
                category="Run Audit",
                name=f"Last {days}-Day Workflow Runs",
                status=WARN,
                summary=f"Could not query GitHub Actions API: {type(exc).__name__}",
                details=str(exc)[:180],
            )
        ]

    runs = payload.get("workflow_runs") or []
    recent_by_wf: dict[str, dict[str, int]] = {}
    recent_failures: list[str] = []

    for r in runs:
        created = _parse_iso(r.get("created_at"))
        if not created or created < cutoff:
            continue
        if r.get("status") != "completed":
            continue
        wf_name = r.get("name") or "unknown"
        bucket = recent_by_wf.setdefault(wf_name, {"success": 0, "failure": 0, "other": 0})
        concl = r.get("conclusion")
        if concl == "success":
            bucket["success"] += 1
        elif concl in ("failure", "timed_out"):
            bucket["failure"] += 1
            if "Shorts" in wf_name or "Long-Form" in wf_name:
                recent_failures.append(f"{wf_name} ({r.get('created_at', '')[:10]}): {r.get('html_url')}")
        else:
            bucket["other"] += 1

    if not recent_by_wf:
        return [
            CheckResult(
                category="Run Audit",
                name=f"Last {days}-Day Workflow Runs",
                status=WARN,
                summary=f"No completed workflow runs found in the last {days} days",
            )
        ]

    results: list[CheckResult] = []
    for wf_name, counts in sorted(recent_by_wf.items()):
        total = counts["success"] + counts["failure"] + counts["other"]
        rate = (counts["success"] / total * 100.0) if total else 0.0
        status = PASS
        hint = ""
        if "Shorts" in wf_name or "Long-Form" in wf_name:
            if counts["success"] == 0 and counts["failure"] > 0:
                status = FAIL
                hint = "All runs failed in the last 30 days — inspect the linked run logs immediately."
            elif counts["failure"] > 0:
                status = WARN
                hint = "Review failed run logs for transient errors or token/quota issues."
        elif counts["failure"] > 0:
            status = WARN
        summary = f"{counts['success']} passed, {counts['failure']} failed ({rate:.0f}% success over {total} runs)"
        results.append(CheckResult("Run Audit", wf_name, status, summary, fix_hint=hint))

    if recent_failures:
        results.append(
            CheckResult(
                category="Run Audit",
                name="Recent Production Failures",
                status=WARN,
                summary=f"{len(recent_failures)} failed Shorts/Long-Form run(s) in past {days}d",
                details="\n".join(recent_failures[:5]),
            )
        )
    return results


def render_markdown(results: list[CheckResult], report_month: str) -> tuple[str, str, int, int, int]:
    pass_count = sum(1 for r in results if r.status == PASS)
    warn_count = sum(1 for r in results if r.status == WARN)
    fail_count = sum(1 for r in results if r.status == FAIL)
    skip_count = sum(1 for r in results if r.status == SKIP)

    if fail_count > 0:
        overall = "CRITICAL"
        badge = "🔴 CRITICAL — Action Required"
    elif warn_count > 0:
        overall = "ADVISORY"
        badge = "🟡 HEALTHY WITH ADVISORIES"
    else:
        overall = "HEALTHY"
        badge = "🟢 ALL SYSTEMS HEALTHY"

    lines = [
        f"# SignalStack Monthly Health Update — {report_month}",
        "",
        f"**Overall Status:** {badge}",
        f"**Timestamp (UTC):** `{_utc_now().strftime('%Y-%m-%d %H:%M:%S UTC')}`",
        f"**Scorecard:** `{pass_count}` passed · `{warn_count}` advisory · `{fail_count}` critical · `{skip_count}` skipped",
        "",
        "| Status | Category | Check | Summary |",
        "|---|---|---|---|",
    ]
    for r in results:
        summary_esc = r.summary.replace("|", "\\|").replace("\n", " ")
        lines.append(f"| {STATUS_ICON[r.status]} {r.status} | {r.category} | {r.name} | {summary_esc} |")

    issues = [r for r in results if r.status in (FAIL, WARN)]
    if issues:
        lines.extend(["", "## Findings & Recommended Updates", ""])
        for r in issues:
            lines.append(f"### {STATUS_ICON[r.status]} {r.category}: {r.name}")
            lines.append(f"- **Summary:** {r.summary}")
            if r.details:
                lines.append(f"- **Details:** `{r.details.replace(chr(10), ' | ')}`")
            if r.fix_hint:
                lines.append(f"- **Recommended Fix:** {r.fix_hint}")
            lines.append("")
    else:
        lines.extend(["", "No bugs, warnings, or serious issues detected this month. Factory is running hands-off! 🚀", ""])

    return "\n".join(lines).strip() + "\n", overall, pass_count, warn_count, fail_count


def _write_github_output(key: str, value: str) -> None:
    gh_out = os.environ.get("GITHUB_OUTPUT")
    if gh_out:
        with open(gh_out, "a", encoding="utf-8") as fh:
            fh.write(f"{key}={value}\n")


def main() -> int:
    parser = argparse.ArgumentParser(description="Monthly health check for SignalStack YouTube Factory")
    parser.add_argument("--skip-youtube", action="store_true", help="Skip live YouTube OAuth check")
    parser.add_argument("--skip-network", action="store_true", help="Skip external research feed pings")
    parser.add_argument("--days", type=int, default=30, help="Lookback window for GitHub Actions run audit")
    parser.add_argument("--output-dir", default="", help="Optional directory to write report.md and report.json")
    args = parser.parse_args()

    report_month = _utc_now().strftime("%Y-%m")
    results: list[CheckResult] = []
    results.append(check_youtube_oauth(skip=args.skip_youtube))
    results.extend(check_configs())
    results.extend(check_state_files())
    results.append(check_python_syntax())
    results.extend(check_brain_smoke())
    results.extend(check_dependencies())
    results.extend(check_research_sources(skip=args.skip_network))
    results.extend(check_github_runs(days=args.days))
    results.extend(check_workflow_hygiene())

    markdown, overall, pass_count, warn_count, fail_count = render_markdown(results, report_month)
    print(markdown)

    summary_path = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary_path:
        with open(summary_path, "a", encoding="utf-8") as fh:
            fh.write(markdown)

    if args.output_dir:
        out_dir = Path(args.output_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / f"health_report_{report_month}.md").write_text(markdown, encoding="utf-8")
        (out_dir / f"health_report_{report_month}.json").write_text(
            json.dumps(
                {
                    "report_month": report_month,
                    "generated_utc": _utc_now().isoformat(),
                    "overall_status": overall,
                    "counts": {
                        "pass": pass_count,
                        "warn": warn_count,
                        "fail": fail_count,
                    },
                    "checks": [asdict(r) for r in results],
                },
                indent=2,
            ),
            encoding="utf-8",
        )

    _write_github_output("overall_status", overall)
    _write_github_output("has_critical", "true" if fail_count > 0 else "false")
    _write_github_output("has_warnings", "true" if warn_count > 0 else "false")
    _write_github_output("report_month", report_month)
    _write_github_output("pass_count", str(pass_count))
    _write_github_output("warn_count", str(warn_count))
    _write_github_output("fail_count", str(fail_count))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
