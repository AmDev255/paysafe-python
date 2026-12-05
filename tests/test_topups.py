from __future__ import annotations

from typing import Any

import pytest

from paysafe_tz import AsyncPage, InvalidRequestError, Page, RequestOptions

from .conftest import make_async_client, make_client

ID = "pay_01KD7Q2M8XN4T6R9V3B5C7E1FH"
TOPUP: dict[str, Any] = {
    "id": ID,
    "object": "topup",
    "status": "created",
    "amount": 500000,
    "currency": "TZS",
    "fee": None,
    "net": None,
    "phone": "+255712345000",
    "prompt": False,
    "checkout": None,
    "reference": "FLOAT-DEC-03",
    "description": "Balance top-up",
    "failure": None,
    "livemode": False,
    "expires_at": "2026-12-03T10:30:00.000Z",
    "succeeded_at": None,
    "created_at": "2026-12-03T10:00:00.000Z",
    "updated_at": "2026-12-03T10:00:00.000Z",
}
BODY = {"amount": 500000, "phone": "+255712345000", "prompt": False, "reference": "FLOAT-DEC-03"}


def test_create_sends_documented_request() -> None:
    client, queue, _ = make_client()
    queue.json(202, TOPUP)
    topup = client.topups.create(BODY, RequestOptions(idempotency_key="topup-1"))
    request = queue.last
    assert request.method == "POST" and request.url.path == "/v1/topups"
    assert request.headers["idempotency-key"] == "topup-1"
    assert queue.last_body() == BODY
    assert topup.id == ID and topup.object == "topup" and topup.checkout is None and topup.fee is None


def test_create_generates_idempotency_key() -> None:
    client, queue, _ = make_client()
    queue.json(202, TOPUP)
    client.topups.create({"amount": 5000, "phone": "+255712345000"})
    assert queue.last.headers["idempotency-key"]
    assert "prompt" not in queue.last_body()


@pytest.mark.parametrize(
    "override",
    [
        {"amount": 999},
        {"amount": 10_000_001},
        {"phone": "0712345000"},
        {"prompt": "yes"},
        {"currency": "USD"},
        {"reference": "x" * 121},
        {"description": "x" * 256},
        {"expires_in": 59},
        {"expires_in": 86401},
    ],
)
def test_create_validates_before_sending(override: dict[str, Any]) -> None:
    client, queue, _ = make_client()
    with pytest.raises(InvalidRequestError):
        client.topups.create({**BODY, **override})
    assert queue.requests == []


def test_get_exposes_checkout() -> None:
    client, queue, _ = make_client()
    checkout = {"pay_token": "80008000", "qr": "000201010212", "url": None}
    queue.json(200, {**TOPUP, "status": "requires_action", "checkout": checkout})
    topup = client.topups.get(ID)
    assert queue.last.method == "GET" and queue.last.url.path == f"/v1/topups/{ID}"
    assert "idempotency-key" not in queue.last.headers
    assert topup.checkout["pay_token"] == "80008000" and topup.checkout["url"] is None


def test_get_rejects_bad_id() -> None:
    client, queue, _ = make_client()
    with pytest.raises(InvalidRequestError):
        client.topups.get("../payments")
    assert queue.requests == []


def test_list_auto_pages() -> None:
    client, queue, _ = make_client()
    queue.json(200, {"object": "list", "data": [{**TOPUP, "id": "pay_1"}], "has_more": True, "next_cursor": "c2"})
    queue.json(200, {"object": "list", "data": [{**TOPUP, "id": "pay_2"}], "has_more": False, "next_cursor": None})
    page = client.topups.list({"limit": 1})
    assert isinstance(page, Page)
    assert [t.id for t in page.auto_paging_iter()] == ["pay_1", "pay_2"]
    assert queue.requests[0].url.path == "/v1/topups"
    assert str(queue.requests[1].url) == "https://api.test.invalid/v1/topups?limit=1&cursor=c2"


async def test_async_create_get_and_list() -> None:
    client, queue, _ = make_async_client()
    queue.json(202, TOPUP)
    queue.json(200, TOPUP)
    queue.json(200, {"object": "list", "data": [{**TOPUP, "id": "pay_1"}], "has_more": True, "next_cursor": "c2"})
    queue.json(200, {"object": "list", "data": [{**TOPUP, "id": "pay_2"}], "has_more": False, "next_cursor": None})
    async with client:
        created = await client.topups.create(BODY)
        assert created.id == ID and queue.requests[0].headers["idempotency-key"]
        assert (await client.topups.get(ID)).id == ID
        page = await client.topups.list({"limit": 1})
        assert isinstance(page, AsyncPage)
        assert [t.id async for t in page] == ["pay_1", "pay_2"]
