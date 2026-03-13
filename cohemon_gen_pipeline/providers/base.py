from __future__ import annotations

from abc import ABC, abstractmethod


class ImageGenerationProvider(ABC):
    """Abstract base for AI image generation backends.

    To add a new provider (e.g. DALL-E, Flux), subclass this and implement
    ``generate_anime_image``.
    """

    @abstractmethod
    async def generate_anime_image(
        self,
        source_image: bytes,
        prompt: str,
        negative_prompt: str = "",
    ) -> bytes:
        """Transform *source_image* into an anime-style portrait.

        Args:
            source_image: Raw bytes of the original profile photo.
            prompt: Style prompt to guide the generation.
            negative_prompt: Things to avoid in the generated image.

        Returns:
            Raw PNG/JPEG bytes of the generated image.
        """
        ...

    async def close(self) -> None:
        """Release resources held by the provider."""
