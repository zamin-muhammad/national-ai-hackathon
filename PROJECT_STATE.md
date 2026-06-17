# PROJECT_STATE.md

## What this system does
Automated pipeline that scrapes Google Maps for businesses without websites in UAE,
generates a personalized WhatsApp message per business using Gemini AI (via 3 parallel
Message Agents), writes the results to Google Sheets, and sends messages via SheetWA.
Goal: secure web design clients at $300-800 per site.

## Agent Architecture
- Build-Time: Orchestrator, Spec Writer, Debug, Review (4 Claude conversation roles)
- Runtime: Data Agent (M1-4), Profile Agent (M5), Message Agents A/B/C (M6-8, parallel),
  QA Agent (M9), Output Agent (M10) — controlled by pipeline_runner.py (M11)
- Parallelism: MESSAGE_AGENT_COUNT=3 in .env (default)

## Build Order Status
1.  csv_reader.py          [NOT STARTED]
2.  data_filter.py         [NOT STARTED]
3.  phone_formatter.py     [NOT STARTED]
4.  data_validator.py      [NOT STARTED]
5.  profile_builder.py     [NOT STARTED]
6.  message_generator.py   [NOT STARTED]
7.  message_worker.py      [NOT STARTED]
8.  agent_dispatcher.py    [NOT STARTED]
9.  variation_checker.py   [NOT STARTED]
10. sheets_writer.py       [NOT STARTED]
11. pipeline_runner.py     [NOT STARTED]

## Completed Module Interfaces
[None yet]

## Key Decisions Log
- Language: Python 3.11
- No database — CSV + Google Sheets only
- AI: Gemini 2.0 Flash (free tier)
- Parallelism: asyncio (standard library) — 3 concurrent message agents
- Sending: SheetWA (external, not our code)
- Scraper: gosom/google-maps-scraper (developer runs separately)
- No web framework — plain CLI scripts only

## Known Issues / Deviations
[None yet]

## Current Focus
Build Module 1: csv_reader.py
