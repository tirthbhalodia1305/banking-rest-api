import os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import pytest
from app import create_app


@pytest.fixture
def client():
    path = tempfile.mktemp(suffix=".db")
    app = create_app(path)
    yield app.test_client()
    if os.path.exists(path):
        os.remove(path)


def make_account(client, email, deposit=0):
    cid = client.post("/customers", json={"name": "Test", "email": email}).get_json()["id"]
    return client.post("/accounts", json={"customer_id": cid, "initial_deposit": deposit}).get_json()["id"]


def test_deposit_and_withdraw(client):
    acc = make_account(client, "a@x.com", 100)
    assert client.post(f"/accounts/{acc}/deposit", json={"amount": 50}).get_json()["balance"] == 150
    assert client.post(f"/accounts/{acc}/withdraw", json={"amount": 30}).get_json()["balance"] == 120


def test_withdraw_insufficient_funds(client):
    acc = make_account(client, "b@x.com", 10)
    res = client.post(f"/accounts/{acc}/withdraw", json={"amount": 50})
    assert res.status_code == 400
    assert client.get(f"/accounts/{acc}").get_json()["balance"] == 10


def test_negative_amount_rejected(client):
    acc = make_account(client, "c@x.com", 10)
    assert client.post(f"/accounts/{acc}/deposit", json={"amount": -5}).status_code == 400


def test_transfer_success(client):
    a = make_account(client, "d@x.com", 200)
    b = make_account(client, "e@x.com", 0)
    res = client.post("/transfer", json={"from_account": a, "to_account": b, "amount": 75})
    assert res.status_code == 200
    assert client.get(f"/accounts/{a}").get_json()["balance"] == 125
    assert client.get(f"/accounts/{b}").get_json()["balance"] == 75


def test_transfer_to_missing_account_changes_nothing(client):
    a = make_account(client, "f@x.com", 100)
    res = client.post("/transfer", json={"from_account": a, "to_account": 9999, "amount": 40})
    assert res.status_code == 404
    assert client.get(f"/accounts/{a}").get_json()["balance"] == 100


def test_transaction_history(client):
    a = make_account(client, "g@x.com", 100)
    client.post(f"/accounts/{a}/withdraw", json={"amount": 20})
    history = client.get(f"/accounts/{a}/transactions").get_json()
    assert [t["type"] for t in history] == ["DEPOSIT", "WITHDRAW"]


def test_duplicate_email_rejected(client):
    client.post("/customers", json={"name": "A", "email": "dup@x.com"})
    assert client.post("/customers", json={"name": "B", "email": "dup@x.com"}).status_code == 409
