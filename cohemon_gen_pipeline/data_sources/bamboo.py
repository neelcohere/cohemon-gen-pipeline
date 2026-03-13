from __future__ import annotations

import httpx

from cohemon_gen_pipeline.data_sources.base import EmployeeDataSource
from cohemon_gen_pipeline.models import Employee

_DIRECTORY_FIELDS = (
    "id,displayName,firstName,lastName,jobTitle,department,division,"
    "workEmail,hireDate,photoUrl"
)


class BambooHRSource(EmployeeDataSource):
    """Fetches employee data from the BambooHR REST API."""

    def __init__(self, api_key: str, subdomain: str) -> None:
        self._base_url = (
            f"https://api.bamboohr.com/api/gateway.php/{subdomain}/v1"
        )
        self._client = httpx.AsyncClient(
            auth=(api_key, "x"),
            headers={"Accept": "application/json"},
            timeout=30.0,
        )

    async def list_employees(self) -> list[Employee]:
        resp = await self._client.get(
            f"{self._base_url}/employees/directory",
            params={"fields": _DIRECTORY_FIELDS},
        )
        resp.raise_for_status()
        data = resp.json()

        employees_raw = data.get("employees", [])

        sorted_by_hire = sorted(
            employees_raw,
            key=lambda e: e.get("hireDate") or "9999-12-31",
        )
        hire_order: dict[str, int] = {}
        for idx, emp in enumerate(sorted_by_hire, start=1):
            hire_order[str(emp.get("id", ""))] = idx

        employees: list[Employee] = []
        for emp in employees_raw:
            emp_id = str(emp.get("id", ""))
            employees.append(
                Employee(
                    name=emp.get("displayName", ""),
                    profile_pic_url=emp.get("photoUrl") or None,
                    team=emp.get("division", ""),
                    department=emp.get("department", ""),
                    role=emp.get("jobTitle", ""),
                    employee_number=hire_order.get(emp_id, 0),
                    email=emp.get("workEmail", ""),
                )
            )
        return employees

    async def get_employee(self, identifier: str) -> Employee:
        """Look up a single employee by email or BambooHR ID."""
        all_employees = await self.list_employees()
        for emp in all_employees:
            if identifier in (emp.email, str(emp.employee_number)):
                return emp
        raise ValueError(f"Employee not found: {identifier}")

    async def close(self) -> None:
        await self._client.aclose()
