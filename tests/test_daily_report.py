# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from datetime import UTC, datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from sembr.dashboard.routes import router


def _app() -> FastAPI:
    app = FastAPI()
    app.include_router(router)
    app.state.qdrant = SimpleNamespace(client=MagicMock())
    return app


def test_invalid_date_returns_422() -> None:
    app = _app()

    with patch("sembr.dashboard.routes.get_conn", return_value=MagicMock()):
        client = TestClient(app)
        response = client.get("/api/dashboard/daily-report?date=not-a-date")

    assert response.status_code == 422


def test_default_date_today() -> None:
    app = _app()
    expected = datetime.now(UTC).strftime("%Y-%m-%d")
    fake_conn = MagicMock()

    async def _fake_build_daily_report(conn, qdrant_client, target_date=None):
        assert conn is fake_conn
        assert qdrant_client is app.state.qdrant.client
        return {"date": target_date or expected, "total_matches": 0, "intents": []}

    with (
        patch("sembr.dashboard.routes.get_conn", return_value=fake_conn),
        patch(
            "sembr.dashboard.daily_report.build_daily_report",
            new=AsyncMock(side_effect=_fake_build_daily_report),
        ),
    ):
        client = TestClient(app)
        response = client.get("/api/dashboard/daily-report")

    assert response.status_code == 200, response.text
    assert response.json()["date"] == expected
