from __future__ import annotations

import httpx

from cohemon_gen_pipeline.data_sources.base import EmployeeDataSource
from cohemon_gen_pipeline.models import Employee

_SLACK_API = "https://slack.com/api"


class SlackSource(EmployeeDataSource):
    """Fetches employee profile pictures and display names from Slack."""

    def __init__(self, bot_token: str) -> None:
        self._client = httpx.AsyncClient(
            headers={"Authorization": f"Bearer {bot_token}"},
            timeout=30.0,
        )

    async def list_employees(self) -> list[Employee]:
        members: list[dict] = []
        cursor: str | None = None

        while True:
            params: dict[str, str] = {"limit": "200"}
            if cursor:
                params["cursor"] = cursor

            resp = await self._client.get(
                f"{_SLACK_API}/users.list", params=params
            )
            resp.raise_for_status()
            data = resp.json()
            if not data.get("ok"):
                raise RuntimeError(f"Slack API error: {data.get('error')}")

            members.extend(data.get("members", []))

            cursor = data.get("response_metadata", {}).get("next_cursor")
            if not cursor:
                break

        employees: list[Employee] = []
        for member in members:
            if member.get("deleted") or member.get("is_bot"):
                continue

            profile = member.get("profile", {})
            pic_url = (
                profile.get("image_original")
                or profile.get("image_512")
                or profile.get("image_192")
            )

            employees.append(
                Employee(
                    name=profile.get("real_name") or member.get("name", ""),
                    profile_pic_url=pic_url,
                    slack_id=member.get("id", ""),
                    email=profile.get("email", ""),
                    role=profile.get("title", ""),
                )
            )
        return employees

    async def get_employee(self, identifier: str) -> Employee:
        """Look up a single Slack user by email or Slack ID."""
        if identifier.startswith("U") or identifier.startswith("W"):
            resp = await self._client.get(
                f"{_SLACK_API}/users.info", params={"user": identifier}
            )
        else:
            resp = await self._client.get(
                f"{_SLACK_API}/users.lookupByEmail",
                params={"email": identifier},
            )

        resp.raise_for_status()
        data = resp.json()
        if not data.get("ok"):
            raise ValueError(
                f"Slack user not found ({identifier}): {data.get('error')}"
            )

        member = data["user"]
        profile = member.get("profile", {})
        pic_url = (
            profile.get("image_original")
            or profile.get("image_512")
            or profile.get("image_192")
        )

        return Employee(
            name=profile.get("real_name") or member.get("name", ""),
            profile_pic_url=pic_url,
            slack_id=member.get("id", ""),
            email=profile.get("email", ""),
            role=profile.get("title", ""),
        )

    async def close(self) -> None:
        await self._client.aclose()
