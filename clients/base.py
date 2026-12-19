import logging
from typing import Any
import uuid

from internal_client import InternalClient
from internal_middleware.context import request_id_var, user_claims

from app.config import settings

logger = logging.getLogger(__name__)


class BaseGatewayClient(InternalClient):
    def __init__(self, base_url: str):
        super().__init__(
            base_url=base_url,
            service_id=settings.service_id,
            service_token=settings.service_token,
            gateway_name=settings.gateway_name,
            access_token_expire_sec=settings.access_token_expire_sec,
            jwt_secret=settings.jwt_secret,
            timeout=10.0,
        )

    def _get_request_id(self) -> str:
        return request_id_var.get() or str(uuid.uuid4())

    def _get_user_context(self) -> str:
        return self._build_user_context(user_claims.get())

    async def _request_admin(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        json: dict[str, Any] | None = None,
    ):
        return await self.request(
            method=method,
            path=path,
            # user_context=self._get_user_context(),
            request_id=self._get_request_id(),
            params=params,
            json=json,
        )
