"""User-scoped project and analysis persistence service."""

from datetime import datetime, timezone
import json

from sqlalchemy import select
from sqlalchemy.orm import Session

from config import get_settings
from core.authorisation import assert_project_owner
from core.file_manager import delete_stored_file, store_private_file
from core.models import Analysis, Document, Project


def create_project(
    db: Session,
    user_id: int,
    project_name: str,
    project_type: str = "Other",
    description: str | None = None,
) -> Project:
    """Create a new project owned by user_id."""
    proj = Project(
        user_id=user_id,
        project_name=project_name.strip() or "Untitled Project",
        project_type=project_type,
        description=description,
        status="active",
    )
    db.add(proj)
    db.flush()
    return proj


def list_user_projects(db: Session, user_id: int) -> list[Project]:
    """Return all projects belonging strictly to user_id."""
    return list(
        db.scalars(
            select(Project).where(Project.user_id == user_id).order_by(Project.updated_at.desc())
        ).all()
    )


def get_project_for_user(db: Session, project_id: int, user_id: int) -> Project:
    """Fetch a project and enforce ownership."""
    proj = db.scalar(select(Project).where(Project.id == project_id))
    return assert_project_owner(proj, user_id)


def save_analysis_to_project(
    db: Session,
    user_id: int,
    project_id: int,
    filename: str,
    mime_type: str,
    file_bytes: bytes,
    checksum: str,
    total_pages: int,
    total_words: int,
    extraction_quality_json: str,
    analysis_payload: dict,
) -> Analysis:
    """Persist an uploaded document and its completed analysis under an owned project."""
    proj = get_project_for_user(db, project_id, user_id)
    stored_name, stored_path = store_private_file(filename, file_bytes, temporary=False)

    doc = Document(
        project_id=proj.id,
        original_filename=filename,
        stored_filename=stored_name,
        mime_type=mime_type,
        file_size=len(file_bytes),
        checksum=checksum,
        total_pages=total_pages,
        total_words=total_words,
        extraction_status="completed",
        extraction_quality=extraction_quality_json,
        storage_path=str(stored_path),
    )
    db.add(doc)
    db.flush()

    scores = analysis_payload["scores"]
    settings = get_settings()
    now = datetime.now(timezone.utc)
    analysis = Analysis(
        document_id=doc.id,
        analysis_version=settings.methodology_version,
        analysis_status="completed",
        configuration_json=analysis_payload["config"].model_dump_json(),
        extraction_status="partial" if analysis_payload["quality_report"].is_partial else "complete",
        source_coverage_json=json.dumps({"has_sources": analysis_payload.get("has_sources", False)}),
        started_at=now,
        completed_at=now,
        overall_similarity=scores.overall_similarity,
        adjusted_similarity=scores.adjusted_similarity,
        exact_similarity=scores.exact_similarity,
        near_exact_similarity=scores.near_exact_similarity,
        fuzzy_similarity=scores.fuzzy_similarity,
        semantic_coverage=scores.semantic_coverage,
    )
    db.add(analysis)
    db.flush()
    return analysis


def delete_project(db: Session, project_id: int, user_id: int) -> bool:
    """Verify ownership, delete stored files, and cascade-delete project records."""
    proj = get_project_for_user(db, project_id, user_id)
    for doc in proj.documents:
        delete_stored_file(doc.storage_path)
    db.delete(proj)
    db.flush()
    return True
