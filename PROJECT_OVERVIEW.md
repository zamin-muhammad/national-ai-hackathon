# PHANTOM Overview

PHANTOM stands for Prospect Harvesting, AI-powered Normalization, Targeting & Outreach Machine.

## What This Project Does

This project is an automated lead-generation and outreach pipeline for local businesses that do not yet have a website.
It collects business data from Google Maps, filters for prospects with a clear website gap, normalizes contact details,
builds a structured business profile for each lead, generates a personalized WhatsApp outreach message with an LLM,
checks for message diversity, and writes the final output to Google Sheets for downstream use.

The intended outcome is a repeatable AI-assisted sales workflow:

1. Identify businesses that are likely to benefit from a new website.
2. Enrich and clean the data so it is usable for outreach.
3. Generate a personalized message for each lead.
4. Export the results in a format that can be reviewed or sent externally.

## Core Product Idea

The business logic is simple but practical:

- Target local businesses from Google Maps search terms.
- Keep only businesses that do not already have a website.
- Validate that each lead has enough contact information to be used in outreach.
- Use AI to draft short WhatsApp messages that sound human, specific, and relevant.
- Store the final lead list in Google Sheets so it can be reviewed, shared, or connected to a sending tool.

This is not a chatbot product and not a public web app. It is a pipeline-oriented automation system built for lead sourcing, message generation, and outbound sales execution.

## End-to-End Pipeline

The workflow in `src/pipeline_runner.py` is the main orchestration entry point.

### 1. Google Maps scrape

The pipeline can launch the Google Maps scraper inside Docker and read target search queries from `queries.txt`.
The scraper writes raw results to `gmaps-output/results.csv`.

### 2. CSV preparation

The scraper output is normalized into the column schema expected by the rest of the pipeline.
For example, fields such as `title`, `review_rating`, and `review_count` are mapped to internal names like `name`, `rating`, and `reviews`.

### 3. CSV ingestion

`src/csv_reader.py` loads the cleaned CSV into a Pandas DataFrame and preserves phone numbers as strings so formatting is not damaged by numeric conversion.

### 4. Lead filtering

`src/data_filter.py` removes businesses that already have a website.
This is the key qualification step because the outreach is aimed at businesses with a clear web presence gap.

### 5. Phone normalization

`src/phone_formatter.py` converts phone numbers into E.164 format.
It uses country inference from address-like fields, default country fallbacks, and a set of dialing rules for the Gulf region.

### 6. Data validation

`src/data_validator.py` removes rows that are missing a business name or a usable phone number.
This prevents bad records from reaching the AI generation and export stages.

### 7. Profile construction

`src/profile_builder.py` converts each row into a compact profile dictionary.
That profile becomes the prompt payload for the language model.

### 8. AI message generation

`src/message_generator.py` loads a prompt template from `prompts/whatsapp_message.txt`, injects business-specific fields, and sends the request to the LLM.
The model returns a short WhatsApp-style outreach message.

### 9. Parallel dispatch

`src/agent_dispatcher.py` and `src/message_worker.py` split the profile list across multiple concurrent agents using `asyncio`.
This increases throughput while keeping each generation call isolated.

### 10. Variation control

`src/variation_checker.py` rejects messages that are too similar to earlier ones.
This is a lightweight anti-duplication layer that improves campaign quality and reduces repetitive output.

### 11. Google Sheets export

`src/sheets_writer.py` writes the final data to Google Sheets.
It stores the business name, normalized phone number, generated message, and status for each lead.

### 12. Live status dashboard

`src/dashboard_server.py` serves a local dashboard and exposes simple API endpoints for pipeline status, target editing, and a small RAG helper.
`src/status_writer.py` updates `ui/status.json` so the frontend can show stage-by-stage progress.

## Technical Concepts Used

### Retrieval-Augmented Generation

The project includes a lightweight local RAG helper in `src/rag_helper.py`.
It tokenizes project notes, query text, and prompt files, then retrieves the most relevant local context by lexical overlap.
This is not vector search, but it follows the same architectural principle: retrieve relevant context before answering.

### Prompt Engineering

The message template in `prompts/whatsapp_message.txt` constrains the model to produce short, direct WhatsApp copy.
The prompt specifies tone, length, sentence structure, and forbidden content such as links, formal phrasing, and meta-language about AI.

### Structured Prompt Conditioning

The business profile is passed into the prompt as structured fields:

- business name
- category
- location
- star rating
- review count
- phone number

This is basic prompt conditioning. The model is not asked to infer the business from raw text alone; it receives a constrained feature set so the generated message is more controllable.

### Multi-Agent Parallelism

The system uses multiple message agents to process different profile chunks concurrently.
This is an application-level parallelization pattern built with `asyncio`, not a separate autonomous-agent framework.

### Rate Limiting and Retry Handling

`src/message_generator.py` includes request pacing and retry logic for API rate limits.
That protects the system from burst failures when the upstream model provider throttles requests.

### Data Normalization

Several modules perform normalization before AI generation:

- CSV column cleaning
- phone formatting to E.164
- whitespace trimming
- target deduplication

This is important because LLMs are only as reliable as the input features they receive.

### Data Validation

The validator removes incomplete or malformed records before export.
This is a standard ETL quality gate and helps keep downstream Sheets output clean.

### Deterministic Post-Processing

The variation checker applies deterministic similarity control after generation.
This is a non-LLM safeguard that reduces repeated copies of the same message across leads.

### External Tool Integration

The pipeline integrates multiple external systems:

- Google Maps scraper running in Docker
- Groq-hosted LLM inference
- Google Sheets API
- Google service account authentication

The code treats these as infrastructure dependencies and handles them separately from the core transformation logic.

## Architecture Summary

The project follows a simple ETL plus generation architecture:

- Extract: Google Maps search results
- Transform: filter, normalize, validate, profile
- Generate: LLM-based WhatsApp message drafting
- Load: Google Sheets export

This makes the system easy to reason about because each stage has a single responsibility and a clear data contract.

## Main Data Artifacts

- `queries.txt`: target search queries used by the scraper
- `gmaps-output/results.csv`: raw scraper output
- `data/raw/input.csv`: pipeline CSV input if scraping is bypassed
- `ui/status.json`: current pipeline stage and progress state
- Google Sheets output: final outreach table

## Operational Notes

- The pipeline is written in Python 3.11.
- It uses Pandas for tabular transformations.
- It relies on environment variables for runtime configuration.
- It can run in fully automated mode or reuse existing scraper output.
- It is designed as a local operational tool, not a hosted SaaS backend.

## Quality Controls

The project includes a few practical safeguards:

- Missing columns are checked early.
- Bad phone numbers are filtered out before export.
- Generated messages are checked for similarity.
- Sheet rows are still written even if some generations fail.
- Pipeline state is persisted for UI visibility and debugging.

The tests in `tests/` cover important normalization and export behavior, especially phone formatting and row-to-sheet mapping.

## Technical Stack

- Python
- Pandas
- asyncio
- Groq API
- Groq-hosted LLM inference workflow
- Google Sheets API via `gspread`
- Google service account authentication
- Docker-based Google Maps scraping
- Plain HTML, CSS, and JavaScript for the local dashboard

## In Plain Terms

This project is an AI-assisted outreach machine.
It finds businesses that probably need a website, prepares the contact data, writes a personalized WhatsApp pitch for each business, and exports everything in a clean operational format.

The important technical part is not just using an LLM. The system combines data extraction, normalization, validation, parallel inference, prompt design, and post-generation quality checks into one pipeline that can be run repeatedly.
