import os
import re
import threading
import time

from dotenv import load_dotenv
from groq import Groq


load_dotenv()

api_key = os.getenv("GROQ_API_KEY")
if api_key is None or api_key == "":
    print("ERROR: GROQ_API_KEY not found in .env file. Add it before running.")
    raise EnvironmentError("GROQ_API_KEY not found in .env file.")

client = Groq(api_key=api_key)
_request_lock = threading.Lock()
_last_request_at = 0.0


def _env_float(name: str, default: float) -> float:
    value = os.getenv(name)
    if value is None or str(value).strip() == "":
        return default
    return float(value)


def _env_int(name: str, default: int) -> int:
    value = os.getenv(name)
    if value is None or str(value).strip() == "":
        return default
    return int(value)


def _wait_for_request_slot() -> None:
    global _last_request_at

    min_interval = _env_float("GROQ_MIN_REQUEST_INTERVAL_SECONDS", 2.1)
    with _request_lock:
        elapsed = time.monotonic() - _last_request_at
        if elapsed < min_interval:
            time.sleep(min_interval - elapsed)
        _last_request_at = time.monotonic()


def _retry_delay(error: Exception, attempt: int) -> float:
    message = str(error)
    match = re.search(r"try again in ([\d.]+)s", message, flags=re.IGNORECASE)
    if match:
        return float(match.group(1)) + 0.5
    return min(30.0, 2.0 * attempt)


def _is_rate_limit_error(error: Exception) -> bool:
    message = str(error).lower()
    return "rate_limit" in message or "rate limit" in message or "429" in message


def generate_message(profile: dict) -> dict:
    business_name = profile.get("name", "Unknown Business")
    print(f"[Message Generator] Generating message for: {business_name}")

    try:
        with open("prompts/whatsapp_message.txt", "r", encoding="utf-8") as file:
            template = file.read()

        filled_prompt = template.format(**profile)
        max_attempts = _env_int("GROQ_MAX_RETRIES", 4) + 1
        response = None
        for attempt in range(1, max_attempts + 1):
            try:
                _wait_for_request_slot()
                response = client.chat.completions.create(
                    model="llama-3.3-70b-versatile",
                    messages=[{"role": "user", "content": filled_prompt}],
                    max_tokens=300,
                    temperature=0.9,
                )
                break
            except Exception as e:
                if not _is_rate_limit_error(e) or attempt == max_attempts:
                    raise

                delay = _retry_delay(e, attempt)
                print(
                    "[Message Generator] Rate limited for "
                    f"'{business_name}'. Retrying in {delay:.1f}s "
                    f"({attempt}/{max_attempts - 1})."
                )
                time.sleep(delay)

        if response is None:
            raise RuntimeError("Groq response was empty")

        message_text = response.choices[0].message.content.strip()

        return {"message": message_text, "status": "OK"}
    except Exception as e:
        print(f"ERROR: Groq API call failed for '{business_name}'. Reason: {e}")
        return {"message": "", "status": "ERROR"}
