import asyncio
import traceback

from src.message_generator import generate_message


async def run_message_agent(profiles: list, agent_id: int) -> list:
    if not profiles:
        print(f"[Agent {agent_id}] No profiles assigned. Returning empty list.")
        return []

    print(f"[Agent {agent_id}] Starting. Assigned {len(profiles)} profiles.")

    results = []
    for i, profile in enumerate(profiles, 1):
        business_name = profile["name"]
        print(f"[Agent {agent_id}] Processing {i}/{len(profiles)}: {business_name}")

        try:
            result = await asyncio.to_thread(generate_message, profile)
            print(f"[Agent {agent_id}] Done: {business_name} — {result['status']}")
            results.append(result)
        except Exception as e:
            print(f"ERROR: Agent {agent_id} failed on '{business_name}': {e}")
            traceback.print_exc()
            results.append({"message": "", "status": "ERROR"})

    print(f"[Agent {agent_id}] Complete. Processed {len(results)} profiles.")

    return results
