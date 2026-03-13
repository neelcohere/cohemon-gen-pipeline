from __future__ import annotations

import json
import random

import cohere

from cohemon_gen_pipeline.models import Attack

_SYSTEM_PROMPT = """\
You are a creative Pokemon trading card designer. Given an employee's role, \
team, and department, you generate a single Pokemon-card-style attack.

Rules:
- The attack name should be a short, punchy, clever reference to the \
employee's actual work (2-3 words max).
- Damage should be a string like "20", "40+", or "60".
- Energy symbols should be 1-3 items chosen from these exact names: \
"Bug", "Dark", "Dragon", "Electric", "Fairy", "Fighting", "Fire", "Flying", \
"Ghost", "Grass", "Ground", "Ice", "Normal", "Poison", "Psychic", "Rock", \
"Steel", "Water".
- The description should be a SINGLE short flavorful sentence — punchy and \
evocative, not game-mechanical. Think tagline, not rulebook. \
Examples: "Build rivers of pristine data.", \
"Chart a course to uncharted success.", \
"Close contracts with superhuman charisma."
- Be diverse and creative — avoid repeating the same patterns.

Respond with ONLY valid JSON matching this schema:
{
  "name": "<attack name>",
  "damage": "<damage value>",
  "description": "<single short sentence>",
  "energy_symbols": ["<symbol>", ...]
}
"""

_USER_TEMPLATE = (
    "Design an attack for an employee whose role is '{role}' "
    "on the '{team}' team in the '{department}' department."
)


class AttackGenerator:
    """Generates Pokemon-card-style attacks using Cohere LLMs."""

    def __init__(self, api_key: str, base_url: str | None, model: str = "command-a-03-2025") -> None:
        self._client = cohere.AsyncClientV2(
            api_key=api_key,
            base_url=base_url,
        )
        self._model = model

    async def generate(
        self,
        role: str,
        team: str,
        department: str,
    ) -> Attack:
        user_msg = _USER_TEMPLATE.format(
            role=role, team=team, department=department
        )

        response = await self._client.chat(
            model=self._model,
            messages=[
                {"role": "system", "content": _SYSTEM_PROMPT},
                {"role": "user", "content": user_msg},
            ],
            temperature=0.85,
            seed=random.randint(0, 2**31),
        )

        text = response.message.content[0].text.strip()
        if text.startswith("```"):
            text = text.split("\n", 1)[1].rsplit("```", 1)[0].strip()

        data = json.loads(text)
        return Attack(**data)
