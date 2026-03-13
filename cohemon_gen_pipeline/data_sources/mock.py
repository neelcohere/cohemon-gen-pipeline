from __future__ import annotations

import json
from pathlib import Path

from cohemon_gen_pipeline.data_sources.base import EmployeeDataSource
from cohemon_gen_pipeline.models import Employee

_DEFAULT_FIXTURE = Path(__file__).parent / "fixtures" / "sample_employees.json"
_PHOTOS_DIR = Path(__file__).parent / "fixtures" / "photos"


class MockSource(EmployeeDataSource):
    """Returns pre-populated employee data from a local JSON file.

    Useful for demos and testing without connecting to BambooHR or Slack.

    The JSON file should contain a list of objects whose keys match the
    ``Employee`` model fields.  An optional ``profile_pic_file`` key
    (just a filename, e.g. ``"neel.png"``) is resolved against the
    ``photos_dir`` and written into ``profile_pic_url`` as a ``file://``
    URI so the pipeline can load it without network access.

    Place your photos in::

        cohemon_gen_pipeline/data_sources/fixtures/photos/
    """

    def __init__(
        self,
        fixture_path: Path | str | None = None,
        photos_dir: Path | str | None = None,
    ) -> None:
        self._path = Path(fixture_path) if fixture_path else _DEFAULT_FIXTURE
        self._photos_dir = Path(photos_dir) if photos_dir else _PHOTOS_DIR

    def _load(self) -> list[Employee]:
        raw = json.loads(self._path.read_text())
        employees: list[Employee] = []
        for entry in raw:
            pic_file = entry.pop("profile_pic_file", None)
            if pic_file:
                resolved = self._photos_dir / pic_file
                if resolved.exists():
                    entry["profile_pic_url"] = resolved.as_uri()
                else:
                    entry.setdefault("profile_pic_url", None)
            employees.append(Employee.model_validate(entry))
        return employees

    async def list_employees(self) -> list[Employee]:
        return self._load()

    async def get_employee(self, identifier: str) -> Employee:
        for emp in self._load():
            if identifier.lower() in (
                emp.email.lower(),
                emp.slack_id.lower(),
                str(emp.employee_number),
                emp.name.lower(),
            ):
                return emp
        raise ValueError(f"Employee not found in fixture: {identifier}")
