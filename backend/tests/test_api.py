import asyncio
import json
from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import service
from app.db import MATERIALS, PDF
from app.main import app
from app.seed import main

URL = "/api/v1/orders/853933"


@pytest.fixture(scope="module")
def client() -> Iterator[TestClient]:
    asyncio.run(main())
    asyncio.run(main())
    with TestClient(app) as browser:
        yield browser


def test_source_and_document(client: TestClient) -> None:
    assert client.get("/health").status_code == client.get("/ready").status_code == 200
    source = json.loads((MATERIALS / "order.json").read_bytes())
    response = client.get(URL)
    assert response.status_code == 200
    data = response.json()
    for field in (
        "number",
        "paymentStatus",
        "payer",
        "items",
        "totalCount",
        "processedCount",
        "currency",
        "totalKopecks",
    ):
        assert data[field] == source[field]
    assert data["totalKopecks"] == 13178600
    assert data["history"] == ["received", "current"]
    assert data["items"][-1]["lineTotalKopecks"] is None
    pdf = client.get(data["invoice"]["url"])
    assert pdf.status_code == 200
    assert pdf.headers["content-type"] == "application/pdf"
    assert "attachment" in pdf.headers["content-disposition"]
    assert pdf.content == PDF.read_bytes()


def test_no_file(
    client: TestClient, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(service, "PDF", tmp_path / PDF.name)
    assert client.get(URL).json()["invoice"]["url"] is None
    assert client.get(URL + "/invoice/download").status_code == 404


def test_projection_is_read_only(client: TestClient) -> None:
    before = client.get(URL).json()
    early = client.get(URL + "?scenario=received").json()
    assert early["pendingCount"] == 10 and early["totalKopecks"] is None
    assert early["invoice"]["url"] is None
    assert all(item["supplierName"] is None for item in early["items"])
    for scenario in ("review", "approved"):
        result = client.get(URL + "?scenario=" + scenario).json()
        assert result["history"][-1] == scenario
        assert result["pendingCount"] == 0 and result["excludedCount"] == 1
        assert result["totalKopecks"] == before["totalKopecks"]
    assert client.get(URL).json() == before


@pytest.mark.parametrize(
    ("url", "status"),
    [
        ("/api/v1/orders/999", 404),
        (URL + "?scenario=x", 422),
        ("/api/v1/orders/invalid", 422),
        (URL + "/invoice/download?scenario=received", 404),
    ],
)
def test_errors(client: TestClient, url: str, status: int) -> None:
    response = client.get(url)
    assert response.status_code == status
    assert set(response.json()["error"]) == {"code", "message"}


def test_read_only(client: TestClient) -> None:
    response = client.post(URL)
    assert response.status_code == 405
    assert response.headers["allow"] == "GET"
    assert response.json()["error"]["code"] == "method_not_allowed"
