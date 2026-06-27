import os
import shlex
import shutil
import subprocess
from pathlib import Path

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]
QUERIES_FILE = PROJECT_ROOT / "queries.txt"
SCRAPER_OUTPUT_DIR = PROJECT_ROOT / "gmaps-output"
SCRAPER_RESULTS = SCRAPER_OUTPUT_DIR / "results.csv"
PENDING_RESULTS = SCRAPER_OUTPUT_DIR / "results.pending.csv"

COLUMN_RENAMES = {
    "title": "name",
    "review_rating": "rating",
    "review_count": "reviews",
}


def env_flag(name: str, default: bool = True) -> bool:
    value = os.getenv(name)
    if value is None:
        return default

    return value.strip().lower() not in {"0", "false", "no", "off"}


def read_queries() -> list[str]:
    if not QUERIES_FILE.exists():
        raise FileNotFoundError(
            "queries.txt was not found. Add at least one Google Maps search target."
        )

    queries = [
        line.strip()
        for line in QUERIES_FILE.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    if not queries:
        raise ValueError("queries.txt is empty. Add at least one Google Maps search target.")

    return queries


def build_scraper_command() -> list[str]:
    docker_path = shutil.which("docker")
    if not docker_path:
        raise RuntimeError(
            "Docker was not found on PATH. Install/start Docker Desktop, or set "
            "AUTO_SCRAPE=0 to reuse the existing CSV."
        )

    image = os.getenv("GMAPS_SCRAPER_IMAGE", "gosom/google-maps-scraper")
    depth = os.getenv("GMAPS_SCRAPER_DEPTH", "1")
    inactivity = os.getenv("GMAPS_EXIT_ON_INACTIVITY", "3m")

    command = [
        docker_path,
        "run",
        "--rm",
        "-v",
        f"{QUERIES_FILE}:/queries.txt:ro",
        "-v",
        f"{SCRAPER_OUTPUT_DIR}:/out",
        image,
        "-input",
        "/queries.txt",
        "-results",
        "/out/results.pending.csv",
        "-depth",
        depth,
        "-exit-on-inactivity",
        inactivity,
    ]

    extra_args = os.getenv("GMAPS_SCRAPER_ARGS", "").strip()
    if extra_args:
        command.extend(shlex.split(extra_args, posix=os.name != "nt"))

    return command


def run_google_maps_scraper() -> Path:
    queries = read_queries()
    SCRAPER_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    if PENDING_RESULTS.exists():
        PENDING_RESULTS.unlink()

    print("[Scraper] Refreshing Google Maps data.")
    print("[Scraper] Targets:")
    for query in queries:
        print(f"[Scraper] - {query}")

    command = build_scraper_command()
    subprocess.run(command, cwd=PROJECT_ROOT, check=True)

    if not PENDING_RESULTS.exists():
        raise FileNotFoundError(
            "The scraper finished but did not create gmaps-output/results.pending.csv."
        )

    PENDING_RESULTS.replace(SCRAPER_RESULTS)
    print(f"[Scraper] Done. Saved raw results to {SCRAPER_RESULTS.relative_to(PROJECT_ROOT)}")
    return SCRAPER_RESULTS


def prepare_pipeline_csv(output_path: str | Path) -> Path:
    output_file = Path(output_path)
    if not output_file.is_absolute():
        output_file = PROJECT_ROOT / output_file

    if not SCRAPER_RESULTS.exists():
        raise FileNotFoundError(
            "gmaps-output/results.csv was not found. Run the scraper before the pipeline."
        )

    print("[CSV Prep] Converting scraper output for the outreach pipeline.")
    df = pd.read_csv(SCRAPER_RESULTS, dtype=str)
    df = df.rename(columns=COLUMN_RENAMES)

    output_file.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(output_file, index=False)

    print(f"[CSV Prep] Saved {len(df)} rows to {output_file.relative_to(PROJECT_ROOT)}")
    print(f"[CSV Prep] Columns now are: {list(df.columns)}")
    return output_file
