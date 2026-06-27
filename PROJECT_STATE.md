# PROJECT_STATE.md

## Project Summary

Automated outreach pipeline for local businesses without websites. The system scrapes Google Maps search targets, cleans the resulting data, generates personalized WhatsApp messages with an LLM, and writes the output to Google Sheets.

## Architecture

- Orchestration: `src/pipeline_runner.py`
- Ingestion: CSV reader and scraper refresh utilities
- Data preparation: filtering, phone formatting, and validation
- Profile building: structured business records for prompt input
- Generation: parallel AI message workers
- Quality control: variation checking
- Export: Google Sheets writer
- Monitoring: local dashboard and status file updates

## Implementation Notes

- Language: Python 3.11
- Storage: CSV plus Google Sheets, no database
- Concurrency: `asyncio`
- Model calls: Groq API
- Scraping: Docker-based Google Maps scraper
- UI: local HTML/CSS/JavaScript dashboard

## Runtime Configuration

- `MESSAGE_AGENT_COUNT` controls the number of parallel generation workers.
- `AUTO_SCRAPE` controls whether the scraper runs automatically.
- `GOOGLE_CREDENTIALS_FILE` and `GOOGLE_SHEET_NAME` control Sheets export.
