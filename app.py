"""API layer (Flask). Converts HTTP requests to calls on the Bank class and back to JSON."""
from flask import Flask, jsonify, request

from db import init_db
from models import Bank, BankError


def create_app(db_path=None):
    app = Flask(__name__)
    init_db(db_path)
    bank = Bank(db_path)

    @app.errorhandler(BankError)
    def handle_bank_error(err):
        return jsonify({"error": err.message}), err.status

    def body():
        return request.get_json(silent=True) or {}

    @app.post("/customers")
    def create_customer():
        data = body()
        return jsonify(bank.create_customer(data.get("name"), data.get("email"))), 201

    @app.post("/accounts")
    def create_account():
        data = body()
        return jsonify(bank.create_account(data.get("customer_id"), data.get("initial_deposit", 0))), 201

    @app.get("/accounts/<int:account_id>")
    def get_account(account_id):
        return jsonify(bank.get_account(account_id))

    @app.post("/accounts/<int:account_id>/deposit")
    def deposit(account_id):
        return jsonify(bank.deposit(account_id, body().get("amount")))

    @app.post("/accounts/<int:account_id>/withdraw")
    def withdraw(account_id):
        return jsonify(bank.withdraw(account_id, body().get("amount")))

    @app.post("/transfer")
    def transfer():
        data = body()
        return jsonify(bank.transfer(data.get("from_account"), data.get("to_account"), data.get("amount")))

    @app.get("/accounts/<int:account_id>/transactions")
    def transactions(account_id):
        return jsonify(bank.history(account_id))

    return app


if __name__ == "__main__":
    create_app().run(debug=True)
