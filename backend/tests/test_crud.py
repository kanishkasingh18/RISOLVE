import pytest
import os
import sys

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app.database.session import SessionLocal
from app.services.crud_merchant import get_merchants
from app.services.crud_customer import get_customers
from app.services.crud_transaction import get_transactions

def test_crud_merchants():
    db = SessionLocal()
    merchants = get_merchants(db, limit=5)
    assert isinstance(merchants, list)
    db.close()

def test_crud_customers():
    db = SessionLocal()
    customers = get_customers(db, limit=5)
    assert isinstance(customers, list)
    db.close()

def test_crud_transactions():
    db = SessionLocal()
    txs = get_transactions(db, limit=5)
    assert isinstance(txs, list)
    db.close()
