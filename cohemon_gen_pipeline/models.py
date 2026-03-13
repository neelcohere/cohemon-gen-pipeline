from __future__ import annotations

from enum import Enum
from pathlib import Path

from pydantic import BaseModel, Field


class CohemonType(str, Enum):
    """Maps company departments to Pokemon-like types."""

    BUG = "Bug"
    DARK = "Dark"
    DRAGON = "Dragon"
    ELECTRIC = "Electric"
    FAIRY = "Fairy"
    FIGHTING = "Fighting"
    FIRE = "Fire"
    FLYING = "Flying"
    GHOST = "Ghost"
    GRASS = "Grass"
    GROUND = "Ground"
    ICE = "Ice"
    NORMAL = "Normal"
    POISON = "Poison"
    PSYCHIC = "Psychic"
    ROCK = "Rock"
    STEEL = "Steel"
    WATER = "Water"

    @classmethod
    def from_department(cls, department: str) -> CohemonType:
        mapping: dict[str, CohemonType] = {
            "engineering": cls.ELECTRIC,
            "research": cls.PSYCHIC,
            "sales": cls.FIRE,
            "marketing": cls.WATER,
            "design": cls.FAIRY,
            "infrastructure": cls.STEEL,
            "operations": cls.FIGHTING,
            "security": cls.DARK,
            "people": cls.GRASS,
            "hr": cls.GRASS,
            "finance": cls.ICE,
            "legal": cls.DRAGON,
            "product": cls.NORMAL,
            "support": cls.NORMAL,
            "data": cls.GROUND,
            "analytics": cls.ROCK,
            "qa": cls.BUG,
            "testing": cls.BUG,
            "comms": cls.FLYING,
            "communications": cls.FLYING,
            "trust": cls.GHOST,
            "compliance": cls.POISON,
        }
        key = department.strip().lower()
        for prefix, cohemon_type in mapping.items():
            if prefix in key:
                return cohemon_type
        return cls.NORMAL


COHEMON_TYPE_COLORS: dict[CohemonType, tuple[int, int, int]] = {
    CohemonType.BUG: (0x9F, 0x9F, 0x28),
    CohemonType.DARK: (0x4F, 0x47, 0x47),
    CohemonType.DRAGON: (0x57, 0x6F, 0xBC),
    CohemonType.ELECTRIC: (0xDF, 0xBC, 0x28),
    CohemonType.FAIRY: (0xE1, 0x8C, 0xE1),
    CohemonType.FIGHTING: (0xE4, 0x90, 0x21),
    CohemonType.FIRE: (0xE4, 0x61, 0x3E),
    CohemonType.FLYING: (0x74, 0xAA, 0xD0),
    CohemonType.GHOST: (0x6F, 0x45, 0x70),
    CohemonType.GRASS: (0x43, 0x98, 0x37),
    CohemonType.GROUND: (0xA4, 0x73, 0x3C),
    CohemonType.ICE: (0x47, 0xC8, 0xC8),
    CohemonType.NORMAL: (0x82, 0x82, 0x82),
    CohemonType.POISON: (0x93, 0x54, 0xCB),
    CohemonType.PSYCHIC: (0xE9, 0x6C, 0x8C),
    CohemonType.ROCK: (0xA9, 0xA4, 0x81),
    CohemonType.STEEL: (0x77, 0xB2, 0xCB),
    CohemonType.WATER: (0x3A, 0x9D, 0xE2),
}


class Employee(BaseModel):
    """Core employee data merged from BambooHR and Slack."""

    name: str
    profile_pic_url: str | None = None
    team: str = ""
    department: str = ""
    role: str = ""
    employee_number: int = 0
    slack_id: str = ""
    email: str = ""


class Attack(BaseModel):
    """A single Pokemon-card-style attack for a Cohemon."""

    name: str
    damage: str = Field(description="Damage value, e.g. '20+' or '50'")
    description: str
    energy_symbols: list[str] = Field(
        default_factory=lambda: ["*"],
        description="1-3 energy symbols represented as strings",
    )


class CohemonCard(BaseModel):
    """All data needed to render a single Cohemon card."""

    employee: Employee
    anime_image_path: Path | None = None
    attack: Attack
    cohemon_type: CohemonType = CohemonType.NORMAL
    hp: int = 80
