"""
core/document_qa/models.py — Data models, enums, and scorecard structures for J.A.R.V.I.S. Document QA.
"""

from dataclasses import dataclass, field, asdict
from enum import Enum
from typing import List, Dict, Any, Optional
from datetime import datetime


class DocumentCategory(str, Enum):
    ACADEMIC = "academic"
    BUSINESS = "business"
    FINANCIAL = "financial"
    PROFESSIONAL = "professional"
    TECHNICAL = "technical"
    CREATIVE_PRESENTATION = "creative_presentation"
    SPREADSHEET = "spreadsheet"
    GENERAL = "general"


class SourceTier(int, Enum):
    TIER_1_PRIMARY = 1      # Official filings, government pub, primary docs, SEC/EDGAR, RFCs
    TIER_2_SCHOLARLY = 2    # Peer-reviewed journal, IEEE, ArXiv, OpenAlex, CrossRef indexed
    TIER_3_JOURNALISTIC = 3 # Bloomberg, Reuters, WSJ, FT, authoritative industry press
    TIER_4_SECONDARY = 4    # Community blogs, Wikipedia, medium posts, discussions
    TIER_5_UNVERIFIED = 5   # Unsupported snippets, hallucinated links, unverified forums


class ClaimType(str, Enum):
    FACT = "fact"
    INTERPRETATION = "interpretation"
    PREDICTION = "prediction"
    ASSUMPTION = "assumption"
    HYPOTHESIS = "hypothesis"
    RECOMMENDATION = "recommendation"
    PROPOSED_MODEL = "proposed_model"


class ClaimStatus(str, Enum):
    VERIFIED = "VERIFIED"
    PARTIALLY_VERIFIED = "PARTIALLY_VERIFIED"
    CONFLICTING_EVIDENCE = "CONFLICTING_EVIDENCE"
    UNVERIFIED = "UNVERIFIED"
    OUTDATED = "OUTDATED"
    UNSUPPORTED = "UNSUPPORTED"
    NOT_APPLICABLE = "NOT_APPLICABLE"


class IssueSeverity(str, Enum):
    CRITICAL = "CRITICAL"  # Blocks VALIDATED status (fabrications, math errors, file corruption)
    HIGH = "HIGH"          # Blocks VALIDATED status (unsupported claims, broken citations)
    MEDIUM = "MEDIUM"      # Warning (formatting inconsistencies, weak attribution)
    LOW = "LOW"            # Advisory (minor styling or cosmetic spacing)


class QAStatus(str, Enum):
    DRAFT = "DRAFT"
    VALIDATION_IN_PROGRESS = "VALIDATION_IN_PROGRESS"
    NEEDS_REVISION = "NEEDS_REVISION"
    REQUIRES_USER_REVIEW = "REQUIRES_USER_REVIEW"
    VALIDATED = "VALIDATED"


@dataclass
class SourceEvidence:
    source_id: str
    title: str
    authors: List[str] = field(default_factory=list)
    year: Optional[int] = None
    publication_date: Optional[str] = None
    url: Optional[str] = None
    doi: Optional[str] = None
    category: str = "general"
    tier: SourceTier = SourceTier.TIER_3_JOURNALISTIC
    authority_level: str = "Medium"
    extracted_text: str = ""
    verified: bool = False
    is_snippet_only: bool = False
    doi_verified: bool = False
    journal_or_publisher: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        d = asdict(self)
        d["tier"] = int(self.tier)
        return d


@dataclass
class Claim:
    claim_id: str
    text: str
    claim_type: ClaimType = ClaimType.FACT
    evidence_ids: List[str] = field(default_factory=list)
    status: ClaimStatus = ClaimStatus.UNVERIFIED
    confidence: float = 0.0
    reasoning: str = ""
    conflicting_notes: Optional[str] = None
    section: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "claim_id": self.claim_id,
            "text": self.text,
            "claim_type": self.claim_type.value,
            "evidence_ids": self.evidence_ids,
            "status": self.status.value,
            "confidence": self.confidence,
            "reasoning": self.reasoning,
            "conflicting_notes": self.conflicting_notes,
            "section": self.section
        }


@dataclass
class ValidationIssue:
    severity: IssueSeverity
    code: str
    message: str
    section: Optional[str] = None
    target_entity: Optional[str] = None
    suggestion: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "severity": self.severity.value,
            "code": self.code,
            "message": self.message,
            "section": self.section,
            "target_entity": self.target_entity,
            "suggestion": self.suggestion
        }


@dataclass
class QualityScorecard:
    document_title: str
    category: DocumentCategory
    file_format: str
    factual_reliability: float = 100.0
    source_integrity: float = 100.0
    citation_accuracy: float = 100.0
    technical_correctness: float = 100.0
    mathematical_accuracy: float = 100.0
    structural_completeness: float = 100.0
    formatting_quality: float = 100.0
    numerical_consistency: float = 100.0
    overall_score: float = 100.0
    status: QAStatus = QAStatus.DRAFT
    issues: List[ValidationIssue] = field(default_factory=list)
    claims: List[Claim] = field(default_factory=list)
    sources: List[SourceEvidence] = field(default_factory=list)
    summary: str = ""
    file_path: Optional[str] = None
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())
    retries_used: int = 0

    def compute_overall_score(self) -> float:
        """Computes weighted composite score across all validation dimensions via Rust."""
        from core.rust_bridge import compute_qa_overall_score

        self.overall_score = compute_qa_overall_score(
            self.factual_reliability,
            self.source_integrity,
            self.citation_accuracy,
            self.technical_correctness,
            self.mathematical_accuracy,
            self.structural_completeness,
            self.formatting_quality,
            self.numerical_consistency,
        )
        return self.overall_score

    def determine_status(self, min_passing_score: float = 75.0) -> QAStatus:
        """Enforces hard validation gates via Rust."""
        from core.rust_bridge import determine_qa_status

        sevs = [i.severity.value for i in self.issues]
        self.status = QAStatus(determine_qa_status(sevs, self.overall_score, min_passing_score))
        return self.status

    def can_deliver_as_validated(self) -> bool:
        """Returns True only if no critical or high severity blocking issues remain."""
        return self.status == QAStatus.VALIDATED

    def to_markdown(self) -> str:
        """Formats the scorecard into a publication-grade markdown summary via Rust."""
        from core.rust_bridge import format_scorecard_markdown

        issue_tuples = [
            (i.severity.value, i.code, i.section, i.message, i.suggestion)
            for i in self.issues
        ]
        return format_scorecard_markdown(
            self.document_title,
            self.file_format,
            self.category.value,
            self.status.value,
            self.overall_score,
            self.factual_reliability,
            self.source_integrity,
            self.citation_accuracy,
            self.technical_correctness,
            self.mathematical_accuracy,
            self.structural_completeness,
            self.formatting_quality,
            self.numerical_consistency,
            issue_tuples,
            self.summary,
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "document_title": self.document_title,
            "category": self.category.value,
            "file_format": self.file_format,
            "factual_reliability": self.factual_reliability,
            "source_integrity": self.source_integrity,
            "citation_accuracy": self.citation_accuracy,
            "technical_correctness": self.technical_correctness,
            "mathematical_accuracy": self.mathematical_accuracy,
            "structural_completeness": self.structural_completeness,
            "formatting_quality": self.formatting_quality,
            "numerical_consistency": self.numerical_consistency,
            "overall_score": self.overall_score,
            "status": self.status.value,
            "issues": [i.to_dict() for i in self.issues],
            "claims_count": len(self.claims),
            "sources_count": len(self.sources),
            "summary": self.summary,
            "file_path": self.file_path,
            "timestamp": self.timestamp,
            "retries_used": self.retries_used
        }
