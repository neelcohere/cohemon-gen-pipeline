from __future__ import annotations

from pathlib import Path

import yaml
from pydantic import BaseModel
from pydantic_settings import BaseSettings


class SecretsConfig(BaseSettings):
    """API keys and tokens loaded from environment / .env file."""

    stability_api_key: str = ""
    openai_api_key: str = ""
    cohere_api_key: str = ""
    cohere_base_url: str = ""
    slack_bot_token: str = ""
    bamboo_api_key: str = ""

    model_config = {"env_prefix": "COHEMON_", "env_file": ".env", "extra": "ignore"}


class PathsConfig(BaseModel):
    output_dir: Path = Path("output")
    cache_dir: Path = Path(".cache/cohemon")


class BambooConfig(BaseModel):
    subdomain: str = "cohere"


class ImageGenConfig(BaseModel):
    provider: str = "openai"
    style_prompt: str = (
        "Change the style to Ghibli artwork. "
        "Maintain the original person's face shape, skin tone, and hair style. "
        "Soft painterly cel-shaded look, warm lighting, expressive eyes, "
        "vibrant saturated colors, clean lineart."
    )
    negative_prompt: str = (
        "photorealistic, 3d render, blurry, low quality, deformed face, "
        "extra fingers, mutated hands, poorly drawn, watermark, text, "
        "signature, ugly, disfigured, out of frame, cropped"
    )
    openai_model: str = "gpt-4.1-mini"
    stability_model: str = "ultra"
    stability_strength: float = 0.55


class AttackGenConfig(BaseModel):
    model: str = "command-a-03-2025"
    temperature: float = 0.85
    system_prompt: str = (
        "You are a creative Pokemon trading card designer. Given an employee's "
        "role, team, and department, you generate a single Pokemon-card-style attack.\n\n"
        "Rules:\n"
        "- The attack name should be a short, punchy, clever reference to the "
        "employee's actual work (2-3 words max).\n"
        "- Damage should be a string like \"20\", \"40+\", or \"60\".\n"
        "- Energy symbols should be 1-3 items chosen from these exact names: "
        "\"Bug\", \"Dark\", \"Dragon\", \"Electric\", \"Fairy\", \"Fighting\", \"Fire\", \"Flying\", "
        "\"Ghost\", \"Grass\", \"Ground\", \"Ice\", \"Normal\", \"Poison\", \"Psychic\", \"Rock\", "
        "\"Steel\", \"Water\".\n"
        "- The description should be a SINGLE short flavorful sentence -- punchy and "
        "evocative, not game-mechanical. Think tagline, not rulebook. "
        "Examples: \"Build rivers of pristine data.\", "
        "\"Chart a course to uncharted success.\", "
        "\"Close contracts with superhuman charisma.\"\n"
        "- Be diverse and creative -- avoid repeating the same patterns.\n\n"
        "Respond with ONLY valid JSON matching this schema:\n"
        "{\n"
        '  "name": "<attack name>",\n'
        '  "damage": "<damage value>",\n'
        '  "description": "<single short sentence>",\n'
        '  "energy_symbols": ["<symbol>", ...]\n'
        "}"
    )
    user_template: str = (
        "Design an attack for an employee whose role is '{role}' "
        "on the '{team}' team in the '{department}' department."
    )


class CohemonConfig(BaseModel):
    """Top-level config combining secrets (.env) and tunable settings (YAML)."""

    secrets: SecretsConfig = SecretsConfig()
    paths: PathsConfig = PathsConfig()
    bamboo: BambooConfig = BambooConfig()
    image_generation: ImageGenConfig = ImageGenConfig()
    attack_generation: AttackGenConfig = AttackGenConfig()

    @classmethod
    def load(cls, yaml_path: Path | str | None = "config.yaml") -> CohemonConfig:
        """Load config from a YAML file (non-secrets) + .env (secrets).

        If the YAML file doesn't exist, all defaults are used.
        """
        secrets = SecretsConfig()
        yaml_data: dict = {}

        if yaml_path is not None:
            p = Path(yaml_path)
            if p.exists():
                yaml_data = yaml.safe_load(p.read_text()) or {}

        return cls(secrets=secrets, **yaml_data)
