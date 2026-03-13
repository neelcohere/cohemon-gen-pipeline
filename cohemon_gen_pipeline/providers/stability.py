from __future__ import annotations

import httpx

from cohemon_gen_pipeline.providers.base import ImageGenerationProvider

_STABILITY_BASE = "https://api.stability.ai/v2beta/stable-image/generate"


class StabilityAIProvider(ImageGenerationProvider):
    """Image-to-image generation via the Stability AI REST API."""

    def __init__(
        self,
        api_key: str,
        model: str = "ultra",
        strength: float = 0.55,
    ) -> None:
        self._url = f"{_STABILITY_BASE}/{model}"
        self._strength = strength
        self._client = httpx.AsyncClient(
            headers={
                "Authorization": f"Bearer {api_key}",
                "Accept": "image/*",
            },
            timeout=120.0,
        )

    async def generate_anime_image(
        self,
        source_image: bytes,
        prompt: str,
        negative_prompt: str = "",
    ) -> bytes:
        form_data: dict[str, str] = {
            "prompt": prompt,
            "mode": "image-to-image",
            "strength": str(self._strength),
            "output_format": "png",
        }
        if negative_prompt:
            form_data["negative_prompt"] = negative_prompt

        resp = await self._client.post(
            self._url,
            data=form_data,
            files={"image": ("profile.png", source_image, "image/png")},
        )
        resp.raise_for_status()
        return resp.content

    async def close(self) -> None:
        await self._client.aclose()
