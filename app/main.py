import os
import sqlite3
from contextlib import closing
from datetime import date
from decimal import Decimal
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

app = FastAPI(title="Budget Tracker", version="1.2.0")


class TransactionIn(BaseModel):
    kind: Literal["income", "expense"]
    amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    category: str = Field(min_length=1, max_length=50)
    day: date = Field(default_factory=date.today)


def db():
    con = sqlite3.connect(os.getenv("DB_PATH", "budget.db"))
    con.row_factory = sqlite3.Row
    con.execute(
        "CREATE TABLE IF NOT EXISTS tx (id INTEGER PRIMARY KEY, kind TEXT,"
        " paise INTEGER, category TEXT, day TEXT)"
    )
    return closing(con)


def as_dict(row):
    return {"id": row["id"], "kind": row["kind"], "amount": row["paise"] / 100,
            "category": row["category"], "day": row["day"]}


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/transactions", status_code=201)
def add(tx: TransactionIn):
    with db() as con, con:
        cur = con.execute(
            "INSERT INTO tx (kind, paise, category, day) VALUES (?, ?, ?, ?)",
            (tx.kind, int(tx.amount * 100), tx.category, tx.day.isoformat()),
        )
        row = con.execute("SELECT * FROM tx WHERE id = ?", (cur.lastrowid,)).fetchone()
        return as_dict(row)


@app.get("/transactions")
def list_all():
    with db() as con:
        return [as_dict(r) for r in con.execute("SELECT * FROM tx ORDER BY day, id")]


@app.delete("/transactions/{tx_id}", status_code=204)
def delete(tx_id: int):
    with db() as con, con:
        if con.execute("DELETE FROM tx WHERE id = ?", (tx_id,)).rowcount == 0:
            raise HTTPException(404, "Transaction not found")


@app.get("/summary")
def summary():
    totals = {"income": 0, "expense": 0}
    spent = {}
    with db() as con:
        for r in con.execute("SELECT * FROM tx"):
            totals[r["kind"]] += r["paise"]
            if r["kind"] == "expense":
                spent[r["category"]] = spent.get(r["category"], 0) + r["paise"]
    return {
        "income": totals["income"] / 100,
        "expense": totals["expense"] / 100,
        "balance": (totals["income"] - totals["expense"]) / 100,
        "expense_by_category": {k: v / 100 for k, v in spent.items()},
    }


@app.get("/", include_in_schema=False)
def home():
    return FileResponse(os.path.join(os.path.dirname(__file__), "static", "index.html"))
