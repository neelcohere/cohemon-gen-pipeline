"""Quick demo: generate Cohemon cards from the sample fixture."""

import asyncio
import logging

from cohemon_gen_pipeline.config import CohemonConfig
from cohemon_gen_pipeline.data_sources.mock import MockSource
from cohemon_gen_pipeline.pipeline import CohemonPipeline

logging.basicConfig(level=logging.INFO, format="%(levelname)s  %(message)s")


async def main() -> None:
    config = CohemonConfig()  # reads COHEMON_* env vars / .env

    pipeline = CohemonPipeline(
        config=config,
        employee_sources=[MockSource()],
    )

    try:
        paths = await pipeline.generate_all_cards()
        for p in paths:
            print(f"  -> {p}")
    finally:
        await pipeline.close()


if __name__ == "__main__":
    asyncio.run(main())
