from __future__ import annotations

import json
import random

import cohere

from cohemon_gen_pipeline.config import AttackGenConfig
from cohemon_gen_pipeline.models import Attack


class AttackGenerator:
    """Generates Pokemon-card-style attacks using Cohere LLMs."""

    def __init__(
        self,
        api_key: str,
        base_url: str | None,
        config: AttackGenConfig | None = None,
    ) -> None:
        self._client = cohere.AsyncClientV2(
            api_key=api_key,
            base_url=base_url,
        )
        self._config = config or AttackGenConfig()

    async def generate(
        self,
        role: str,
        team: str,
        department: str,
    ) -> Attack:
        user_msg = self._config.user_template.format(
            role=role, team=team, department=department
        )

        response = await self._client.chat(
            model=self._config.model,
            messages=[
                {"role": "system", "content": self._config.system_prompt},
                {"role": "user", "content": user_msg},
            ],
            temperature=self._config.temperature,
            seed=random.randint(0, 2**31),
        )

        text = response.message.content[0].text.strip()
        if text.startswith("```"):
            text = text.split("\n", 1)[1].rsplit("```", 1)[0].strip()

        data = json.loads(text)
        return Attack(**data)
