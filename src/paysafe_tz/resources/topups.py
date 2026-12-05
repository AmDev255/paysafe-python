from __future__ import annotations

from typing import Any, Optional

from .. import _validate
from .._response import ApiObject
from .._transport import RequestOptions
from ..page import AsyncPage, Page
from ._base import AsyncResource, SyncResource, path, query, to_object, with_key

MIN_AMOUNT = 1000
MAX_AMOUNT = 10_000_000


def _validate_create(params: dict[str, Any]) -> None:
    _validate.required(params, ["amount", "phone"])
    _validate.amount(params["amount"], MIN_AMOUNT, MAX_AMOUNT)
    _validate.phone(params.get("phone"), "phone")
    _validate.boolean(params, "prompt")
    _validate.enum(params, "currency", ["TZS"])
    _validate.string(params, "reference", 1, 120)
    _validate.string(params, "description", 1, 255)
    if params.get("expires_in") is not None:
        _validate.amount(params["expires_in"], 60, 86400, "expires_in")


class Topups(SyncResource):
    def create(self, params: dict[str, Any], options: Optional[RequestOptions] = None) -> ApiObject:
        """Opens a top-up into your own balance (202 Accepted). An Idempotency-Key is generated when none is given."""
        _validate_create(params)
        return to_object(self._transport.request("POST", path("topups"), {}, params, with_key(options)))

    def list(
        self, params: Optional[dict[str, Any]] = None, options: Optional[RequestOptions] = None
    ) -> Page[ApiObject]:
        params = dict(params or {})
        response = self._transport.request("GET", path("topups"), query(params), None, options)
        return Page.from_body(response.body, response, lambda cursor: self.list({**params, "cursor": cursor}, options))

    def get(self, id: str, options: Optional[RequestOptions] = None) -> ApiObject:
        """The id is the id of the underlying payment (pay_...)."""
        return to_object(self._transport.request("GET", path("topups", _validate.id_(id)), None, None, options))


class AsyncTopups(AsyncResource):
    async def create(self, params: dict[str, Any], options: Optional[RequestOptions] = None) -> ApiObject:
        _validate_create(params)
        return to_object(await self._transport.request("POST", path("topups"), {}, params, with_key(options)))

    async def list(
        self, params: Optional[dict[str, Any]] = None, options: Optional[RequestOptions] = None
    ) -> AsyncPage[ApiObject]:
        params = dict(params or {})
        response = await self._transport.request("GET", path("topups"), query(params), None, options)
        return AsyncPage.from_body(
            response.body, response, lambda cursor: self.list({**params, "cursor": cursor}, options)
        )

    async def get(self, id: str, options: Optional[RequestOptions] = None) -> ApiObject:
        return to_object(await self._transport.request("GET", path("topups", _validate.id_(id)), None, None, options))
