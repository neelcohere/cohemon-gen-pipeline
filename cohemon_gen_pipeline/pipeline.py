from __future__ import annotations

import asyncio
import hashlib
import logging
from pathlib import Path

import httpx

from cohemon_gen_pipeline.card.renderer import CardRenderer
from cohemon_gen_pipeline.config import CohemonConfig
from cohemon_gen_pipeline.data_sources.base import EmployeeDataSource
from cohemon_gen_pipeline.data_sources.bamboo import BambooHRSource
from cohemon_gen_pipeline.data_sources.slack import SlackSource
from cohemon_gen_pipeline.generators.attack import AttackGenerator
from cohemon_gen_pipeline.models import (
    Attack,
    CohemonCard,
    CohemonType,
    Employee,
)
from cohemon_gen_pipeline.providers.base import ImageGenerationProvider
from cohemon_gen_pipeline.providers.openai import OpenAIProvider
from cohemon_gen_pipeline.providers.stability import StabilityAIProvider

logger = logging.getLogger(__name__)


def _build_image_provider(config: CohemonConfig) -> ImageGenerationProvider:
    img_cfg = config.image_generation
    if img_cfg.provider == "stability":
        return StabilityAIProvider(
            api_key=config.secrets.stability_api_key,
            model=img_cfg.stability_model,
            strength=img_cfg.stability_strength,
        )
    return OpenAIProvider(
        api_key=config.secrets.openai_api_key,
        model=img_cfg.openai_model,
    )


class CohemonPipeline:
    """End-to-end pipeline: employee data -> anime image -> attack -> card PNG.

    For quick demos without live APIs, pass a single ``MockSource`` (or any
    ``EmployeeDataSource``) via *employee_sources* to skip BambooHR / Slack::

        from cohemon_gen_pipeline.data_sources.mock import MockSource

        pipeline = CohemonPipeline(config, employee_sources=[MockSource()])
    """

    def __init__(
        self,
        config: CohemonConfig,
        image_provider: ImageGenerationProvider | None = None,
        employee_sources: list[EmployeeDataSource] | None = None,
    ) -> None:
        self._config = config
        self._image_provider = image_provider or _build_image_provider(config)
        self._attack_gen = AttackGenerator(
            api_key=config.secrets.cohere_api_key,
            base_url=config.secrets.cohere_base_url or None,
            config=config.attack_generation,
        )
        self._renderer = CardRenderer()

        if employee_sources is not None:
            self._sources = employee_sources
        else:
            self._sources = [
                BambooHRSource(
                    api_key=config.secrets.bamboo_api_key,
                    subdomain=config.bamboo.subdomain,
                ),
                SlackSource(bot_token=config.secrets.slack_bot_token),
            ]

        config.paths.output_dir.mkdir(parents=True, exist_ok=True)
        config.paths.cache_dir.mkdir(parents=True, exist_ok=True)

    async def _merge_employee_data(self) -> list[Employee]:
        """Fetch from all configured sources and merge on email.

        The first source is treated as the primary; subsequent sources
        supplement with ``profile_pic_url`` and ``slack_id`` when matched
        by email.
        """
        all_results = await asyncio.gather(
            *(src.list_employees() for src in self._sources)
        )

        if len(all_results) == 1:
            return all_results[0]

        primary, *supplementary = all_results

        supplement_by_email: dict[str, Employee] = {}
        for result_set in supplementary:
            for emp in result_set:
                if emp.email:
                    supplement_by_email[emp.email.lower()] = emp

        merged: list[Employee] = []
        for emp in primary:
            supp = supplement_by_email.get(emp.email.lower()) if emp.email else None
            if supp:
                emp.profile_pic_url = supp.profile_pic_url or emp.profile_pic_url
                emp.slack_id = supp.slack_id or emp.slack_id
            merged.append(emp)

        return merged

    async def _download_image(self, url: str) -> bytes:
        if url.startswith("file://"):
            return Path(url.removeprefix("file://")).read_bytes()

        cache_key = hashlib.sha256(url.encode()).hexdigest()[:16]
        cache_path = self._config.paths.cache_dir / f"photo_{cache_key}.bin"
        if cache_path.exists():
            return cache_path.read_bytes()

        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.get(url)
            resp.raise_for_status()
            data = resp.content

        cache_path.write_bytes(data)
        return data

    async def _generate_anime_image(self, employee: Employee) -> Path | None:
        if not employee.profile_pic_url:
            logger.warning("No profile pic for %s, skipping image gen", employee.name)
            return None

        cache_key = hashlib.sha256(employee.profile_pic_url.encode()).hexdigest()[:16]
        cached = self._config.paths.cache_dir / f"anime_{cache_key}.png"
        if cached.exists():
            logger.info("Using cached anime image for %s", employee.name)
            return cached

        logger.info("Downloading profile pic for %s", employee.name)
        source_bytes = await self._download_image(employee.profile_pic_url)

        logger.info("Generating anime image for %s", employee.name)
        anime_bytes = await self._image_provider.generate_anime_image(
            source_image=source_bytes,
            prompt=self._config.image_generation.style_prompt,
            negative_prompt=self._config.image_generation.negative_prompt,
        )

        cached.write_bytes(anime_bytes)
        return cached

    async def _generate_attack(self, employee: Employee) -> Attack:
        cache_key = hashlib.sha256(
            f"{employee.name}:{employee.role}:{employee.team}".encode()
        ).hexdigest()[:16]
        cached = self._config.paths.cache_dir / f"attack_{cache_key}.json"
        if cached.exists():
            logger.info("Using cached attack for %s", employee.name)
            return Attack.model_validate_json(cached.read_text())

        logger.info("Generating attack for %s", employee.name)
        attack = await self._attack_gen.generate(
            role=employee.role,
            team=employee.team,
            department=employee.department,
        )
        cached.write_text(attack.model_dump_json(indent=2))
        return attack

    async def generate_card(self, employee: Employee) -> Path:
        """Generate a single Cohemon card for a fully-populated Employee."""
        anime_path, attack = await asyncio.gather(
            self._generate_anime_image(employee),
            self._generate_attack(employee),
        )

        cohemon_type = CohemonType.from_department(employee.department)

        num_energy = len(attack.energy_symbols)
        attack.energy_symbols = [cohemon_type.value] * num_energy

        hp = 50 + (employee.employee_number % 10) * 10
        hp = max(40, min(hp, 120))

        card = CohemonCard(
            employee=employee,
            anime_image_path=anime_path,
            attack=attack,
            cohemon_type=cohemon_type,
            hp=hp,
        )

        img = self._renderer.render(card)
        safe_name = "".join(c if c.isalnum() else "_" for c in employee.name)
        out_path = self._config.paths.output_dir / f"{employee.employee_number:04d}_{safe_name}.png"
        img.save(str(out_path), format="PNG")

        logger.info("Card saved: %s", out_path)
        return out_path

    async def generate_card_by_id(self, identifier: str) -> Path:
        """Fetch employee by email/ID from upstream sources and generate their card."""
        employees = await self._merge_employee_data()
        for emp in employees:
            if identifier.lower() in (
                emp.email.lower(),
                emp.slack_id.lower(),
                str(emp.employee_number),
                emp.name.lower(),
            ):
                return await self.generate_card(emp)
        raise ValueError(f"Employee not found: {identifier}")

    async def generate_all_cards(self) -> list[Path]:
        """Generate Cohemon cards for every employee."""
        employees = await self._merge_employee_data()
        logger.info("Generating cards for %d employees", len(employees))

        results: list[Path] = []
        for emp in employees:
            try:
                path = await self.generate_card(emp)
                results.append(path)
            except Exception:
                logger.exception("Failed to generate card for %s", emp.name)

        return results

    async def close(self) -> None:
        await asyncio.gather(
            self._image_provider.close(),
            *(src.close() for src in self._sources),
        )
