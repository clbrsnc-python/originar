"""Stage 1 foundation tests: config, database schema, Pydantic schemas, and auth."""

from datetime import datetime, timezone

import pytest
from pydantic import ValidationError
from sqlalchemy import inspect

from config import get_settings
from core.authentication import build_google_oauth_url, create_guest_user
from core.database import Base, create_db_engine
from core.models import Project, User
from core.schemas import EvidenceRecord, EvidenceStatus, MatchMethod


def test_settings_brand_identity():
    settings = get_settings()
    assert settings.app_name == "Originar"
    assert settings.app_tagline == "Origin. Observe. Outcome."
    assert settings.enable_ai_explanations is False


def test_database_schema_creates_all_ten_tables(tmp_path):
    db_file = tmp_path / "test_originar.db"
    engine = create_db_engine(f"sqlite:///{db_file.as_posix()}")
    import core.models  # noqa: F401

    Base.metadata.create_all(bind=engine)
    inspector = inspect(engine)
    expected_tables = {
        "users",
        "projects",
        "documents",
        "analyses",
        "source_records",
        "source_passages",
        "match_records",
        "exclusions",
        "analysis_logs",
        "provider_usage",
    }
    assert expected_tables.issubset(set(inspector.get_table_names()))


def test_evidence_record_validation():
    rec = EvidenceRecord(
        match_id="MATCH-00001",
        document_passage="Sample document sentence.",
        source={
            "title": "Sample Paper",
            "url": "https://example.org/paper",
            "doi": None,
            "provider": "openalex",
        },
        source_passage="Sample document sentence.",
        method=MatchMethod.EXACT,
        match_score=100.0,
        evidence_status=EvidenceStatus.VERIFIED_TEXTUAL_MATCH,
        retrieved_at=datetime.now(timezone.utc),
        excluded=False,
    )
    assert rec.evidence_status == EvidenceStatus.VERIFIED_TEXTUAL_MATCH

    with pytest.raises(ValidationError):
        EvidenceRecord(
            match_id="BAD-ID",
            document_passage="Text",
            source={"title": "S", "provider": "openalex"},
            method=MatchMethod.EXACT,
            match_score=120.0,
            evidence_status=EvidenceStatus.VERIFIED_TEXTUAL_MATCH,
        )


def test_guest_user_and_oauth_url():
    guest = create_guest_user()
    assert guest.is_authenticated is False
    assert guest.auth_provider == "guest"
    assert guest.guest_session_id
    # Without env credentials, build_google_oauth_url returns None cleanly
    assert build_google_oauth_url("state123") is None
