"""RustChain API client — inline minimal version for wallet CLI."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

import httpx

DEFAULT_BASE_URL = "https://rustchain.org"


class RustChainError(Exception):
    def __init__(self, message: str, status_code: Optional[int] = None):
        self.status_code = status_code
        super().__init__(message)


class RustChainClient:
    def __init__(self, base_url: str = DEFAULT_BASE_URL, timeout: float = 30.0):
        self.base_url = base_url.rstrip("/")
        self._client = httpx.Client(timeout=timeout, follow_redirects=True)

    def _get(self, path: str, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        url = f"{self.base_url}{path}"
        response = self._client.get(url, params=params)
        if response.status_code >= 400:
            raise RustChainError(f"HTTP {response.status_code}: {response.text[:200]}", response.status_code)
        return response.json()

    def _post(self, path: str, data: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        url = f"{self.base_url}{path}"
        response = self._client.post(url, json=data)
        if response.status_code >= 400:
            raise RustChainError(f"HTTP {response.status_code}: {response.text[:200]}", response.status_code)
        return response.json()

    def health(self) -> Dict[str, Any]:
        return self._get("/health")

    def epoch(self) -> Dict[str, Any]:
        return self._get("/epoch")

    def miners(self) -> List[Dict[str, Any]]:
        return self._get("/api/miners")

    def wallet_balance(self, address: str) -> Dict[str, Any]:
        return self._get("/wallet/balance", params={"address": address})

    def wallet_history(self, address: str, limit: int = 50, offset: int = 0) -> Dict[str, Any]:
        return self._get("/wallet/history", params={"address": address, "limit": limit, "offset": offset})

    def transfer(self, to: str, amount: float, **kwargs: Any) -> Dict[str, Any]:
        return self._post("/wallet/transfer/signed", data={"to": to, "amount": amount, **kwargs})

    def close(self) -> None:
        self._client.close()
