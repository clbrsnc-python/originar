"""Least-privilege user-level authorisation guards (Part G, Section 11)."""

from core.models import Analysis, Document, Project


def assert_project_owner(project: Project | None, user_id: int | None) -> Project:
    """Ensure the requesting user owns the project; raise PermissionError otherwise."""
    if project is None or user_id is None or project.user_id != user_id:
        raise PermissionError("Access denied: you do not have permission to access this project.")
    return project


def assert_document_owner(document: Document | None, user_id: int | None) -> Document:
    """Ensure the requesting user owns the parent project of this document."""
    if document is None or user_id is None or document.project is None or document.project.user_id != user_id:
        raise PermissionError("Access denied: you do not have permission to access this document.")
    return document


def assert_analysis_owner(analysis: Analysis | None, user_id: int | None) -> Analysis:
    """Ensure the requesting user owns the parent document's project."""
    if (
        analysis is None
        or user_id is None
        or analysis.document is None
        or analysis.document.project is None
        or analysis.document.project.user_id != user_id
    ):
        raise PermissionError("Access denied: you do not have permission to access this analysis.")
    return analysis
