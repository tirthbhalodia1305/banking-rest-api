# Banking REST API (Python, Flask, SQLite)

A multi-tiered backend that extends my C++ banking system into a REST API with a relational database.

## Architecture (3 tiers)
```
Client (Postman / curl)  ->  API layer (app.py, Flask)  ->  Business logic (models.py, Bank class)  ->  Database (db.py, SQLite)
```

## Features
- Create customers and accounts, deposit, withdraw, transfer and view transaction history.
- Fund transfers run inside a single database transaction with rollback on failure.
- Input validation and clear HTTP error codes (400, 404, 409).
- Automated tests with pytest (7 tests).

## Run
```
pip install -r requirements.txt
python app.py
```
Server starts at http://127.0.0.1:5000

## Run tests
```
python -m pytest -v
```

## Endpoints
| Method | URL | Body |
|---|---|---|
| POST | /customers | {"name": "Tirth", "email": "t@x.com"} |
| POST | /accounts | {"customer_id": 1, "initial_deposit": 500} |
| GET | /accounts/1 | |
| POST | /accounts/1/deposit | {"amount": 100} |
| POST | /accounts/1/withdraw | {"amount": 50} |
| POST | /transfer | {"from_account": 1, "to_account": 2, "amount": 75} |
| GET | /accounts/1/transactions | |
