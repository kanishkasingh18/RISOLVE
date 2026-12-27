import pytest
import os
import sys
import argparse

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))

from app.database.session import SessionLocal, Base, engine
from app.models import Transaction, Merchant, Customer
from scripts import generate_data

def test_generation_output():
    db = SessionLocal()
    total_tx = db.query(Transaction).count()
    assert total_tx > 0, "No transactions generated"
    
    # Check demos
    demo = db.query(Transaction).filter(Transaction.transaction_id == "DEMO-RS-001").first()
    assert demo is not None
    assert demo.risk_label == 0
    
    # Verify temporal features are present
    assert demo.customer_transaction_count >= 0
    assert demo.customer_average_amount >= 0.0
    
    db.close()

def test_reproducibility_and_exact_count(monkeypatch, tmp_path):
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker

    iso_db = tmp_path / "gen_iso.db"
    iso_engine = create_engine(f"sqlite:///{iso_db}", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=iso_engine)
    IsoSession = sessionmaker(autocommit=False, autoflush=False, bind=iso_engine)

    monkeypatch.setattr(generate_data, "engine", iso_engine)
    monkeypatch.setattr(generate_data, "SessionLocal", IsoSession)

    # Mock parse_args to return a specific configuration
    class Args:
        transactions = 100
        customers = 10
        merchants = 5
        risk_rate = 0.12
        seed = 42

    monkeypatch.setattr(generate_data, "parse_args", lambda: Args())

    try:
        # Run first time
        generate_data.main()

        db = IsoSession()
        count1 = db.query(Transaction).count()
        assert count1 == 100, f"Expected 100 transactions, got {count1}"

        # Get first 10 transactions' amounts
        amounts1 = [t.amount for t in db.query(Transaction).order_by(Transaction.id).limit(10).all()]
        db.close()

        # Run second time with same seed
        generate_data.main()
        db = IsoSession()
        amounts2 = [t.amount for t in db.query(Transaction).order_by(Transaction.id).limit(10).all()]
        db.close()

        assert amounts1 == amounts2, "Dataset is not reproducible with same seed"

        # Run third time with different seed
        class ArgsDiff:
            transactions = 100
            customers = 10
            merchants = 5
            risk_rate = 0.12
            seed = 99

        monkeypatch.setattr(generate_data, "parse_args", lambda: ArgsDiff())
        generate_data.main()

        db = IsoSession()
        amounts3 = [t.amount for t in db.query(Transaction).order_by(Transaction.id).limit(10).all()]
        db.close()

        assert amounts1 != amounts3, "Dataset should differ with different seeds"
    finally:
        iso_engine.dispose()
