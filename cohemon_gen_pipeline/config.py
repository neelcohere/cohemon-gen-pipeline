from pathlib import Path

from pydantic_settings import BaseSettings


class CohemonConfig(BaseSettings):
    """Pipeline configuration loaded from environment variables or .env file."""

    stability_api_key: str = ""
    openai_api_key: str = ""
    openai_image_model: str = ""
    cohere_api_key: str = ""
    cohere_base_url: str = ""
    slack_bot_token: str = ""
    bamboo_api_key: str = ""
    bamboo_subdomain: str = "cohere"

    output_dir: Path = Path("output")
    cache_dir: Path = Path(".cache/cohemon")

    cohere_model: str = "command-a-03-2025"

    image_style_prompt: str = (
        "Change the style to Ghibli artwork. "
        "Maintain the original person's face shape, skin tone, and hair style. "
        "Soft painterly cel-shaded look, warm lighting, expressive eyes, "
        "vibrant saturated colors, clean lineart."
    )

    image_negative_prompt: str = (
        "photorealistic, 3d render, blurry, low quality, deformed face, "
        "extra fingers, mutated hands, poorly drawn, watermark, text, "
        "signature, ugly, disfigured, out of frame, cropped"
    )

    model_config = {"env_prefix": "COHEMON_", "env_file": ".env", "extra": "ignore"}
