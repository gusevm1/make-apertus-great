import json
from typing import Any

import httpx2
import pytest
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from app.features.transaction_tags.models import TransactionTagORM
from app.main import app
from tests.conftest import FakeApertus
from tests.test_transaction_tags import (
    LUKAS_BOOKINGS,
    _bank_client,
    _categorise_only,
    _rows_of,
    _tags,
)


def _unsure(request_body: dict[str, Any]) -> str:
    rows = _rows_of(request_body=request_body)
    return json.dumps(
        {
            "rows": [
                {"ref": ref, "category": "groceries", "certainty": "medium", "alternative": "other"}
                for ref in rows
            ]
        }
    )


@pytest.fixture
async def lukas(client: httpx2.AsyncClient, apertus: FakeApertus) -> httpx2.AsyncClient:
    app.state.banking = _bank_client(
        bookings_by_token={"customer-token": ("CUST-001", LUKAS_BOOKINGS)}
    )
    apertus.structured_reply = _unsure
    return client


async def test_a_run_gives_unsure_rows_from_before_a_second_choice_once(
    lukas: httpx2.AsyncClient,
    apertus: FakeApertus,
    session: AsyncSession,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    await _categorise_only(api=lukas, monkeypatch=monkeypatch)
    # As stored before Apertus gave a second choice.
    await session.execute(update(TransactionTagORM).values(category_alternative=None))
    await session.commit()
    apertus.requests.clear()

    await _categorise_only(api=lukas, monkeypatch=monkeypatch)
    await _categorise_only(api=lukas, monkeypatch=monkeypatch)

    # One request: the second run has nothing left without a second choice.
    assert len(apertus.requests) == 1
    tags = await _tags(api=lukas)
    assert tags["BK-1"]["category_alternative"] == "other"
    assert tags["BK-4"]["category_alternative"] is None
