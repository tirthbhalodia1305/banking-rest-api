"""Business logic (OOP). The API layer calls this class; it never touches SQL directly."""
from db import get_connection


class BankError(Exception):
    """Raised for business rule violations (bad amount, low balance, missing account)."""

    def __init__(self, message, status=400):
        super().__init__(message)
        self.message = message
        self.status = status


class Bank:
    def __init__(self, db_path=None):
        self.db_path = db_path

    def _conn(self):
        return get_connection(self.db_path)

    @staticmethod
    def _check_amount(amount):
        if not isinstance(amount, (int, float)) or isinstance(amount, bool) or amount <= 0:
            raise BankError("Amount must be a positive number")

    # ---------- customers and accounts ----------
    def create_customer(self, name, email):
        if not name or not email:
            raise BankError("Name and email are required")
        conn = self._conn()
        try:
            cur = conn.execute("INSERT INTO customers (name, email) VALUES (?, ?)", (name, email))
            conn.commit()
            return {"id": cur.lastrowid, "name": name, "email": email}
        except Exception:
            raise BankError("A customer with this email already exists", 409)
        finally:
            conn.close()

    def create_account(self, customer_id, initial_deposit=0):
        if initial_deposit < 0:
            raise BankError("Initial deposit cannot be negative")
        conn = self._conn()
        try:
            if not conn.execute("SELECT 1 FROM customers WHERE id = ?", (customer_id,)).fetchone():
                raise BankError("Customer not found", 404)
            cur = conn.execute("INSERT INTO accounts (customer_id, balance) VALUES (?, ?)",
                               (customer_id, initial_deposit))
            account_id = cur.lastrowid
            if initial_deposit > 0:
                conn.execute("INSERT INTO transactions (account_id, type, amount) VALUES (?, 'DEPOSIT', ?)",
                             (account_id, initial_deposit))
            conn.commit()
            return {"id": account_id, "customer_id": customer_id, "balance": initial_deposit}
        finally:
            conn.close()

    def get_account(self, account_id):
        conn = self._conn()
        try:
            row = conn.execute("SELECT * FROM accounts WHERE id = ?", (account_id,)).fetchone()
            if not row:
                raise BankError("Account not found", 404)
            return dict(row)
        finally:
            conn.close()

    # ---------- money operations ----------
    def deposit(self, account_id, amount):
        self._check_amount(amount)
        conn = self._conn()
        try:
            self._require_account(conn, account_id)
            conn.execute("UPDATE accounts SET balance = balance + ? WHERE id = ?", (amount, account_id))
            conn.execute("INSERT INTO transactions (account_id, type, amount) VALUES (?, 'DEPOSIT', ?)",
                         (account_id, amount))
            conn.commit()
        finally:
            conn.close()
        return self.get_account(account_id)

    def withdraw(self, account_id, amount):
        self._check_amount(amount)
        conn = self._conn()
        try:
            balance = self._require_account(conn, account_id)["balance"]
            if balance < amount:
                raise BankError("Insufficient funds")
            conn.execute("UPDATE accounts SET balance = balance - ? WHERE id = ?", (amount, account_id))
            conn.execute("INSERT INTO transactions (account_id, type, amount) VALUES (?, 'WITHDRAW', ?)",
                         (account_id, amount))
            conn.commit()
        finally:
            conn.close()
        return self.get_account(account_id)

    def transfer(self, from_id, to_id, amount):
        """All four steps happen inside ONE database transaction:
        either every step succeeds (commit) or none of them do (rollback)."""
        self._check_amount(amount)
        if from_id == to_id:
            raise BankError("Cannot transfer to the same account")
        conn = self._conn()
        try:
            sender = self._require_account(conn, from_id)
            self._require_account(conn, to_id)
            if sender["balance"] < amount:
                raise BankError("Insufficient funds")
            conn.execute("UPDATE accounts SET balance = balance - ? WHERE id = ?", (amount, from_id))
            conn.execute("UPDATE accounts SET balance = balance + ? WHERE id = ?", (amount, to_id))
            conn.execute("INSERT INTO transactions (account_id, type, amount, related_account_id) "
                         "VALUES (?, 'TRANSFER_OUT', ?, ?)", (from_id, amount, to_id))
            conn.execute("INSERT INTO transactions (account_id, type, amount, related_account_id) "
                         "VALUES (?, 'TRANSFER_IN', ?, ?)", (to_id, amount, from_id))
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()
        return {"from": self.get_account(from_id), "to": self.get_account(to_id)}

    def history(self, account_id):
        self.get_account(account_id)
        conn = self._conn()
        try:
            rows = conn.execute("SELECT * FROM transactions WHERE account_id = ? ORDER BY id",
                                (account_id,)).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    @staticmethod
    def _require_account(conn, account_id):
        row = conn.execute("SELECT * FROM accounts WHERE id = ?", (account_id,)).fetchone()
        if not row:
            raise BankError(f"Account {account_id} not found", 404)
        return row
