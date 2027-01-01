"""Pydantic v2 schemas for Originar evidence, extraction, configuration, and scoring."""

from datetime import datetime
from enum import Enum
from typing import Literal

from pydantic import BaseModel, Field


class EvidenceStatus(str, Enum):
    """Allowed evidence verification statuses (Section 5, Module 07)."""

    VERIFIED_TEXTUAL_MATCH = "VERIFIED_TEXTUAL_MATCH"
    POTENTIAL_SEMANTIC_MATCH = "POTENTIAL_SEMANTIC_MATCH"
    SOURCE_INACCESSIBLE = "SOURCE_INACCESSIBLE"
    UNVERIFIED_SIGNAL = "UNVERIFIED_SIGNAL"


class MatchMethod(str, Enum):
    """Supported similarity detection methods."""

    EXACT = "exact"
    NEAR_EXACT = "near_exact"
    FUZZY = "fuzzy"
    SEMANTIC = "semantic"


class StageStatus(str, Enum):
    """Execution states for the 25-stage analysis pipeline."""

    PENDING = "Pending"
    RUNNING = "Running"
    COMPLETED = "Completed"
    PARTIALLY_COMPLETED = "Partially completed"
    FAILED = "Failed"
    SKIPPED = "Skipped"


class ProjectType(str, Enum):
    """Supported academic project categories."""

    ASSIGNMENT = "Assignment"
    DISSERTATION = "Dissertation"
    THESIS = "Thesis"
    RESEARCH_ARTICLE = "Research Article"
    REVIEW_ARTICLE = "Review Article"
    CONFERENCE_PAPER = "Conference Paper"
    RESEARCH_PROPOSAL = "Research Proposal"
    OTHER = "Other"


class SourceRef(BaseModel):
    """Verified or identified source reference metadata."""

    title: str = Field(..., min_length=1)
    url: str | None = None
    doi: str | None = None
    provider: str = Field(..., min_length=1)


class EvidenceRecord(BaseModel):
    """Canonical structured match record (Section 7)."""

    match_id: str = Field(..., pattern=r"^MATCH-\d{5,}$")
    document_passage: str = Field(..., min_length=1)
    source: SourceRef
    source_passage: str | None = None
    method: MatchMethod
    match_score: float = Field(..., ge=0.0, le=100.0)
    evidence_status: EvidenceStatus
    retrieved_at: datetime | None = None
    excluded: bool = False


class ExtractionQualityReport(BaseModel):
    """Discloses document extraction completeness and warnings (Module 01)."""

    total_pages: int = Field(..., ge=0)
    successfully_processed_pages: int = Field(..., ge=0)
    failed_pages: int = Field(..., ge=0)
    ocr_processed_pages: int = Field(..., ge=0)
    extracted_word_count: int = Field(..., ge=0)
    warnings: list[str] = Field(default_factory=list)
    is_partial: bool = False


class AnalysisThresholds(BaseModel):
    """Configurable matching thresholds stored with each analysis."""

    near_exact_jaccard: float = Field(default=0.70, ge=0.1, le=1.0)
    fuzzy_ratio: float = Field(default=85.0, ge=50.0, le=100.0)
    semantic_cosine: float = Field(default=0.82, ge=0.5, le=1.0)


class AnalysisConfig(BaseModel):
    """Per-analysis configuration."""

    enable_exact: bool = True
    enable_near_exact: bool = True
    enable_fuzzy: bool = True
    enable_semantic: bool = True
    enable_scholarly_discovery: bool = True
    enable_web_discovery: bool = False
    exclude_bibliography: bool = True
    exclude_acknowledgements: bool = True
    exclude_quotations: bool = False
    privacy_mode: Literal["temporary", "saved"] = "temporary"
    thresholds: AnalysisThresholds = Field(default_factory=AnalysisThresholds)
