import json
import os
from datetime import datetime


VALID_STAGES = {
    "scraper",
    "csv_prepare",
    "csv_reader",
    "filter",
    "phone_formatter",
    "validator",
    "profile_builder",
    "agents",
    "variation_check",
    "sheets_writer",
    "done",
}


def write_status(
    stage: str,
    active_agents: list = None,
    total_agents: int = 0,
    completed: list = None,
    error: str = None,
) -> None:
    if stage not in VALID_STAGES:
        raise ValueError(f"Invalid pipeline stage: {stage}")

    os.makedirs("ui", exist_ok=True)

    status = {
        "stage": stage,
        "active_agents": active_agents if stage == "agents" and active_agents else [],
        "total_agents": total_agents,
        "completed": completed or [],
        "error": error,
        "updated_at": datetime.now().isoformat(),
    }

    with open("ui/status.json", "w", encoding="utf-8") as file:
        json.dump(status, file, indent=2)
