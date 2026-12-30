import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from backend.main import app
from contracts.schemas import OfferTerms, TimeWindow


def test_health():
    assert TestClient(app).get("/api/v1/health").json() == {"status": "ok"}


@pytest.mark.parametrize("price", [-1, 1.5, "200", True])
def test_invalid_money(price):
    with pytest.raises(ValidationError):
        OfferTerms(price_cents=price, fulfillment="pickup", window={
            "start": "2027-01-02T12:00:00Z", "end": "2027-01-02T13:00:00Z"
        })


def test_naive_timestamp_rejected():
    with pytest.raises(ValidationError):
        TimeWindow(start="2027-01-02T12:00:00", end="2027-01-02T13:00:00")


def test_reverse_window_rejected():
    with pytest.raises(ValidationError):
        TimeWindow(start="2027-01-02T13:00:00Z", end="2027-01-02T12:00:00Z")
