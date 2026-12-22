"""
Autonomous Human-Thinking Channel Agent (Zero Paid APIs, Runs Hands-Free on GitHub Actions).

Thinks like a real YouTube channel manager across a full closed loop:
1. OBSERVE: Reads recent topics/niches/styles/hook history to prevent repetition & history fatigue.
2. RESEARCH: Mines real live non-history topics (psychology, space/science, US money, tech/AI,
   survival dilemmas, "What If", everyday mysteries) + grounds scripts in Wikipedia facts.
3. HOOK VARIETY: Picks from 8 human-psychology hook archetypes (never just history intros!).
4. SCRIPT: Drafts a tight 3-part bingeable story arc + complete One-Shot 9:16 Short.
5. SELF-CRITIQUE: Scores draft retention, curiosity, pacing, factual grounding & non-history diversity.
6. OPTIONAL FREE LLM ENHANCEMENT: Works 100% autonomously with ZERO keys; automatically uses
   free Gemini/Groq if GEMINI_API_KEY / GROQ_API_KEY secrets are ever added.
"""

from __future__ import annotations

import hashlib
import random
import re
from typing import Any, Dict, List, Optional, Tuple

from brain.live_researcher import build_research_dossier, research_fresh_topic_candidates
from brain.topic_engine import call_free_llm

# 8 diverse human YouTuber hook archetypes (NOT just history!)
HOOK_ARCHETYPES: Dict[str, List[str]] = {
    "curiosity_gap": [
        "There is a hidden reason behind {subject}—and once you spot it, you can't unsee it.",
        "Most Americans walk past {subject} every day without noticing the weird trap inside it.",
    ],
    "fear_stakes": [
        "This one blind spot around {subject} quietly drains time, money, or safety before anyone notices.",
        "If {subject} breaks tomorrow, the first ripple hits way closer to your life than you'd guess.",
    ],
    "paradox": [
        "Wait—how can the exact rule meant to fix {subject} actually make it worse?",
        "On paper, {subject} looks impossible. In real life, it runs the entire system.",
    ],
    "personal_you": [
        "Right now, without you even realizing it, {subject} is quietly steering your choices.",
        "Pause for 10 seconds—your own brain falls for {subject} way more often than you think.",
    ],
    "secret_revealed": [
        "Big institutions rarely explain {subject} in plain English—so let's put the real math on screen.",
        "Behind {subject} sits one number almost nobody puts on the front page.",
    ],
    "countdown_dilemma": [
        "You have 15 seconds to pick a side on {subject}—and the obvious move is usually a trap.",
        "Put yourself inside {subject} right now: one wrong click changes everything.",
    ],
    "impossible_number": [
        "Every single day, {subject} operates at a scale most human brains literally cannot picture.",
        "Change just one tiny percent inside {subject}, and the ripple explodes across millions of people.",
    ],
    "myth_bust": [
        "Almost everything you were told about {subject} is backwards.",
        "People blame the wrong thing for {subject}—here's what's actually pulling the strings.",
    ],
}

# Rich NON-HISTORY creative universe so the agent stays exciting even if web APIs rate-limit
NON_HISTORY_TOPICS: List[Dict[str, Any]] = [
    {
        "niche": "psychology_mind",
        "style": "character_explainer",
        "hook_archetype": "personal_you",
        "subject": "Why Your Brain Deletes Memories While You're Still Awake",
        "short_title": "Why You Forget Instantly",
        "thumb_text": "BRAIN DELETES THIS",
        "keywords": ["why we forget things", "doorway effect psychology", "human memory glitch", "brain science"],
        "domain": "Psychology & Brain",
        "facts": [
            "Walking through a doorway literally triggers an 'event boundary' that flushes short-term memory.",
            "Psychologists found people forget up to 2–3x more items right after crossing into a new room.",
            "Your brain constantly compresses memories so it saves energy for predicting what happens next.",
        ],
        "metrics": [{"label": "Forget Jump", "value": 3, "unit": "x"}, {"label": "Working Memory", "value": 20, "unit": "s"}, {"label": "Brain Energy", "value": 20, "unit": "%"}],
        "choices": [{"id": "A", "label": "Say It Out Loud", "risk": "Boosts recall fast"}, {"id": "B", "label": "Walk Back Inside", "risk": "Resets room cue"}, {"id": "C", "label": "Hope It Returns", "risk": "Fails most times"}],
    },
    {
        "niche": "space_science",
        "style": "what_if",
        "hook_archetype": "impossible_number",
        "subject": "What If Earth Stopped Spinning for Just 1 Second?",
        "short_title": "Earth Stops for 1 Second",
        "thumb_text": "1 SECOND. GONE.",
        "keywords": ["what if earth stopped spinning", "earth rotation speed", "physics scenario", "space explained"],
        "domain": "Space & Extreme Physics",
        "facts": [
            "At the equator, Earth's surface spins eastward at roughly 1,040 miles per hour.",
            "Even a one-second freeze keeps air, oceans, and unanchored objects racing forward like supersonic winds.",
            "Because Earth spins slower near the poles, survival odds vary drastically depending on your latitude.",
        ],
        "metrics": [{"label": "Equator Speed", "value": 1040, "unit": "mph"}, {"label": "US Mid-Lat Speed", "value": 790, "unit": "mph"}, {"label": "Stop Window", "value": 1, "unit": "sec"}],
    },
    {
        "niche": "dilemma_survival",
        "style": "what_would_you_do",
        "hook_archetype": "countdown_dilemma",
        "subject": "An AI Voice Clones Your Family Member Asking for Money: What Would You Do?",
        "short_title": "AI Voice Scam! Choose",
        "thumb_text": "FAKE VOICE. CHOOSE!",
        "keywords": ["ai voice scam", "what would you do scam", "voice clone protection", "cyber safety usa"],
        "domain": "Cyber Safety & Dilemmas",
        "facts": [
            "Scammers can clone a convincing voice from just a few seconds of public social media audio.",
            "Urgency and panic are engineered to bypass your brain's skepticism before you check the facts.",
            "Hanging up and calling back on a saved number—plus a family safe word—breaks nearly 100% of voice scams.",
        ],
        "metrics": [{"label": "Audio Needed", "value": 10, "unit": "s"}, {"label": "US Scam Loss", "value": 10, "unit": "B$"}, {"label": "Safe Word Stop", "value": 99, "unit": "%"}],
        "choices": [
            {"id": "A", "label": "Send Cash Immediately", "risk": "ELIMINATED — Instant loss"},
            {"id": "B", "label": "Argue On The Call", "risk": "ELIMINATED — Feeds panic"},
            {"id": "C", "label": "Hang Up & Call Back", "risk": "WINNER — Breaks scam"},
        ],
    },
    {
        "niche": "us_money_econ",
        "style": "vox",
        "hook_archetype": "secret_revealed",
        "subject": "Why Free Credit Card Points Actually Raise Prices for Everyone",
        "short_title": "The Hidden Card Fee",
        "thumb_text": "NOTHING IS FREE",
        "keywords": ["credit card swipe fees", "how points work", "us money explained", "hidden consumer fees"],
        "domain": "US Money & Economics",
        "facts": [
            "Every time a US shopper taps a rewards card, merchants pay roughly 2% to 3.5% in swipe fees.",
            "Stores bake those processing fees into shelf prices—meaning cash and debit buyers quietly subsidize flyers.",
            "US merchants pay over $100 billion a year in card processing fees alone.",
        ],
        "metrics": [{"label": "Avg Swipe Fee", "value": 2.5, "unit": "%"}, {"label": "Annual US Fees", "value": 100, "unit": "B$"}, {"label": "Rewards Share", "value": 60, "unit": "%"}],
    },
    {
        "niche": "us_tech_ai",
        "style": "fireship",
        "hook_archetype": "paradox",
        "subject": "Why Big Tech Is Suddenly Buying Nuclear Power Plants for AI",
        "short_title": "AI Wants Nuclear Power",
        "thumb_text": "AI + NUCLEAR",
        "keywords": ["ai data center power", "tech companies nuclear", "ai electricity demand", "us energy grid"],
        "domain": "AI & Energy Tech",
        "facts": [
            "A single hyperscale AI data center can draw as much steady electricity as hundreds of thousands of homes.",
            "AI chips run 24/7 with zero tolerance for cloudy skies or calm winds, making steady baseload power gold.",
            "Nuclear plants deliver carbon-free power at over 90% uptime around the clock.",
        ],
        "metrics": [{"label": "Nuclear Uptime", "value": 92, "unit": "%"}, {"label": "AI Demand Jump", "value": 3, "unit": "x"}, {"label": "Target Grid", "value": 24, "unit": "hrs"}],
        "code_lines": [
            "const cluster = { gpus: 100_000, uptime: 0.9999 };",
            "const powerMW = cluster.gpus * 0.0012; // ~120 MW!",
            "if (solar === 0 && wind === 0) buyNuclearPlant();",
        ],
    },
    {
        "niche": "psychology_mind",
        "style": "shorts_quiz",
        "hook_archetype": "myth_bust",
        "subject": "Why Staying Up One Night Hits Your Brain Like Being Drunk",
        "short_title": "Sleep Loss Brain Test",
        "thumb_text": "24 HRS NO SLEEP",
        "keywords": ["sleep deprivation brain", "24 hours awake", "psychology facts", "health science"],
        "domain": "Human Biology & Mind",
        "facts": [
            "After 17 to 19 hours awake, reaction time and focus drop to roughly a 0.05% blood-alcohol equivalent.",
            "At 24 hours without sleep, cognitive impairment rivals 0.10%—over the legal US driving limit.",
            "Worse, sleep-deprived brains lose the self-awareness to realize how badly they're slipping.",
        ],
        "metrics": [{"label": "18 Hrs Awake", "value": 0.05, "unit": "%"}, {"label": "24 Hrs Awake", "value": 0.10, "unit": "%"}, {"label": "Micro-Sleep Risk", "value": 4, "unit": "x"}],
    },
    {
        "niche": "math_cs_mysteries",
        "style": "3b1b",
        "hook_archetype": "paradox",
        "subject": "Why Just 23 Strangers Almost Guarantee a Shared Birthday",
        "short_title": "The 23-Person Paradox",
        "thumb_text": "23 = 50% CHANCE",
        "keywords": ["birthday paradox explained", "probability mind blown", "visual math", "counterintuitive math"],
        "domain": "Visual Math & Paradox",
        "facts": [
            "Your instinct compares 23 people to 365 days—but probability counts pairs, not people.",
            "With 23 strangers, there are already 253 unique handshake pairs sharing chances to match.",
            "At 70 people in a room, the odds of a shared birthday explode past 99.9%.",
        ],
        "metrics": [{"label": "23 People Odds", "value": 50.7, "unit": "%"}, {"label": "Unique Pairs", "value": 253, "unit": ""}, {"label": "70 People Odds", "value": 99.9, "unit": "%"}],
    },
    {
        "niche": "everyday_secrets",
        "style": "sysdesign",
        "hook_archetype": "curiosity_gap",
        "subject": "What Actually Happens in the 2 Seconds After You Tap Your Card",
        "short_title": "Inside a 2-Second Swipe",
        "thumb_text": "2-SECOND RELAY",
        "keywords": ["how credit card processing works", "visa payment flow", "system design explained", "fintech"],
        "domain": "Hidden Everyday Systems",
        "facts": [
            "One card tap bounces encrypted data through up to five separate networks before the beep plays.",
            "Fraud engines evaluate dozens of location, amount, and velocity signals in milliseconds.",
            "Real cash doesn't even move until overnight batch settlement hours later.",
        ],
        "metrics": [{"label": "Auth Speed", "value": 1.8, "unit": "s"}, {"label": "Networks Crossed", "value": 5, "unit": ""}, {"label": "Fraud Check", "value": 50, "unit": "ms"}],
    },
    {
        "niche": "us_maps_infra",
        "style": "dataviz",
        "hook_archetype": "impossible_number",
        "subject": "Why 99% of Global Internet Still Travels Underwater—Not Space",
        "short_title": "The Ocean Runs the Web",
        "thumb_text": "UNDERSEA INTERNET",
        "keywords": ["undersea internet cables", "how internet crosses ocean", "us connectivity", "tech infrastructure"],
        "domain": "Global Tech & Maps",
        "facts": [
            "Over 550 active fiber-optic submarine cables crisscross the ocean floor carrying nearly all international data.",
            "The glass fibers inside are roughly the thickness of a human hair—wrapped in steel armor against anchors and sharks.",
            "Satellites simply can't match the massive bandwidth and ultra-low latency of light pulsing through undersea glass.",
        ],
        "metrics": [{"label": "Subsea Traffic", "value": 99, "unit": "%"}, {"label": "Active Cables", "value": 550, "unit": "+"}, {"label": "Fiber Core", "value": 1, "unit": "hair"}],
    },
]


def _slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    h = hashlib.md5(text.encode("utf-8")).hexdigest()[:6]
    return f"{slug[:36]}-{h}"


def _pick_hook(archetype: str, subject: str, rng: random.Random) -> str:
    short_subj = re.sub(r"^(why|how|what if|what actually happens in|an)\s+", "", subject, flags=re.I).rstrip("?!.")
    short_subj = " ".join(short_subj.split()[:7]).lower()
    templates = HOOK_ARCHETYPES.get(archetype, HOOK_ARCHETYPES["curiosity_gap"])
    return rng.choice(templates).format(subject=short_subj)


def _self_critique_plan(
    plan: Dict[str, Any],
    recent_styles: List[str],
    recent_hooks: List[str],
    expected_parts: int = 3,
) -> Dict[str, Any]:
    """
    Autonomous producer self-critique pass:
    Scores retention punch, non-history freshness, hook variety, factual density & cliffhangers.
    """
    score = 0
    notes: List[str] = []
    parts = plan.get("parts", [])
    if len(parts) == expected_parts:
        score += 20
    else:
        notes.append(f"Part count mismatch ({len(parts)} vs expected {expected_parts}).")
    p1 = parts[0] if parts else {}
    hook = str(p1.get("hook_stat", ""))
    if 40 <= len(hook) <= 185:
        score += 20
    else:
        notes.append("Hook length tuned outside ideal 3-6s spoken window.")
    if any(ch.isdigit() for ch in str(parts)):
        score += 20
    if plan.get("style") not in recent_styles[-2:]:
        score += 15
    if plan.get("hook_archetype") not in recent_hooks[-2:]:
        score += 15
    else:
        notes.append("Hook archetype used recently — rotate next run.")
    if p1.get("cliffhanger") and len(str(p1["cliffhanger"])) > 25:
        score += 10
    return {"quality_score": min(100, score), "critique_notes": notes, "passed": score >= 75}


def _build_extended_longform_parts(
    short_title: str,
    topic_title: str,
    facts: List[str],
    hook_line: str,
    metrics: List[Dict[str, Any]],
    style_id: str,
    choices: Optional[List[Dict[str, Any]]] = None,
    code_lines: Optional[List[str]] = None,
) -> List[Dict[str, Any]]:
    """Build a deeper 5-part escalating long-form arc (exceeds 4 parts!) with extra narration beats."""
    f0 = facts[0] if len(facts) > 0 else f"Most people overlook how {short_title} quietly drives outcomes behind the scenes."
    f1 = facts[1] if len(facts) > 1 else "Once you map the cause-and-effect chain underneath the headline, the hidden trap appears immediately."
    f2 = facts[2] if len(facts) > 2 else "At national scale, even a tiny error compounds into massive real-world consequences."
    f3 = facts[3] if len(facts) > 3 else "Experts warn that optimizing purely for speed wipes out the safety margin right before a crisis hits."
    f4 = facts[4] if len(facts) > 4 else "Adapting early isn't about guessing the future—it's about spotting the bottleneck before everyone else."

    return [
        {
            "subtitle": "The Shocking Anomaly Nobody Noticed",
            "hook_stat": hook_line,
            "conflict": f"{f0} Most casual observers only see the surface result and completely miss the trigger underneath.",
            "deep_dive": f"To understand why {short_title} matters so much for everyday Americans, start with the baseline assumption everyone takes for granted. {f1} When those two facts collide, the textbook story falls apart fast.",
            "visual_fact": f0,
            "counterpoint": "Wait—if this pattern is so obvious once you zoom in, why do smart teams and regular people keep missing it year after year?",
            "breakthrough": f"Because short-term calm hides long-term buildup. {f1}",
            "cliffhanger": f"That's only chapter one of five—Part 2 exposes the hidden origin and the first big mistake behind {short_title}.",
            "metrics": metrics[:3],
            "choices": choices if style_id == "what_would_you_do" else None,
            "code_lines": code_lines,
            "timeline": [
                {"year": "PHASE 1", "event": "The quiet anomaly begins"},
                {"year": "PHASE 2", "event": "Surface headlines miss it"},
                {"year": "PHASE 3", "event": "Hidden pressure builds up"},
                {"year": "PHASE 4", "event": "First warning sign flashes"},
            ],
        },
        {
            "subtitle": "Why The Obvious Explanation Fails",
            "hook_stat": f"If you guessed the usual headline explains {short_title}, look closer—the real failure started one layer deeper.",
            "conflict": f"{f1} People naturally blame the last event in the chain instead of the fragile setup that made it inevitable.",
            "deep_dive": f"Let's trace the real timeline step by step. First, incentives push the system to run hotter and leaner with smaller buffers. Second, small warning signals get dismissed as harmless noise. {f2}",
            "visual_fact": f1,
            "counterpoint": "Critics often argue better warnings alone would fix everything—yet history and data show incentives beat warnings almost every time.",
            "breakthrough": "Once you swap blame for systems thinking, the confusing puzzle clicks into one clean cause-and-effect map.",
            "cliffhanger": f"Now you see why the first guess fails—Part 3 opens the hood on the exact mechanism powering {short_title}.",
            "metrics": metrics[:3],
            "choices": choices if style_id == "what_would_you_do" else None,
            "code_lines": code_lines,
            "timeline": [
                {"year": "STEP 1", "event": "Incentives squeeze margins"},
                {"year": "STEP 2", "event": "Early warnings get ignored"},
                {"year": "STEP 3", "event": "Hidden rule takes control"},
                {"year": "STEP 4", "event": "Obvious fix backfires"},
            ],
        },
        {
            "subtitle": "Inside The Engine: Step-By-Step Mechanics",
            "hook_stat": f"Part 3 is where the real mechanics behind {short_title} snap into sharp focus.",
            "conflict": f"{f2} Watch how one small input cascades across three separate layers before anyone can hit the brakes.",
            "deep_dive": f"Look at the architecture on the board: trigger flows into bottleneck, bottleneck feeds the amplifier, and the amplifier multiplies the final result. {f3} That feedback loop is the secret engine driving the entire story.",
            "visual_fact": f2,
            "counterpoint": "People assume systems scale in a straight line—double the input, double the output. In reality, feedback loops bend straight lines into sharp cliffs.",
            "breakthrough": f"When engineers map that exact loop, they can predict the stress point well before the public ever sees a headline about {short_title}.",
            "cliffhanger": "Seeing the engine is half the story—Part 4 unleashes the full chain reaction at US scale.",
            "metrics": metrics[:3],
            "code_lines": code_lines,
            "diagram_nodes": ["Input", "Bottleneck", "Feedback", "Amplifier", "Outcome"],
        },
        {
            "subtitle": "The Chain Reaction At Full Scale",
            "hook_stat": f"Here's the twist that turns {short_title} from a neat curiosity into a high-stakes US reality.",
            "conflict": f"{f3} When millions of people, devices, or dollars hit the same rule at the exact same moment, local glitches turn nationwide.",
            "deep_dive": f"Compare normal-day behavior against peak-stress behavior. Under calm conditions, everything looks effortless. Under stress, every hidden link gets exposed simultaneously. {f4}",
            "visual_fact": f3,
            "counterpoint": "The scariest misconception is thinking 'it hasn't broken yet, so it can't break.' Long quiet streaks actually breed overconfidence.",
            "breakthrough": "That's why the smartest analysts measure resilience under worst-case stress instead of bragging about calm-day averages.",
            "cliffhanger": f"Everything builds to this—Part 5 is the series finale with the full verdict on {short_title} and your practical playbook.",
            "metrics": metrics[:3],
            "bars": [
                {"label": "Calm Baseline", "value": 24},
                {"label": "Early Stress", "value": 52},
                {"label": "Peak Load", "value": 81},
                {"label": "Cascade Point", "value": 98},
            ],
        },
        {
            "subtitle": "Series Finale: The Verdict & Playbook",
            "hook_stat": f"Five episodes later, here is the final verdict on {topic_title}—and what almost nobody applies tomorrow.",
            "conflict": f"{f4} Knowing the mechanics means you stop reacting on autopilot and start spotting the signal before the crowd.",
            "deep_dive": f"Let's connect the entire five-part arc: Part 1 exposed the anomaly, Part 2 shattered the obvious myth, Part 3 decoded the engine, and Part 4 stress-tested the cascade. Putting all four pieces together gives you a real mental model you can reuse anywhere.",
            "visual_fact": f0,
            "counterpoint": "Remember: the goal isn't paranoia—it's calm clarity. Small redundant buffers beat dramatic last-second reactions every single time.",
            "breakthrough": f"Check the hidden incentive, track the bottleneck, and respect feedback loops—that's the complete {short_title} playbook.",
            "cliffhanger": "That wraps our 5-part deep dive! Subscribe for our brand-new 5-part topic starting tomorrow—and check out today's separate Shorts series too.",
            "metrics": metrics[:3],
            "bars": [
                {"label": "Autopilot", "value": 22},
                {"label": "Headline Reader", "value": 49},
                {"label": "Pattern Spotter", "value": 76},
                {"label": "Prepared Mind", "value": 96},
            ],
        },
    ]


def _draft_from_research_dossier(
    topic_title: str,
    niche_id: str,
    style_id: str,
    hook_archetype: str,
    dossier: Dict[str, Any],
    source: str,
    rng: random.Random,
    num_parts: int = 3,
    track: str = "longform",
) -> Dict[str, Any]:
    """Compose a real multi-part YouTube story arc grounded in live researched Wikipedia facts."""
    sents = dossier.get("sentences", [])
    s1 = sents[0] if len(sents) > 0 else f"Most people completely underestimate how {topic_title} actually shapes everyday life."
    s2 = sents[1] if len(sents) > 1 else "Once you trace the cause-and-effect chain underneath the headline, the surprising pattern jumps straight out."
    s3 = sents[2] if len(sents) > 2 else "That unexpected feedback loop is why experts watch this closer than almost anything else."
    s4 = sents[3] if len(sents) > 3 else "And the biggest shift doesn't happen in the obvious place—it hits the quiet bottleneck nobody checks."
    s5 = sents[4] if len(sents) > 4 else "Spotting that bottleneck early puts you way ahead of everyone reacting to headlines."

    metrics = dossier.get("metrics") or []
    while len(metrics) < 3:
        fallback_m = [
            {"label": "Daily Reach", "value": 85, "unit": "%"},
            {"label": "Key Variables", "value": 4, "unit": "x"},
            {"label": "Ripple Speed", "value": 24, "unit": "hrs"},
        ]
        metrics.append(fallback_m[len(metrics)])

    def _trim_words(text: str, max_chars: int) -> str:
        t = re.sub(r"\s+", " ", str(text or "")).strip()
        if len(t) <= max_chars:
            return t
        cut = t[:max_chars].rsplit(" ", 1)[0].rstrip(",;:-—")
        return cut if len(cut) >= 12 else t[:max_chars]

    clean_title = _trim_words(topic_title, 62)
    hook_line = _pick_hook(hook_archetype, clean_title, rng)
    short_title = " ".join(clean_title.split()[:5]).rstrip(":?!,")
    thumb_words = [w.upper() for w in re.findall(r"[A-Za-z0-9]+", short_title) if len(w) > 2][:3]
    thumb_text = _trim_words(" ".join(thumb_words) or "WATCH THIS", 18)

    if num_parts >= 5:
        parts = _build_extended_longform_parts(
            short_title=short_title,
            topic_title=clean_title,
            facts=[s1, s2, s3, s4, s5],
            hook_line=hook_line,
            metrics=metrics,
            style_id=style_id,
            choices=[
                {"id": "A", "label": "Trust First Instinct", "risk": "High blind-spot risk"},
                {"id": "B", "label": "Ignore Until Later", "risk": "Misses key window"},
                {"id": "C", "label": "Check The Data First", "risk": "WINNER — Smartest move"},
            ] if style_id == "what_would_you_do" else None,
        )
    else:
        parts = [
            {
                "subtitle": "The Weird Truth Nobody Tells You",
                "hook_stat": hook_line,
                "conflict": f"{s1} {s2}",
                "visual_fact": s2,
                "breakthrough": f"When you zoom in closer, the whole story flips: {s3}",
                "cliffhanger": f"Wait for Part 2—it exposes the exact chain reaction inside {short_title}.",
                "metrics": metrics[:3],
                "timeline": [
                    {"year": "SPARK", "event": "The surprising trigger starts"},
                    {"year": "TRAP", "event": "Most people guess wrong"},
                    {"year": "SHIFT", "event": "Hidden mechanism kicks in"},
                    {"year": "IMPACT", "event": "Real-world ripple hits"},
                ],
                "choices": [
                    {"id": "A", "label": "Trust First Instinct", "risk": "High blind-spot risk"},
                    {"id": "B", "label": "Ignore Until Later", "risk": "Misses key window"},
                    {"id": "C", "label": "Check The Data First", "risk": "WINNER — Smartest move"},
                ]
                if style_id == "what_would_you_do"
                else None,
            },
            {
                "subtitle": "How The Hidden Mechanism Actually Works",
                "hook_stat": f"Wait—if you thought Part 1 was strange, watch what happens underneath {short_title}.",
                "conflict": f"{s3} {s4}",
                "visual_fact": s4,
                "breakthrough": "Put the pieces side by side and you can predict what breaks next before the crowd reacts.",
                "cliffhanger": "Final twist coming in Part 3—follow so you catch the payoff!",
                "metrics": metrics[:3],
                "diagram_nodes": ["Trigger", "Hidden Rule", "Feedback Loop", "Big Shift", "Result"],
                "bars": [
                    {"label": "Assumption", "value": 28},
                    {"label": "Early Signal", "value": 54},
                    {"label": "Real Data", "value": 88},
                ],
            },
            {
                "subtitle": "The Verdict: Why This Changes Everything",
                "hook_stat": f"Part 3 finale on {short_title}—and it changes what you notice tomorrow.",
                "conflict": f"Smart thinkers watch the hidden rule behind {clean_title}.",
                "visual_fact": s1,
                "breakthrough": "Once you learn to spot this pattern you stay two steps ahead.",
                "cliffhanger": "Subscribe for our next 3-part Short series starting tomorrow!",
                "metrics": metrics[:3],
                "bars": [
                    {"label": "Before Knowing", "value": 25},
                    {"label": "Spotting Pattern", "value": 68},
                    {"label": "Staying Ahead", "value": 95},
                ],
            },
        ]

    return {
        "topic_id": _slugify(clean_title),
        "track": track,
        "niche": niche_id,
        "style": style_id,
        "hook_archetype": hook_archetype,
        "title": clean_title,
        "short_title": short_title,
        "thumb_text": thumb_text,
        "keywords": [short_title.lower(), f"{short_title.lower()} explained", "science psychology tech", "usa explainer"],
        "domain": niche_id.replace("_", " ").title(),
        "total_parts": len(parts),
        "research_source": source,
        "wiki_url": dossier.get("wiki_url", ""),
        "source": f"channel_agent_live_research ({source})",
        "parts": parts,
    }


def _draft_from_non_history_universe(
    item: Dict[str, Any],
    style_id: str,
    rng: random.Random,
    num_parts: int = 3,
    track: str = "longform",
) -> Dict[str, Any]:
    """Build a crisp, non-history, human-sounding multi-part arc (3 parts Shorts or 5 parts Long-Form)."""
    facts = item["facts"]
    subj = item["subject"]
    hook_arch = item.get("hook_archetype", "curiosity_gap")
    hook_line = _pick_hook(hook_arch, subj, rng)

    if num_parts >= 5:
        parts = _build_extended_longform_parts(
            short_title=item["short_title"],
            topic_title=subj[:68],
            facts=facts,
            hook_line=hook_line,
            metrics=item["metrics"],
            style_id=style_id,
            choices=item.get("choices"),
            code_lines=item.get("code_lines"),
        )
    else:
        parts = [
            {
                "subtitle": "The Moment Everything Clicks",
                "hook_stat": hook_line,
                "conflict": f"{facts[0]} {facts[1]}",
                "visual_fact": facts[0],
                "breakthrough": facts[1],
                "cliffhanger": f"Part 2 reveals the hidden chain reaction behind {item['short_title']}!",
                "metrics": item["metrics"],
                "choices": item.get("choices"),
                "code_lines": item.get("code_lines"),
                "timeline": [
                    {"year": "STEP 1", "event": "The quiet trigger starts"},
                    {"year": "STEP 2", "event": "Common instinct gets fooled"},
                    {"year": "STEP 3", "event": "Real numbers spike fast"},
                    {"year": "STEP 4", "event": "System flips the outcome"},
                ],
            },
            {
                "subtitle": "Zooming In On The Real Mechanism",
                "hook_stat": f"Last time we saw the hook—now watch the exact mechanism behind {item['short_title']}.",
                "conflict": f"{facts[1]} {facts[2]}",
                "visual_fact": facts[2],
                "breakthrough": "Once you see how the underlying rule scales, the weird outcome looks inevitable.",
                "cliffhanger": "Final verdict drops in Part 3—follow so you don't miss it!",
                "metrics": item["metrics"],
                "choices": item.get("choices"),
                "code_lines": item.get("code_lines"),
                "diagram_nodes": ["Signal", "Hidden Rule", "Amplifier", "Outcome", "Takeaway"],
            },
            {
                "subtitle": "The Verdict You Can Actually Use",
                "hook_stat": f"Final twist on {item['short_title']}: most people ignore it even after seeing the proof.",
                "conflict": f"{facts[2]} Knowing the rule puts you ahead of the crowd.",
                "visual_fact": facts[0],
                "breakthrough": "Test the assumption, check the real number, and never panic on autopilot.",
                "cliffhanger": "Subscribe for our next 3-part Short series tomorrow!",
                "metrics": item["metrics"],
                "bars": [
                    {"label": "Autopilot Guess", "value": 24},
                    {"label": "Average Reaction", "value": 52},
                    {"label": "Informed Move", "value": 94},
                ],
            },
        ]

    return {
        "topic_id": _slugify(subj),
        "track": track,
        "niche": item["niche"],
        "style": style_id,
        "hook_archetype": hook_arch,
        "title": subj[:68],
        "short_title": item["short_title"],
        "thumb_text": item["thumb_text"],
        "keywords": item["keywords"],
        "domain": item["domain"],
        "total_parts": len(parts),
        "research_source": "agent_non_history_universe",
        "source": "channel_agent_non_history",
        "parts": parts,
    }


def run_autonomous_channel_agent(
    target_niche: Dict[str, Any],
    picked_style: str,
    completed_ids: set,
    recent_history: List[Dict[str, Any]],
    config: Dict[str, Any],
    skip_network: bool = False,
    rng: Optional[random.Random] = None,
    num_parts: int = 3,
    track: str = "longform",
) -> Dict[str, Any]:
    """
    Execute the full autonomous human-like channel manager loop:
    Observe -> Live Research -> Draft (5 parts for Long-Form, 3 parts for Shorts) -> Self-Critique.
    `completed_ids` should include BOTH this track's completed topics AND the other track's
    active/completed topics so Long-Form Videos and Shorts NEVER share the same topic!
    """
    rng = rng or random.Random()
    recent_niches = [v.get("niche", "") for v in recent_history[-5:]]
    recent_styles = [v.get("style", "") for v in recent_history[-5:]]
    recent_hooks = [v.get("hook_archetype", "") for v in recent_history[-5:]]

    fresh_archetypes = [a for a in HOOK_ARCHETYPES.keys() if a not in recent_hooks[-3:]] or list(HOOK_ARCHETYPES.keys())
    picked_archetype = rng.choice(fresh_archetypes)

    candidates = research_fresh_topic_candidates(target_niche["id"], recent_niches, completed_ids, skip_network=skip_network)

    plan: Optional[Dict[str, Any]] = None
    if candidates and config.get("brain", {}).get("mode", "algorithm_only") != "algorithm_only":
        top = candidates[0]
        dossier = build_research_dossier(top["title"], skip_network=skip_network)
        story_only = bool(config.get("brain", {}).get("story_only", True))
        story_rule = (
            "STORY-ONLY RULE: Frame this strictly as a gripping human/real-world story with characters, stakes, and a surprising twist—NOT a textbook lecture. "
            if story_only
            else ""
        )
        prompt = (
            f"Write a gripping {num_parts}-part US YouTube story series ({track}) about: {top['title']}. "
            f"Style: {picked_style}. Hook archetype: {picked_archetype}. Verified facts: {dossier.get('sentences', [])}. "
            f"{story_rule}"
            "RETENTION RULES:\n"
            "- hook_stat MUST be a punchy 1.2-second shock hook with a concrete number or bold twist (NO 'Big institutions rarely explain' or 'Last time we saw').\n"
            "- NEVER repeat sentences between parts. ZERO generic filler.\n"
            "- Each part needs distinct concrete details, rising tension, and a natural cliffhanger or sharp ending.\n"
            f"Return ONLY valid JSON with keys: title, short_title, thumb_text (max 3 words), keywords (list of 4), domain, "
            f"parts (list of exactly {num_parts} objects each with: subtitle, hook_stat, conflict, visual_fact, breakthrough, cliffhanger, "
            "metrics (3 items of {label, value, unit}))."
        )
        llm_res = call_free_llm(prompt, config)
        if llm_res and isinstance(llm_res.get("parts"), list) and len(llm_res["parts"]) == num_parts:
            req_fields = ("hook_stat", "conflict", "breakthrough", "cliffhanger")
            valid = all(isinstance(p, dict) and all(str(p.get(k, "")).strip() for k in req_fields) for p in llm_res["parts"])
            if valid:
                provider = llm_res.pop("_llm_provider", "free_llm")
                llm_res["topic_id"] = _slugify(llm_res.get("title", top["title"]))
                llm_res["track"] = track
                llm_res["niche"] = top["niche"]
                llm_res["style"] = picked_style
                llm_res["hook_archetype"] = picked_archetype
                llm_res["total_parts"] = num_parts
                llm_res["research_source"] = f"{provider}+{top['source']}"
                llm_res["source"] = f"llm_{provider}"
                plan = llm_res

    if plan is None:
        unused_curated = [
            it for it in NON_HISTORY_TOPICS
            if _slugify(it["subject"]) not in completed_ids and (it["style"] == picked_style or it["niche"] == target_niche["id"])
        ]
        if unused_curated and (not candidates or rng.random() < 0.50):
            plan = _draft_from_non_history_universe(rng.choice(unused_curated), picked_style, rng, num_parts=num_parts, track=track)
        elif candidates:
            top = candidates[0]
            dossier = build_research_dossier(top["title"], skip_network=skip_network)
            plan = _draft_from_research_dossier(
                top["title"], top["niche"], picked_style, picked_archetype, dossier, top["source"], rng, num_parts=num_parts, track=track
            )
        else:
            fallback_pool = [it for it in NON_HISTORY_TOPICS if _slugify(it["subject"]) not in completed_ids] or NON_HISTORY_TOPICS
            plan = _draft_from_non_history_universe(rng.choice(fallback_pool), picked_style, rng, num_parts=num_parts, track=track)

    critique = _self_critique_plan(plan, recent_styles, recent_hooks, expected_parts=num_parts)
    plan["agent_critique"] = critique
    plan["research_candidates_checked"] = len(candidates)
    plan["top_research_picks"] = [c["title"] for c in candidates[:3]]
    return plan
