from __future__ import annotations

from abc import ABC, abstractmethod

from cohemon_gen_pipeline.models import Employee


class EmployeeDataSource(ABC):
    """Abstract base for employee data providers.

    Implementations should connect to a single upstream system
    (e.g. BambooHR, Slack) and return partially-filled Employee objects.
    The pipeline's EmployeeIngestor merges results from multiple sources.
    """

    @abstractmethod
    async def get_employee(self, identifier: str) -> Employee:
        """Fetch a single employee by an identifier (email, ID, etc.)."""
        ...

    @abstractmethod
    async def list_employees(self) -> list[Employee]:
        """Return all available employees from this source."""
        ...

    async def close(self) -> None:
        """Clean up any resources (HTTP clients, etc.)."""
