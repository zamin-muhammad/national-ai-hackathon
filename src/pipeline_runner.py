import asyncio
import os
import traceback

from dotenv import load_dotenv

from src.agent_dispatcher import dispatch_agents
from src.csv_reader import read_csv
from src.dashboard_server import start_dashboard
from src.data_filter import filter_no_website
from src.data_validator import validate
from src.phone_formatter import format_phones
from src.profile_builder import build_profiles
from src.scrape_refresh import env_flag, prepare_pipeline_csv, run_google_maps_scraper
from src.sheets_writer import write_to_sheets
from src.status_writer import write_status
from src.variation_checker import passes_variation_check


load_dotenv()


async def main():
    step_name = "startup"
    stage_id = "csv_reader"
    completed = []
    print("[Pipeline] Starting WhatsApp Outreach Pipeline")
    start_dashboard()

    try:
        csv_path = os.getenv("CSV_PATH", "data/raw/input.csv")
        n_agents = int(os.getenv("MESSAGE_AGENT_COUNT", "3"))

        step_name = "Google Maps scrape"
        stage_id = "scraper"
        write_status("scraper", completed=completed)
        if env_flag("AUTO_SCRAPE", default=True):
            run_google_maps_scraper()
        else:
            print("[Scraper] AUTO_SCRAPE is off. Reusing existing scraper output.")
        completed.append("scraper")
        print("[Pipeline] Phase complete: Google Maps scrape")

        step_name = "CSV prepare"
        stage_id = "csv_prepare"
        write_status("csv_prepare", completed=completed)
        csv_path = str(prepare_pipeline_csv(csv_path))
        completed.append("csv_prepare")
        print("[Pipeline] Phase complete: CSV prepare")

        step_name = "CSV load"
        stage_id = "csv_reader"
        write_status("csv_reader", completed=completed)
        df = read_csv(csv_path)
        completed.append("csv_reader")
        print("[Pipeline] Phase complete: CSV load")

        step_name = "filter"
        stage_id = "filter"
        write_status("filter", completed=completed)
        df = filter_no_website(df)
        completed.append("filter")
        print("[Pipeline] Phase complete: filter")

        step_name = "phone format"
        stage_id = "phone_formatter"
        write_status("phone_formatter", completed=completed)
        df = format_phones(df)
        completed.append("phone_formatter")
        print("[Pipeline] Phase complete: phone format")

        step_name = "validate"
        stage_id = "validator"
        write_status("validator", completed=completed)
        df = validate(df)
        completed.append("validator")
        print("[Pipeline] Phase complete: validate")

        step_name = "profile build"
        stage_id = "profile_builder"
        write_status("profile_builder", completed=completed)
        profiles = [build_profiles(row) for _, row in df.iterrows()]
        completed.append("profile_builder")
        print(f"[Pipeline] Built {len(profiles)} profiles.")
        print("[Pipeline] Phase complete: profile build")

        step_name = "message generation"
        stage_id = "agents"
        write_status(
            "agents",
            active_agents=list(range(1, n_agents + 1)),
            total_agents=n_agents,
            completed=completed,
        )
        raw_results = await dispatch_agents(profiles, n_agents)
        completed.append("agents")
        print("[Pipeline] Phase complete: message generation")

        step_name = "variation check"
        stage_id = "variation_check"
        write_status("variation_check", completed=completed)
        seen_messages = []
        final_results = []
        accepted_count = 0
        for result in raw_results:
            message = result.get("message", "")
            status = result.get("status", "ERROR")
            if status != "OK":
                final_results.append({**result, "message": message, "status": status})
                continue

            if passes_variation_check(message, seen_messages):
                seen_messages.append(message)
                final_results.append(result)
                accepted_count += 1
            else:
                final_results.append(
                    {**result, "message": message, "status": "VARIATION_REJECTED"}
                )
        completed.append("variation_check")
        print(f"[Pipeline] Variation check accepted {accepted_count} messages.")
        print("[Pipeline] Phase complete: variation check")

        step_name = "Google Sheets write"
        stage_id = "sheets_writer"
        credentials_file = os.getenv("GOOGLE_CREDENTIALS_FILE")
        write_status("sheets_writer", completed=completed)
        write_to_sheets(df, final_results)

        if credentials_file and not os.path.exists(credentials_file):
            write_status(
                "sheets_writer",
                completed=completed,
                error=(
                    f"Could not find Google credentials file '{credentials_file}'. "
                    "Set GOOGLE_CREDENTIALS_FILE to a valid service account JSON file path."
                ),
            )
            return

        completed.append("sheets_writer")
        write_status("done", completed=completed)
        print("[Pipeline] Done.")
    except Exception as e:
        write_status(stage=stage_id, completed=completed, error=str(e))
        print(f"[Pipeline] FAILED at step: {step_name} — {e}")
        print(traceback.format_exc())
        raise


if __name__ == "__main__":
    asyncio.run(main())
