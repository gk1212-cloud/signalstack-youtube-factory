"""Free-tier LLM client + smart offline US topic & multi-part story synthesizer."""

from __future__ import annotations

import hashlib
import json
import os
import random
import re
from typing import Any, Dict, List, Optional

import requests


# Rich, reusable building blocks so even ZERO-KEY offline mode generates
# genuinely distinct, compelling USA-focused series across all 9 styles.
TOPIC_BLUEPRINTS: List[Dict[str, Any]] = [
    {
        "niche": "inventions_history",
        "style": "history_story",
        "title": "The Steam Engine That Built Modern America",
        "short_title": "The Engine That Changed Everything",
        "thumb_text": "STEAM CHANGED ALL",
        "keywords": ["steam engine history", "industrial revolution america", "how steam engine works", "james watt"],
        "domain": "Mechanical Engineering",
        "era_stats": [
            {"label": "1712 Newcomen", "value": 5},
            {"label": "1776 Watt Engine", "value": 32},
            {"label": "1830 US Railroads", "value": 64},
            {"label": "1869 Transcontinental", "value": 98},
        ],
        "parts": [
            {
                "subtitle": "The Flooded Mine That Started It All",
                "hook_stat": "300 years ago, horsepower literally meant horses walking in circles until they collapsed.",
                "conflict": "Britain's coal mines kept flooding deeper than pumps could reach. Then inventors tried trapping boiled water in iron—and the first giant cylinders blew through barely a fraction of their fuel.",
                "visual_fact": "Early engines wasted over 98% of their heat energy just cooling and reheating one single cylinder.",
                "breakthrough": "In 1765, James Watt stared at a broken model in Glasgow and sketched a separate condenser—suddenly cutting coal use by roughly 75%.",
                "cliffhanger": "One brass valve turned a clunky mine pump into the engine that would cross America—and Part 2 exposes the brutal pressure physics inside it.",
                "metrics": [
                    {"label": "Early Heat Wasted", "value": 98, "unit": "%"},
                    {"label": "Watt Fuel Savings", "value": 75, "unit": "%"},
                    {"label": "Rail Speed Jump", "value": 8, "unit": "x"},
                ],
                "timeline": [
                    {"year": "1712", "event": "Newcomen atmospheric pump built"},
                    {"year": "1765", "event": "Watt invents separate condenser"},
                    {"year": "1804", "event": "First steam locomotive on rails"},
                    {"year": "1869", "event": "US East & West coasts linked by steam"},
                ],
            },
            {
                "subtitle": "How Fire, Water, and Iron Created Raw Force",
                "hook_stat": "One gallon of boiling water explodes into roughly 1,600 times its volume as steam.",
                "conflict": "That invisible expansion is the entire secret. Lock it inside a steel chamber, redirect it with a sliding valve, and straight-line pressure transforms into nonstop spinning wheels.",
                "visual_fact": "High-pressure boilers pushed speeds past 60 mph—faster than any human had ever traveled on land in history.",
                "breakthrough": "Engineers added flywheels and centrifugal governors so machines finally regulated themselves without blowing apart.",
                "cliffhanger": "But once steam got fast enough to shrink the entire United States, nobody predicted the financial chaos it triggered next—coming in Part 3.",
                "metrics": [
                    {"label": "Steam Expansion", "value": 1600, "unit": "x"},
                    {"label": "Boiler Pressure", "value": 250, "unit": "psi"},
                    {"label": "Top 1890s Speed", "value": 90, "unit": "mph"},
                ],
                "diagram_nodes": ["Coal Furnace", "Boiler", "Slide Valve", "Piston", "Flywheel"],
            },
            {
                "subtitle": "How Steam Created Time Zones and Modern Power",
                "hook_stat": "Before steam trains, American cities literally ran on different clocks.",
                "conflict": "When a locomotive crossed three states before sunset, local noon became deadly—trains collided simply because towns disagreed on what time it was.",
                "visual_fact": "In 1883, US railroads invented four standard time zones overnight, and Congress didn't even make it law until 1918.",
                "breakthrough": "Even today, steam never really died: coal, nuclear, and many massive power plants still boil water to spin giant turbines across the American grid.",
                "cliffhanger": "Subscribe and check out the full playlist—because the next series asks what happens when that entire power grid shuts off at once.",
                "metrics": [
                    {"label": "US Time Zones Born", "value": 4, "unit": ""},
                    {"label": "Track Built by 1900", "value": 193000, "unit": "mi"},
                    {"label": "Grid Still Steam-Driven", "value": 45, "unit": "%"},
                ],
                "bars": [
                    {"label": "1830 Track", "value": 23},
                    {"label": "1860 Track", "value": 30},
                    {"label": "1890 Track", "value": 163},
                    {"label": "1916 Peak", "value": 254},
                ],
            },
        ],
    },
    {
        "niche": "what_if_futures",
        "style": "what_if",
        "title": "What If the US Power Grid Failed for 30 Days?",
        "short_title": "30 Days Without the US Grid",
        "thumb_text": "NO POWER. 30 DAYS.",
        "keywords": ["us power grid failure", "what if blackout 30 days", "america electricity collapse", "grid survival"],
        "domain": "US Infrastructure & Futures",
        "parts": [
            {
                "subtitle": "The First 24 Hours Nobody Plans For",
                "hook_stat": "In under 10 seconds, a cascading grid failure would shut off payment terminals across entire American states.",
                "conflict": "No card readers, no traffic signals, and no gas pumps—because modern fuel pumps run on electricity even when underground tanks are completely full.",
                "visual_fact": "Cell towers run on backup batteries that typically last only 4 to 24 hours without grid power or diesel refills.",
                "breakthrough": "Hospital generators kick in first, creating glowing islands of light while the surrounding suburbs drop pitch black.",
                "cliffhanger": "Lights going out is only Day 1. In Part 2, we hit Day 4—when the silent crisis hits every American kitchen sink.",
                "metrics": [
                    {"label": "ATM/Card Downtime", "value": 100, "unit": "%"},
                    {"label": "Cell Tower Battery", "value": 24, "unit": "hrs"},
                    {"label": "Grid Lines at Risk", "value": 200000, "unit": "mi"},
                ],
                "timeline": [
                    {"year": "0 MIN", "event": "Substation trip cascades across region"},
                    {"year": "2 HRS", "event": "Gas pumps & traffic lights offline"},
                    {"year": "12 HRS", "event": "Cell networks begin throttling"},
                    {"year": "24 HRS", "event": "Backup batteries start draining dry"},
                ],
            },
            {
                "subtitle": "Day 4 to Day 14: The Domino Chain Reaction",
                "hook_stat": "Most American supermarkets only carry about 3 days of food before shelves wipe clean.",
                "conflict": "Without refrigerated trucks, diesel deliveries, and municipal water pumps, water pressure collapses in high-rises and supply chains snap like dry twigs.",
                "visual_fact": "Roughly 80% of critical US freight relies on just-in-time diesel logistics coordinated by cloud software.",
                "breakthrough": "Neighborhood micro-grids, solar owners with transfer switches, and local radio operators become the new backbone of every county.",
                "cliffhanger": "By Day 30, rebuilding isn't about flipping a switch—Part 3 reveals the terrifying 'black start' problem.",
                "metrics": [
                    {"label": "Grocery Buffer", "value": 72, "unit": "hrs"},
                    {"label": "Diesel Supply Chain", "value": 80, "unit": "%"},
                    {"label": "Water Pressure Drop", "value": 48, "unit": "hrs"},
                ],
                "diagram_nodes": ["No Grid", "No Diesel Pumps", "No Cold Chain", "Empty Shelves", "Water Alerts"],
            },
            {
                "subtitle": "The Black Start: Why Rebooting America Takes Weeks",
                "hook_stat": "You can't just restart a giant power plant without electricity to turn it on.",
                "conflict": "Grid engineers have to wake up hydroelectric dams first, carefully balance frequency at exactly 60 Hertz, and reconnect cities block by block—or risk blowing the transformers all over again.",
                "visual_fact": "Large custom transformers can take 12 to 24 months to manufacture and ship across the country.",
                "breakthrough": "The good news: America's grid is split into three giant interconnects plus Texas's ERCOT, helping isolate most regional faults before total collapse.",
                "cliffhanger": "Next series starts tomorrow—comment which US 'What If' scenario we should simulate next.",
                "metrics": [
                    {"label": "Target US Frequency", "value": 60, "unit": "Hz"},
                    {"label": "Transformer Lead Time", "value": 18, "unit": "mo"},
                    {"label": "Major US Interconnects", "value": 3, "unit": ""},
                ],
                "bars": [
                    {"label": "Day 1", "value": 12},
                    {"label": "Day 3", "value": 38},
                    {"label": "Day 10", "value": 74},
                    {"label": "Day 30", "value": 96},
                ],
            },
        ],
    },
    {
        "niche": "dilemma_survival",
        "style": "what_would_you_do",
        "title": "Your Bank Freezes Your Account Mid-Crash: What Would You Do?",
        "short_title": "Bank Frozen! Pick A, B, or C",
        "thumb_text": "BANK FROZEN. CHOOSE!",
        "keywords": ["what would you do finance", "bank run survival", "fdic insurance explained", "us banking crisis"],
        "domain": "US Personal Finance & Crisis Strategy",
        "parts": [
            {
                "subtitle": "You Have 15 Minutes Before Withdrawals Halt",
                "hook_stat": "Imagine opening your banking app at 9:02 AM—and your paycheck screen says 'Pending Hold.'",
                "conflict": "Rumor spreads across social media about a regional bank failing. You have rent due Friday, cash in checking, and 15 minutes before the line wraps around the block.",
                "visual_fact": "In 2023, depositors pulled $42 billion from a single US bank in one single day—all from their phones.",
                "breakthrough": "You have three real options on the table: A) Pull every dollar in physical cash and hide it at home. B) Panic-wire everything into a random crypto exchange. C) Check FDIC limits and calmly split accounts or move via regulated transfer.",
                "cliffhanger": "Pause right here and comment A, B, or C before Part 2 reveals which move quietly costs people thousands.",
                "choices": [
                    {"id": "A", "label": "Withdraw All Cash", "risk": "High theft / loss risk"},
                    {"id": "B", "label": "Panic-Wire to Crypto", "risk": "Uninsured freeze risk"},
                    {"id": "C", "label": "Verify FDIC & Split", "risk": "Backed up to $250K"},
                ],
                "metrics": [
                    {"label": "FDIC Limit / Bank", "value": 250, "unit": "K"},
                    {"label": "2023 1-Day Bank Run", "value": 42, "unit": "B"},
                    {"label": "Decision Window", "value": 15, "unit": "min"},
                ],
            },
            {
                "subtitle": "Testing Option A, B, and C Against Real US Data",
                "hook_stat": "If you picked Option A, you just traded bank risk for zero-insurance fire, theft, and civil seizure risk.",
                "conflict": "Option B is even nastier during panic spikes—network fees explode, spreads widen, and unregulated platforms have zero FDIC backstop when they pause withdrawals.",
                "visual_fact": "Since 1933, no US depositor has lost a single penny of FDIC-insured money inside the legal coverage cap.",
                "breakthrough": "Option C wins decisively: FDIC covers $250,000 per depositor, per insured bank, per ownership category—and keeping two separate banks prevents everyday card outages.",
                "cliffhanger": "So Option C saves your savings—but Part 3 exposes the one hidden cash-flow mistake that traps even smart savers.",
                "choices": [
                    {"id": "A", "label": "Cash at Home", "risk": "ELIMINATED — 0% insured"},
                    {"id": "B", "label": "Panic Crypto Wire", "risk": "ELIMINATED — Fee/freeze trap"},
                    {"id": "C", "label": "FDIC Dual-Bank Move", "risk": "WINNER — Protected"},
                ],
                "metrics": [
                    {"label": "Insured Cash Lost", "value": 0, "unit": "$"},
                    {"label": "FDIC Founded", "value": 1933, "unit": ""},
                    {"label": "Ideal Bank Count", "value": 2, "unit": ""},
                ],
            },
            {
                "subtitle": "The 72-Hour Liquidity Shield Most Americans Miss",
                "hook_stat": "You can be legally insured and still miss your mortgage payment if your only debit card goes dark.",
                "conflict": "FDIC payouts happen fast—often the next business day—yet IT glitches, app outages, and card holds still hit millions every year.",
                "visual_fact": "Holding just 2 weeks of expenses in a separate bank plus a modest emergency cash buffer removes almost all short-term panic.",
                "breakthrough": "The real winning playbook isn't doom-prepping—it's boring redundancy across two institutions, a high-yield insured reserve, and zero panic clicks.",
                "cliffhanger": "Want more high-stakes US dilemmas? Hit subscribe and tell us your next scenario in the comments.",
                "metrics": [
                    {"label": "Recommended Cash", "value": 72, "unit": "hrs"},
                    {"label": "Separate Checking", "value": 2, "unit": "accts"},
                    {"label": "Stress Reduction", "value": 95, "unit": "%"},
                ],
                "bars": [
                    {"label": "Option A Risk", "value": 72},
                    {"label": "Option B Risk", "value": 89},
                    {"label": "Option C Risk", "value": 8},
                    {"label": "Dual-Bank Shield", "value": 3},
                ],
            },
        ],
    },
    {
        "niche": "us_tech_ai",
        "style": "fireship",
        "title": "How One Tiny Software Bug Cost Wall Street $440 Million",
        "short_title": "$440M in 45 Minutes",
        "thumb_text": "$440M BUG",
        "keywords": ["knight capital bug", "software bug wall street", "coding disaster explained", "tech history"],
        "domain": "US Software & Trading Systems",
        "parts": [
            {
                "subtitle": "The Deployment That Triggered 4 Million Rogue Trades",
                "hook_stat": "In 45 minutes, one forgotten server flag bled roughly $10 million every single minute on Wall Street.",
                "conflict": "Knight Capital pushed a new trading update across eight production servers—and missed updating just one. When the New York opening bell rang, dead legacy code woke up like a zombie.",
                "visual_fact": "The rogue loop fired buy-high, sell-low orders nonstop across 154 US stocks before anyone found the kill switch.",
                "breakthrough": "Engineers didn't even have a single red panic button—so pulling the plug meant scrambling blindly across live production racks.",
                "cliffhanger": "How could one flag survive modern checks? Part 2 breaks down the exact bug line by line.",
                "code_lines": [
                    "if (server.id === 8 && !updated) {",
                    "  runLegacyPowerPeg(); // DEAD CODE!",
                    "  ordersSent += 4000000;",
                    "  lossUSD = 440_000_000;",
                    "}",
                ],
                "metrics": [
                    {"label": "Loss Per Minute", "value": 10, "unit": "M$"},
                    {"label": "Total Damage", "value": 440, "unit": "M$"},
                    {"label": "Minutes Elapsed", "value": 45, "unit": "m"},
                ],
            },
            {
                "subtitle": "Inside the Dead Flag Nobody Deleted",
                "hook_stat": "The bug wasn't even written that week—it had been sleeping in the codebase for eight years.",
                "conflict": "Instead of deleting retired code, the team reused an old feature flag. Seven servers ran the shiny new route, while server number eight re-triggered an ancient test algorithm with zero safety cap.",
                "visual_fact": "Automated deployment checks could have stopped it in under two seconds.",
                "breakthrough": "Today's top engineering teams enforce canary rollouts, automatic circuit breakers, and deleting dead flags immediately after launch.",
                "cliffhanger": "Knight Capital vanished as an independent giant days later—Part 3 reveals the scary rule every US app now relies on.",
                "code_lines": [
                    "// FIX: Safe rollout guard",
                    "deploy.canary(percent=1, autoRollback=true);",
                    "assert(orderLossPerMin < MAX_RISK_CAP);",
                    "deleteFeatureFlag('POWER_PEG_2003');",
                ],
                "metrics": [
                    {"label": "Code Age", "value": 8, "unit": "yrs"},
                    {"label": "Missed Servers", "value": 1, "unit": "/8"},
                    {"label": "Stocks Impacted", "value": 154, "unit": ""},
                ],
            },
            {
                "subtitle": "Why Modern Exchanges Have Automatic Kill Switches",
                "hook_stat": "Your stock trades today pass through digital guardrails born directly from that 45-minute meltdown.",
                "conflict": "Manual human reaction time simply can't beat millisecond trading loops. So US markets layered automated limit-up/limit-down pauses and broker pre-trade risk caps.",
                "visual_fact": "The SEC fined Knight Capital $12 million on top of the $440 million trading wipeout.",
                "breakthrough": "Every software engineer learns one permanent lesson here: the most dangerous code in your system is often the code you forgot to delete.",
                "cliffhanger": "Next run drops a brand-new US story—subscribe so you catch Part 1 first.",
                "metrics": [
                    {"label": "SEC Penalty", "value": 12, "unit": "M$"},
                    {"label": "Stock Share Drop", "value": 75, "unit": "%"},
                    {"label": "Kill-Switch Target", "value": 50, "unit": "ms"},
                ],
                "bars": [
                    {"label": "09:30 AM", "value": 5},
                    {"label": "09:45 AM", "value": 34},
                    {"label": "10:00 AM", "value": 68},
                    {"label": "10:15 AM", "value": 100},
                ],
            },
        ],
    },
    {
        "niche": "math_cs_mysteries",
        "style": "3b1b",
        "title": "Why GPS Would Drift 6 Miles a Day Without Einstein",
        "short_title": "GPS Needs Relativity Every Day",
        "thumb_text": "GPS + EINSTEIN",
        "keywords": ["gps relativity explained", "why gps needs einstein", "time dilation math", "how gps works"],
        "domain": "Physics & Math Systems",
        "parts": [
            {
                "subtitle": "Your Phone Is Really Measuring Tiny Slices of Light",
                "hook_stat": "Every time you tap 'Directions,' your phone solves a geometry puzzle accurate to billionths of a second.",
                "conflict": "Light moves roughly one foot per nanosecond. If satellite clocks drift by even 38 microseconds in a single day, your blue map dot teleports six miles into the ocean.",
                "visual_fact": "GPS satellites orbit roughly 12,550 miles above Earth at nearly 8,700 mph.",
                "breakthrough": "And at that height and speed, two competing rules from Einstein's relativity bend time in opposite directions.",
                "cliffhanger": "Which effect wins—speed or gravity? Part 2 animates the exact math.",
                "metrics": [
                    {"label": "Light Speed / ns", "value": 1, "unit": "ft"},
                    {"label": "Clock Drift / Day", "value": 38, "unit": "us"},
                    {"label": "Map Error / Day", "value": 6, "unit": "mi"},
                ],
            },
            {
                "subtitle": "Speed Slows Time, Height Speeds It Up",
                "hook_stat": "Satellite speed slows their clocks by 7 microseconds—yet weaker gravity speeds them up by 45.",
                "conflict": "Subtract seven from forty-five and you get a relentless plus-38-microsecond lead every single day. Ignore that tiny gap and the entire US navigation network collapses in less than a week.",
                "visual_fact": "Special relativity gives -7 us/day; general relativity adds +45 us/day.",
                "breakthrough": "Engineers pre-tuned every atomic clock on the ground to tick slightly slower before launch so it hits perfect Earth time in orbit.",
                "cliffhanger": "Yet satellites still fail without one last trick—Part 3 shows the four-sphere math your phone solves nonstop.",
                "bars": [
                    {"label": "Speed Slowdown", "value": 7},
                    {"label": "Gravity Speedup", "value": 45},
                    {"label": "Net Daily Drift", "value": 38},
                ],
                "metrics": [
                    {"label": "Special Relativity", "value": -7, "unit": "us"},
                    {"label": "General Relativity", "value": 45, "unit": "us"},
                    {"label": "Net Correction", "value": 38, "unit": "us"},
                ],
            },
            {
                "subtitle": "Why Three Satellites Aren't Actually Enough",
                "hook_stat": "Textbooks say GPS uses three satellites—your phone actually needs a fourth.",
                "conflict": "Three overlapping distance spheres pinpoint your exact spot in 3D space, *only* if your phone holds a $100,000 atomic clock inside your pocket. It doesn't.",
                "visual_fact": "The fourth satellite eliminates your phone's cheap clock error simultaneously alongside X, Y, and Z.",
                "breakthrough": "Every Uber pickup, flight landing, and farm tractor in America works because pure abstract math solved a clock mismatch 12,000 miles overhead.",
                "cliffhanger": "Subscribe for the next automated US math & tech series.",
                "diagram_nodes": ["Satellite 1 (X)", "Satellite 2 (Y)", "Satellite 3 (Z)", "Satellite 4 (Time)", "Exact Pin"],
                "metrics": [
                    {"label": "Minimum Satellites", "value": 4, "unit": ""},
                    {"label": "Active Constellation", "value": 31, "unit": ""},
                    {"label": "Position Accuracy", "value": 16, "unit": "ft"},
                ],
            },
        ],
    },
    {
        "niche": "us_maps_infra",
        "style": "vox",
        "title": "Why America's Freight Trains Crush Europe—Yet Passenger Rail Lags",
        "short_title": "The US Train Paradox",
        "thumb_text": "US RAIL PARADOX",
        "keywords": ["why us trains are slow", "american freight rail", "us infrastructure explained", "amtrak vs europe"],
        "domain": "US Geography & Transportation",
        "parts": [
            {
                "subtitle": "The World's Best Hidden Cargo Network",
                "hook_stat": "America moves roughly 40% of its intercity freight by train—way higher than most of Europe.",
                "conflict": "Wait: if US railroads are a logistics masterpiece, why does riding Amtrak across two states feel decades behind Tokyo and Paris?",
                "visual_fact": "Private US freight lines own over 90% of the tracks passenger trains share outside the Northeast Corridor.",
                "breakthrough": "The answer isn't incompetence—it's deliberate economic design built for double-stack shipping containers, not 200 mph bullets.",
                "cliffhanger": "Part 2 maps out the exact city-distance problem that kills US high-speed rail math.",
                "metrics": [
                    {"label": "US Freight by Rail", "value": 40, "unit": "%"},
                    {"label": "Private Track Share", "value": 90, "unit": "%"},
                    {"label": "Track Miles", "value": 140000, "unit": "mi"},
                ],
            },
            {
                "subtitle": "Distance Math: The Plane-vs-Train Sweet Spot",
                "hook_stat": "High-speed rail dominates between 100 and 500 miles—and America's giants sit far apart.",
                "conflict": "New York to DC works brilliantly because cities cluster tightly. Chicago to Denver or LA to Dallas drops straight into cheap domestic jet territory where airports already won.",
                "visual_fact": "Building one mile of brand-new US rail corridor costs dramatically more due to land acquisition and fragmented state approvals.",
                "breakthrough": "So freight trains priority-pass passenger cars on single tracks, adding painful delays outside the Northeast.",
                "cliffhanger": "Can new private rail projects finally flip the math? Part 3 reveals the verdict.",
                "bars": [
                    {"label": "NYC-DC (225 mi)", "value": 92},
                    {"label": "LA-SF (380 mi)", "value": 74},
                    {"label": "CHI-NYC (790 mi)", "value": 32},
                    {"label": "LA-CHI (2015 mi)", "value": 8},
                ],
                "metrics": [
                    {"label": "Rail Sweet Spot", "value": 500, "unit": "mi"},
                    {"label": "Northeast Corridor", "value": 150, "unit": "mph"},
                    {"label": "Avg Freight Speed", "value": 40, "unit": "mph"},
                ],
            },
            {
                "subtitle": "Where US High-Speed Rail Actually Makes Sense Next",
                "hook_stat": "America doesn't need one coast-to-coast bullet train—it needs five regional sprints.",
                "conflict": "Brightline in Florida proved riders happily ditch highway gridlock when a train beats driving by 90 minutes between dense metro pairs.",
                "visual_fact": "Clustered corridors like Texas Triangle, Cascadia, and Midwest spokes cover tens of millions of Americans inside the exact rail sweet spot.",
                "breakthrough": "The future of US trains isn't copying Europe everywhere—it's keeping freight dominant while unlocking dedicated regional corridors.",
                "cliffhanger": "Which US corridor should get bullet trains first? Drop your vote below and subscribe.",
                "metrics": [
                    {"label": "Top Target Corridors", "value": 5, "unit": ""},
                    {"label": "Time Saved vs I-95", "value": 90, "unit": "min"},
                    {"label": "Freight Kept Intact", "value": 100, "unit": "%"},
                ],
            },
        ],
    },
]

# Dynamic combinatorial generator so offline mode ALSO generates brand-new topics beyond the curated arcs
DYNAMIC_SEEDS = {
    "what_if": [
        ("Internet Undersea Cables", "global stock markets & US cloud apps"),
        ("GPS Satellites", "aviation, farming, and Wall Street timestamps"),
        ("US Interstate Highway System", "American suburbs, trucking, and fast food"),
        ("Refrigeration", "supermarkets, Midwest beef, and modern cities"),
        ("Container Shipping", "global trade, ports, and everyday US prices"),
    ],
    "history_story": [
        ("The Printing Press", "mass literacy and the birth of news"),
        ("The Transistor", "every smartphone, AI chip, and modern weapon"),
        ("AC vs DC Electricity", "the brutal War of the Currents that wired America"),
        ("The Telegraph", "instant messaging 150 years before the iPhone"),
        ("Barcodes", "checkout lines and real-time global supply chains"),
    ],
    "what_would_you_do": [
        ("Sudden Citywide Blackout in Winter", "heat, phone battery, and transit"),
        ("Major Airline Outage Strands Your Flight", "rebooking, rights, and cash"),
        ("Identity Theft Alert Hits at 2 AM", "credit freezes, bank locks, and proof"),
        ("Wildfire Smoke Cuts Visibility to 10 Feet", "evacuation routes, air filters, and prep"),
    ],
    "fireship": [
        ("Cloudflare Bad Config Outage", "how one typo knocked half the internet offline"),
        ("The Leap Second Bug", "when one extra second froze Linux servers worldwide"),
        ("AI Data Center Power Surge", "why Silicon Valley is buying nuclear plants"),
    ],
    "vox": [
        ("US Housing Supply Crunch", "why starter homes vanished after 2008"),
        ("Panama Canal Bottleneck", "how drought in Panama spikes US store prices"),
        ("The Credit Card Rewards Engine", "how hidden swipe fees fund free flights"),
    ],
    "3b1b": [
        ("Public Key Encryption", "how prime numbers lock every dollar online"),
        ("The Birthday Paradox", "why 23 strangers break human probability instinct"),
        ("Error-Correcting Codes", "how scratched disks and Mars rovers fix broken data"),
    ],
    "dataviz": [
        ("Rise of US AI Spending", "how billions shifted from apps to GPU clusters"),
        ("50 Years of US Home Prices", "comparing wages vs mortgage reality since 1975"),
        ("Fastest-Growing US Power Sources", "solar, gas, battery, and nuclear race"),
    ],
    "sysdesign": [
        ("How Visa Clears a Swipe in 2 Seconds", "the hidden fraud and bank relay race"),
        ("How Netflix Streams Without Buffering", "edge servers placed inside your ISP"),
        ("How Air Traffic Control Tracks 45,000 Flights", "layered radar safety nets across the US"),
    ],
    "shorts_quiz": [
        ("3 US Money Myths Most Adults Believe", "credit scores, taxes, and inflation traps"),
        ("Can You Spot the Hidden Engineering Flaw?", "bridges, planes, and software bugs"),
        ("3 Mind-Bending Geography Facts About America", "distances, borders, and time zones"),
    ],
    "character_explainer": [
        ("Why Your Phone Battery Dies Faster in Winter", "lithium ions freezing in real time"),
        ("How Insurance Actually Makes Billions", "risk pools, float cash, and rare disasters"),
        ("Why Airplane Windows Have Tiny Holes", "cabin pressure fighting 35,000 feet"),
    ],
    "us_money_econ": [
        ("US Housing Inventory", "why starter homes vanished after 2008"),
        ("Credit Card Rewards", "how hidden merchant fees fund free flights"),
        ("US National Debt Interest", "why interest rates move every mortgage"),
    ],
    "us_tech_ai": [
        ("AI Data Center Power Demand", "why Big Tech is buying nuclear energy"),
        ("Cloudflare Outages", "how one bad config breaks half the web"),
        ("Zero-Day Software Exploits", "the secret market for hidden bugs"),
    ],
}


def _slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    short = hashlib.md5(text.encode("utf-8")).hexdigest()[:6]
    return f"{slug[:36]}-{short}"


def _extract_json_block(text: str) -> Optional[Dict[str, Any]]:
    text = text.strip()
    fence = re.search(r"```(?:json)?\s*(\{.*\})\s*```", text, re.S)
    if fence:
        text = fence.group(1)
    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end <= start:
        return None
    try:
        return json.loads(text[start : end + 1])
    except json.JSONDecodeError:
        return None


def call_free_llm(prompt: str, config: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Try no-card free-tier Gemini models, then Groq free tier. Returns parsed JSON or None."""
    llm_cfg = config.get("llm", {})
    providers = llm_cfg.get("providers", ["gemini", "groq", "offline"])
    temperature = float(llm_cfg.get("temperature", 0.85))
    system_prompt = (
        "You are an elite US YouTube storytelling writer. "
        "Write punchy, high-retention, human-sounding stories with concrete numbers, tension, and real twists. "
        "Never use generic filler sentences or repeat phrases across parts. Return ONLY valid JSON."
    )

    for provider in providers:
        if provider == "gemini":
            key = os.getenv("GEMINI_API_KEY", "").strip()
            if not key:
                continue
            gemini_models = llm_cfg.get("gemini_models") or [
                llm_cfg.get("gemini_model", "gemini-3.8-flash"),
                "gemini-3.5-flash-lite",
            ]
            for model in gemini_models:
                url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}"
                payload = {
                    "systemInstruction": {"parts": [{"text": system_prompt}]},
                    "contents": [{"parts": [{"text": prompt}]}],
                    "generationConfig": {
                        "temperature": temperature,
                        "responseMimeType": "application/json",
                    },
                }
                try:
                    r = requests.post(url, json=payload, timeout=45)
                    if r.status_code == 429:
                        print(f"[LLM] Gemini {model} rate-limited (429), trying fallback...")
                        continue
                    r.raise_for_status()
                    text = r.json()["candidates"][0]["content"]["parts"][0]["text"]
                    parsed = _extract_json_block(text)
                    if parsed:
                        parsed["_llm_provider"] = f"gemini:{model}"
                        return parsed
                except Exception as exc:
                    print(f"[LLM] Gemini {model} unavailable ({type(exc).__name__}), trying fallback...")
                    continue

        elif provider == "groq":
            key = os.getenv("GROQ_API_KEY", "").strip()
            if not key:
                continue
            groq_models = llm_cfg.get("groq_models") or [
                llm_cfg.get("groq_model", "openai/gpt-oss-120b"),
                "qwen/qwen3.8-27b",
            ]
            url = "https://api.groq.com/openai/v1/chat/completions"
            headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}
            for model in groq_models:
                payload = {
                    "model": model,
                    "temperature": temperature,
                    "response_format": {"type": "json_object"},
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": prompt},
                    ],
                }
                try:
                    r = requests.post(url, headers=headers, json=payload, timeout=45)
                    if r.status_code == 429:
                        print(f"[LLM] Groq {model} rate-limited (429), trying fallback...")
                        continue
                    r.raise_for_status()
                    text = r.json()["choices"][0]["message"]["content"]
                    parsed = _extract_json_block(text)
                    if parsed:
                        parsed["_llm_provider"] = f"groq:{model}"
                        return parsed
                except Exception as exc:
                    print(f"[LLM] Groq {model} unavailable ({type(exc).__name__}), trying fallback...")
                    continue

    return None


def _build_dynamic_offline_series(
    niche_id: str,
    style_id: str,
    trends: Dict[str, List[str]],
    completed_ids: set,
    rng: random.Random,
) -> Dict[str, Any]:
    """Synthesize a brand-new 3-part series dynamically without any API key."""
    # Prefer live US trend seed when present for fresh tech/what-if videos
    live_pool = trends.get("google_trends_us", []) + trends.get("hacker_news_top", [])
    bucket_key = style_id if style_id in DYNAMIC_SEEDS else niche_id
    seeds = DYNAMIC_SEEDS.get(bucket_key, DYNAMIC_SEEDS["what_if"])
    subject, impact = rng.choice(seeds)

    if live_pool and rng.random() < 0.25 and style_id in {"fireship", "vox", "dataviz"}:
        trend_term = live_pool[0][:48].strip()
        title = f"What America Needs to Know About {trend_term}"
        short_title = f"{trend_term} Explained"
        thumb_text = trend_term.upper()[:18]
        subject = trend_term
        impact = "US consumers, tech, and money"
    elif style_id == "what_if":
        title = f"What If {subject} Vanished Overnight in America?"
        short_title = f"No {subject}?"
        thumb_text = f"NO {subject.split()[0].upper()}!"
    elif style_id == "what_would_you_do":
        title = f"{subject}: What Would You Do First?"
        short_title = "Pick A, B, or C!"
        thumb_text = "PICK A, B, OR C"
    elif style_id == "history_story":
        title = f"How {subject} Secretly Rewired Modern America"
        short_title = f"Story of {subject}"
        thumb_text = subject.upper()[:18]
    elif subject.lower().startswith(("how ", "why ", "can ", "3 ", "5 ", "50 ")):
        title = subject
        short_title = subject[:34]
        thumb_text = " ".join(subject.split()[:3]).upper()[:18]
    elif style_id == "dataviz":
        title = f"The Wild Data Behind {subject}"
        short_title = f"{subject} in Numbers"
        thumb_text = subject.upper()[:18]
    elif style_id == "shorts_quiz":
        title = f"Can You Pass This Quiz on {subject}?"
        short_title = f"{subject} Quiz!"
        thumb_text = "CAN YOU GUESS?"
    else:
        title = f"The Hidden System Behind {subject}"
        short_title = f"{subject} Decoded"
        thumb_text = subject.upper()[:18]

    topic_id = _slugify(title)
    if topic_id in completed_ids:
        title = f"{title} (Deep Dive)"
        topic_id = _slugify(title)

    return {
        "topic_id": topic_id,
        "niche": niche_id,
        "style": style_id,
        "title": title,
        "short_title": short_title,
        "thumb_text": thumb_text,
        "keywords": [subject.lower(), f"{subject.lower()} explained", "usa documentary", "how it works"],
        "domain": niche_id.replace("_", " ").title(),
        "total_parts": 3,
        "parts": [
            {
                "subtitle": f"Why {subject} Matters More Than You Think",
                "hook_stat": f"Most Americans interact with {subject} every day without realizing how fragile the chain really is.",
                "conflict": f"Behind the scenes, {subject} quietly drives {impact}. When one link fails, the ripple hits far beyond one industry.",
                "visual_fact": f"Experts point out that modern reliability hides decades of trial, failure, and expensive redesigns.",
                "breakthrough": f"To really see the stakes, we need to strip away the surface and watch the core mechanism step by step.",
                "cliffhanger": f"That sets the trap—Part 2 opens the hood on {subject} and shows what breaks first.",
                "choices": [
                    {"id": "A", "label": "React Immediately", "risk": "High panic mistake risk"},
                    {"id": "B", "label": "Wait for Official News", "risk": "May miss critical window"},
                    {"id": "C", "label": "Follow Backup Plan", "risk": "Lowest risk, best odds"},
                ]
                if style_id == "what_would_you_do"
                else None,
                "metrics": [
                    {"label": "Daily US Impact", "value": 85, "unit": "%"},
                    {"label": "Hidden Dependencies", "value": 12, "unit": "x"},
                    {"label": "Margin for Error", "value": 5, "unit": "%"},
                ],
                "timeline": [
                    {"year": "PHASE 1", "event": f"Initial shift hits {subject}"},
                    {"year": "PHASE 2", "event": "Hidden bottlenecks surface"},
                    {"year": "PHASE 3", "event": f"Ripple reaches {impact[:28]}"},
                    {"year": "PHASE 4", "event": "System forced to adapt"},
                ],
            },
            {
                "subtitle": f"The Chain Reaction Inside {subject}",
                "hook_stat": f"Here's the part almost nobody notices until it's too late: {subject} relies on feedback loops.",
                "conflict": f"Once demand spikes or a single constraint trips, costs compound exponentially across {impact}.",
                "visual_fact": "Redundancy is expensive in calm years—so systems quietly optimize it away right before the stress test arrives.",
                "breakthrough": "Comparing real-world data against the textbook model reveals exactly where the weakest point hides.",
                "cliffhanger": "Now you know how it breaks—Part 3 reveals the winning outcome and what comes next.",
                "diagram_nodes": ["Trigger", "Bottleneck", "Feedback Loop", "US Ripple", "Breaking Point"],
                "metrics": [
                    {"label": "Cascade Speed", "value": 4, "unit": "x"},
                    {"label": "Buffer Shrink", "value": 60, "unit": "%"},
                    {"label": "Recovery Lag", "value": 14, "unit": "days"},
                ],
            },
            {
                "subtitle": "The Verdict: What Happens Next",
                "hook_stat": f"The real lesson of {subject} isn't fear—it's spotting the bottleneck before everyone else does.",
                "conflict": f"Winners adapt early by building simple resilience around {impact} instead of waiting for headlines.",
                "visual_fact": "History shows every major turning point rewards preparation over panic.",
                "breakthrough": f"From early experiments to today's US-scale systems, {subject} keeps rewriting the rules every decade.",
                "cliffhanger": "Subscribe for the next automated US series—and comment the next topic we should break down.",
                "bars": [
                    {"label": "Unprepared", "value": 24},
                    {"label": "Reactive", "value": 48},
                    {"label": "Informed", "value": 76},
                    {"label": "Resilient", "value": 94},
                ],
                "metrics": [
                    {"label": "Long-Term Upside", "value": 92, "unit": "%"},
                    {"label": "Preparedness Gap", "value": 68, "unit": "%"},
                    {"label": "Future Impact", "value": 10, "unit": "x"},
                ],
            },
        ],
    }


def generate_new_series_plan(
    niche: Dict[str, Any],
    style_id: str,
    trends: Dict[str, List[str]],
    completed_ids: set,
    config: Dict[str, Any],
    rng: Optional[random.Random] = None,
) -> Dict[str, Any]:
    """Generate a fresh 3-part USA-focused series via free LLM or smart offline engine."""
    rng = rng or random.Random()
    niche_id = niche["id"]
    avoid_list = sorted(list(completed_ids))[-20:]

    prompt = f"""
Create a gripping, high-retention 3-part YouTube series plan for a USA audience (American English, USD, US context).
Target niche: {niche['label']} ({niche_id})
Visual style: {style_id}
Live US trends for inspiration (pick one ONLY if it genuinely fits, otherwise invent an evergreen viral topic): {json.dumps(trends)}
Avoid repeating these completed topic IDs: {json.dumps(avoid_list)}

YouTuber rules:
- Part 1: Cold-open shocking hook (NO 'welcome'), real stakes, partial payoff, BIG cliffhanger ending leading to Part 2.
- Part 2: 1-sentence continuation bridge, deeper mechanism/escalation, cliffhanger leading to Part 3.
- Part 3: Satisfying final payoff, verdict/future, call to comment & subscribe.
- If style is "what_would_you_do", Part 1 MUST end on an A/B/C choice question and Part 2 MUST reveal winner vs eliminated options.
- Title must front-load curiosity (under 58 chars), NO 'Part 1' in title field.
- thumb_text MUST be 2-4 punchy uppercase words max.

Return strictly this JSON structure:
{{
  "title": "Curiosity-driven series title",
  "short_title": "Punchy 3-5 word Short title",
  "thumb_text": "MAX 4 WORDS",
  "keywords": ["kw1", "kw2", "kw3", "kw4"],
  "domain": "Short category label",
  "parts": [
    {{
      "subtitle": "Episode subtitle",
      "hook_stat": "Shocking 1-sentence cold open",
      "conflict": "2 crisp sentences explaining stakes",
      "visual_fact": "1 specific verifiable-sounding stat or mechanism",
      "breakthrough": "1-2 sentences of insight or twist",
      "cliffhanger": "1 sentence pulling viewer straight to the next part",
      "metrics": [{{"label": "Metric A", "value": 80, "unit": "%"}}, {{"label": "Metric B", "value": 12, "unit": "x"}}, {{"label": "Metric C", "value": 45, "unit": "m"}}],
      "timeline": [{{"year": "STEP 1", "event": "Short label"}}, {{"year": "STEP 2", "event": "Short label"}}, {{"year": "STEP 3", "event": "Short label"}}, {{"year": "STEP 4", "event": "Short label"}}],
      "bars": [{{"label": "A", "value": 25}}, {{"label": "B", "value": 55}}, {{"label": "C", "value": 88}}],
      "diagram_nodes": ["Input", "Mechanism", "Bottleneck", "Output"],
      "choices": [{{"id": "A", "label": "Option A", "risk": "Short risk"}}, {{"id": "B", "label": "Option B", "risk": "Short risk"}}, {{"id": "C", "label": "Option C", "risk": "Short risk"}}],
      "code_lines": ["// optional for fireship style"]
    }}
  ]
}}
Provide exactly 3 parts.
"""
    brain_mode = config.get("brain", {}).get("mode", "algorithm_only")
    llm_plan = None if brain_mode == "algorithm_only" else call_free_llm(prompt, config)
    if llm_plan and isinstance(llm_plan.get("parts"), list) and len(llm_plan["parts"]) >= 2:
        topic_id = _slugify(llm_plan.get("title", "series"))
        llm_plan["topic_id"] = topic_id
        llm_plan["niche"] = niche_id
        llm_plan["style"] = style_id
        llm_plan["total_parts"] = len(llm_plan["parts"])
        llm_plan["source"] = llm_plan.pop("_llm_provider", "llm")
        return llm_plan

    # Strictly match requested style_id so round-robin cycles through every style one after another
    exact_candidates = [
        bp
        for bp in TOPIC_BLUEPRINTS
        if _slugify(bp["title"]) not in completed_ids and bp["style"] == style_id
    ]
    if exact_candidates:
        bp = json.loads(json.dumps(rng.choice(exact_candidates)))
        bp["topic_id"] = _slugify(bp["title"])
        bp["total_parts"] = len(bp["parts"])
        bp["source"] = "offline_curated_blueprint"
        return bp

    # Generate a brand-new random story-driven 3-part topic strictly in style_id!
    dyn = _build_dynamic_offline_series(niche_id, style_id, trends, completed_ids, rng)
    dyn["source"] = "offline_dynamic_synthesizer"
    return dyn
