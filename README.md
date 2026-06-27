# PHANTOM

Prospect Harvesting, AI-powered Normalization, Targeting & Outreach Machine

## Acronym breakdown

- P: Prospect discovery
- H: Harvesting
- A: AI message generation
- N: Normalization
- T: Targeting
- O: Outreach
- M: Machine

An automated lead-generation pipeline that finds local businesses on Google Maps, filters for businesses without a website, normalizes contact data, generates personalized WhatsApp outreach messages with an LLM, and exports the final results to Google Sheets.

## What it does

1. Reads target search queries from `queries.txt`.
2. Runs the Google Maps scraper in Docker, or reuses existing scraper output.
3. Cleans and normalizes the CSV data.
4. Keeps only businesses without a website.
5. Formats phone numbers into E.164.
6. Validates rows before generation.
7. Builds structured business profiles.
8. Generates short, personalized WhatsApp messages with AI.
9. Rejects duplicate-looking outputs.
10. Writes the final results to Google Sheets.

## Project structure

- `src/pipeline_runner.py` orchestrates the full pipeline.
- `src/scrape_refresh.py` runs the Google Maps scraper and prepares CSV input.
- `src/data_filter.py` removes leads that already have a website.
- `src/phone_formatter.py` normalizes phone numbers.
- `src/data_validator.py` removes incomplete rows.
- `src/profile_builder.py` converts rows into prompt-ready profiles.
- `src/message_generator.py` calls the language model using a prompt template.
- `src/message_worker.py` and `src/agent_dispatcher.py` process profiles in parallel.
- `src/variation_checker.py` blocks overly similar messages.
- `src/sheets_writer.py` exports results to Google Sheets.
- `src/dashboard_server.py` serves the local status dashboard.

## Technical highlights

- Python 3.11
- Pandas for tabular data processing
- asyncio for parallel message generation
- Prompt engineering with a structured WhatsApp template
- E.164 phone normalization
- Deterministic validation and variation checks
- Google Sheets integration with service account authentication
- Docker-based Google Maps scraping
- Local dashboard for pipeline monitoring

## Requirements

- Python 3.11+
- Docker Desktop, if you want to run the Google Maps scraper
- A Groq API key
- A Google service account JSON file
- A Google Sheet shared with that service account

## Setup

Install dependencies:

```bash
pip install -r requirements.txt
```

Create a `.env` file from the example values and fill in your own credentials.

## Environment variables

Use `.env.example` as the reference.

- `GROQ_API_KEY`
- `GROQ_MIN_REQUEST_INTERVAL_SECONDS`
- `GROQ_MAX_RETRIES`
- `CSV_PATH`
- `MESSAGE_AGENT_COUNT`
- `AUTO_SCRAPE`
- `GMAPS_SCRAPER_IMAGE`
- `GMAPS_SCRAPER_DEPTH`
- `GMAPS_EXIT_ON_INACTIVITY`
- `GMAPS_SCRAPER_ARGS`
- `GOOGLE_CREDENTIALS_FILE`
- `GOOGLE_SHEET_NAME`
- `PHONE_DEFAULT_COUNTRY_CODE`

## Running the pipeline

```bash
python -m src.pipeline_runner
```

The pipeline will:

- open the local dashboard,
- update `ui/status.json`,
- generate outreach messages,
- and write the output to Google Sheets.

## Local dashboard

The project includes a small local dashboard in `ui/` that shows pipeline progress, target queries, and RAG-based helper responses.
It is started automatically by the pipeline runner.

## Notes

- Secrets are not stored in the repository.
- `.env` and `google_credentials.json` are ignored by Git.
- The repository is structured as an operational pipeline, not a hosted web application.
