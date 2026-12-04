"""Cursor pagination for every list (docs/13-api.md §2).

`?cursor=…&limit=50` (max 200) → `{"results": [...], "next": "<cursor>|null",
"previous": "<cursor>|null"}`. `next`/`previous` are the bare cursor tokens (not URLs): the client
sends them back as `cursor`.
"""

from typing import Any
from urllib.parse import parse_qs, urlparse

from rest_framework.pagination import CursorPagination
from rest_framework.response import Response


class StudioCursorPagination(CursorPagination):
    page_size = 50
    max_page_size = 200
    page_size_query_param = "limit"
    cursor_query_param = "cursor"
    ordering = "-created_at"

    def _token(self, link: str | None) -> str | None:
        if not link:
            return None
        values = parse_qs(urlparse(link).query).get(self.cursor_query_param)
        return values[0] if values else None

    def get_paginated_response(self, data: Any) -> Response:
        return Response(
            {
                "results": data,
                "next": self._token(self.get_next_link()),
                "previous": self._token(self.get_previous_link()),
            }
        )

    def get_paginated_response_schema(self, schema: dict[str, Any]) -> dict[str, Any]:
        return {
            "type": "object",
            "required": ["results", "next", "previous"],
            "properties": {
                "results": schema,
                "next": {"type": "string", "nullable": True},
                "previous": {"type": "string", "nullable": True},
            },
        }
