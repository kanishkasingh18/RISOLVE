from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import sessionmaker, declarative_base
from app.core.config import settings

# Create database engine
# connect_args={"check_same_thread": False} is needed only for SQLite in FastAPI
connect_args = {"check_same_thread": False} if settings.DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(settings.DATABASE_URL, connect_args=connect_args)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

def init_db():
    from app.models import Base  # Import models so metadata registers
    Base.metadata.create_all(bind=engine)

    inspector = inspect(engine)
    if "risk_cases" in inspector.get_table_names():
        columns = [c["name"] for c in inspector.get_columns("risk_cases")]
        new_cols = {
            "human_decision": "VARCHAR",
            "decision_reason": "VARCHAR",
            "reviewer_note": "TEXT",
            "final_outcome": "VARCHAR DEFAULT 'PENDING'",
            "decision_timestamp": "DATETIME",
            "review_duration_seconds": "INTEGER",
            "ai_recommendation": "VARCHAR",
            "ai_human_agreement": "BOOLEAN",
            "override_reason": "VARCHAR",
            "reviewer_id": "VARCHAR DEFAULT 'Demo Reviewer'",
            "useful_evidence_types": "TEXT",
            "ai_recommendation_useful": "VARCHAR",
            "investigation_started_at": "DATETIME",
            "review_ready_at": "DATETIME",
        }
        with engine.connect() as conn:
            for col, col_type in new_cols.items():
                if col not in columns:
                    try:
                        conn.execute(text(f"ALTER TABLE risk_cases ADD COLUMN {col} {col_type}"))
                        conn.commit()
                    except Exception as e:
                        pass

    if "case_audit_events" in inspector.get_table_names():
        audit_cols = [c["name"] for c in inspector.get_columns("case_audit_events")]
        if "actor_id" not in audit_cols:
            with engine.connect() as conn:
                try:
                    conn.execute(text("ALTER TABLE case_audit_events ADD COLUMN actor_id VARCHAR"))
                    conn.commit()
                except Exception as e:
                    pass

    # Seed demo users and synthetic portfolio data if running in demo / public_demo mode
    from app.auth.service import seed_demo_users
    from app.database.seed_demo import seed_synthetic_portfolio_data
    db = SessionLocal()
    try:
        seed_demo_users(db)
        if settings.RISOLVE_AUTO_SEED_DEMO and settings.RISOLVE_AUTH_MODE.lower().strip() in ("demo", "public_demo"):
            seed_synthetic_portfolio_data(db)
    finally:
        db.close()

# Dependency for FastAPI to get DB session
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

