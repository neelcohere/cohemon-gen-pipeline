from __future__ import annotations

import asyncio
import base64
import functools

from openai import OpenAI

from cohemon_gen_pipeline.providers.base import ImageGenerationProvider


class OpenAIProvider(ImageGenerationProvider):
    """Image generation via the OpenAI Responses API with image_generation tool."""

    def __init__(self, api_key: str, model: str = "gpt-4.1-mini") -> None:
        self._client = OpenAI(api_key=api_key)
        self._model = model

    async def generate_anime_image(
        self,
        source_image: bytes,
        prompt: str,
        negative_prompt: str = "",
    ) -> bytes:
        b64_input = base64.b64encode(source_image).decode("utf-8")

        full_prompt = prompt
        if negative_prompt:
            full_prompt += f" Avoid: {negative_prompt}"

        call = functools.partial(
            self._client.responses.create,
            model=self._model,
            input=[
                {
                    "role": "user",
                    "content": [
                        {"type": "input_text", "text": full_prompt},
                        {
                            "type": "input_image",
                            "image_url": f"data:image/png;base64,{b64_input}",
                        },
                    ],
                },
            ],
            tools=[{"type": "image_generation"}],
        )

        loop = asyncio.get_running_loop()
        response = await loop.run_in_executor(None, call)

        for output in response.output:
            if output.type == "image_generation_call":
                return base64.b64decode(output.result)

        raise RuntimeError("OpenAI response did not contain a generated image")
