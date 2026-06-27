import asyncio
import os

from src.message_worker import run_message_agent


async def dispatch_agents(profiles: list, n_agents: int) -> list:
    if not profiles:
        print("[Dispatcher] WARNING: No profiles to process. Returning empty list.")
        return []

    print(
        f"[Dispatcher] Starting {n_agents} Message Agents for "
        f"{len(profiles)} profiles."
    )

    if n_agents == 1:
        return await run_message_agent(profiles, agent_id=1)

    chunk_size = len(profiles) // n_agents
    chunks = []
    for i in range(n_agents):
        start = i * chunk_size
        end = start + chunk_size if i < n_agents - 1 else len(profiles)
        chunks.append(profiles[start:end])

    tasks = [
        run_message_agent(chunk, agent_id=i + 1)
        for i, chunk in enumerate(chunks)
    ]

    all_results = await asyncio.gather(*tasks)

    print("[Dispatcher] All agents complete. Merging results.")

    flat_results = [r for sublist in all_results for r in sublist]

    print(f"[Dispatcher] Total results collected: {len(flat_results)}")

    return flat_results
