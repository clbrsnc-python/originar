"""Stage 7 tests: DuckDuckGoWebProvider, sentence burstiness, OAuth user isolation, and path safety."""

from pathlib import Path

import pytest
from sqlalchemy.orm import sessionmaker

from core.authentication import upsert_google_user
from core.database import Base, create_db_engine
from core.file_manager import _safe_resolve_under
from discovery.web_search import DuckDuckGoWebProvider, get_default_web_provider
from document.segmenter import segment_document
from evidence.structural_signals import analyze_structural_signals
from services.project_service import create_project, delete_project, get_project_for_user, list_user_projects


def test_duckduckgo_provider_normalisation_and_default():
    provider = get_default_web_provider()
    assert isinstance(provider, DuckDuckGoWebProvider)

    cands = provider.normalise_results(
        [
            {
                "title": "Municipal Waste Governance",
                "href": "https://example.org/waste",
                "body": "Public policy instruments for urban waste.",
            }
        ]
    )
    assert len(cands) == 1
    assert cands[0].provider == "duckduckgo_web"
    assert cands[0].domain == "example.org"


def test_sentence_level_burstiness_signal():
    # 10 uniform sentences (~16 words each) -> low StdDev
    uniform_sents = [
        f"Urban municipal waste management policy number {i} requires coordinated local governance across growing coastal cities today."
        for i in range(10)
    ]
    text = " ".join(uniform_sents)
    paras, sents = segment_document(text)
    res = analyze_structural_signals(paras, sents)
    categories = {o.category for o in res.observations}
    assert "Low Sentence Burstiness" in categories


def test_user_isolation_and_project_crud(tmp_path):
    db_file = tmp_path / "auth_test.db"
    engine = create_db_engine(f"sqlite:///{db_file.as_posix()}")
    import core.models  # noqa: F401

    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine, future=True)

    with Session() as db:
        alice = upsert_google_user("alice@example.edu", "Alice", db)
        bob = upsert_google_user("bob@example.edu", "Bob", db)
        assert alice.user_id is not None and bob.user_id is not None

        proj = create_project(db, alice.user_id, "Alice Thesis", "Thesis")
        db.commit()

        assert len(list_user_projects(db, alice.user_id)) == 1
        assert len(list_user_projects(db, bob.user_id)) == 0

        # Negative Test I: Bob cannot access or delete Alice's project
        with pytest.raises(PermissionError):
            get_project_for_user(db, proj.id, bob.user_id)
        with pytest.raises(PermissionError):
            delete_project(db, proj.id, bob.user_id)

        assert delete_project(db, proj.id, alice.user_id) is True
        db.commit()
        assert len(list_user_projects(db, alice.user_id)) == 0


def test_path_traversal_rejected(tmp_path):
    with pytest.raises(ValueError):
        _safe_resolve_under(tmp_path, "../../outside.txt")
    safe = _safe_resolve_under(tmp_path, "valid.pdf")
    assert safe.parent == tmp_path.resolve()
