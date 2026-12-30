"""
core/document_qa/qa_engine.py — Autonomous Quality Assurance, Scorecard & Self-Correction Engine for J.A.R.V.I.S.
"""

import json
from pathlib import Path
from typing import List, Dict, Any, Optional
from datetime import datetime

from core.document_qa.models import (
    DocumentCategory, QAStatus, IssueSeverity, ValidationIssue,
    QualityScorecard, Claim, SourceEvidence
)
from core.document_qa.config import get_qa_config
from core.document_qa.evidence_registry import EvidenceRegistry
from core.rust_bridge import (
    ClaimVerifier, MathValidator, CitationEngine,
    compute_qa_dimension_score, build_qa_verdict_summary, build_correction_directives,
)
from core.document_qa.post_render_inspectors import (
    DocxQualityInspector, PdfQualityInspector, XlsxQualityInspector,
    PptxQualityInspector, HtmlQualityInspector, MarkdownQualityInspector
)


class DocumentQAEngine:
    """
    Independent Quality Assurance and Verification Arbiter.
    Conducts multi-dimensional evaluations, computes scorecards, enforces hard validation gates,
    and formulates targeted correction directives.
    """

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        self.config = config or get_qa_config()
        self.evidence_registry = EvidenceRegistry()
        self.claim_verifier = ClaimVerifier(self.evidence_registry)
        self.math_validator = MathValidator()
        self.citation_engine = CitationEngine(self.config.get("default_citation_style", "APA7"))

    def audit_document(
        self,
        title: str,
        category: DocumentCategory,
        file_format: str,
        content: str,
        sections: Optional[List[Dict[str, Any]]] = None,
        tables: Optional[List[List[Any]]] = None,
        file_path: Optional[Path] = None,
        min_passing_score: Optional[float] = None
    ) -> QualityScorecard:
        """Runs the full multi-dimensional QA inspection suite."""
        min_pass = min_passing_score or self.config.get("min_passing_score", 75.0)
        scorecard = QualityScorecard(
            document_title=title,
            category=category,
            file_format=file_format.lower().lstrip("."),
            file_path=str(file_path) if file_path else None
        )

        all_issues: List[ValidationIssue] = []

        # 1. Source & Evidence Integrity
        source_issues = self.evidence_registry.audit_sources()
        all_issues.extend(source_issues)
        scorecard.source_integrity = compute_qa_dimension_score([i.severity.value for i in source_issues], 25, 15, 5)

        # 2. Claim-Level Fact Verification
        self.claim_verifier.extract_and_classify_claims(content)
        claim_issues = self.claim_verifier.audit_claims()
        all_issues.extend(claim_issues)
        scorecard.factual_reliability = compute_qa_dimension_score([i.severity.value for i in claim_issues], 25, 12, 4)
        scorecard.claims = self.claim_verifier.claims

        # 3. Mathematical & Computational Validation
        math_issues = self.math_validator.validate_arithmetic_statements(content)
        if tables:
            math_issues.extend(self.math_validator.validate_table_totals(tables))
        all_issues.extend(math_issues)
        scorecard.mathematical_accuracy = compute_qa_dimension_score([i.severity.value for i in math_issues], 30, 15, 5)

        # 4. Citation & Bibliography Verification
        cat_profile = self.config.get("category_profiles", {}).get(category.value, {})
        if cat_profile.get("require_citations", False) or "references" in content.lower():
            cit_issues, _ = self.citation_engine.audit_document_citations(content)
            all_issues.extend(cit_issues)
            scorecard.citation_accuracy = compute_qa_dimension_score([i.severity.value for i in cit_issues], 25, 15, 6)
        else:
            scorecard.citation_accuracy = 100.0

        # 5. Post-Rendering Inspection on Disk
        format_issues: List[ValidationIssue] = []
        if file_path and file_path.exists():
            ext = file_path.suffix.lower()
            if ext == ".docx":
                format_issues = DocxQualityInspector.inspect(file_path)
            elif ext == ".pdf":
                format_issues = PdfQualityInspector.inspect(file_path)
            elif ext == ".xlsx":
                format_issues = XlsxQualityInspector.inspect(file_path)
            elif ext == ".pptx":
                max_w = cat_profile.get("max_words_per_slide", 110)
                format_issues = PptxQualityInspector.inspect(file_path, max_words_per_slide=max_w)
            elif ext in (".html", ".htm"):
                format_issues = HtmlQualityInspector.inspect(file_path)
            elif ext in (".md", ".txt"):
                format_issues = MarkdownQualityInspector.inspect(file_path)

        all_issues.extend(format_issues)
        scorecard.formatting_quality = compute_qa_dimension_score([i.severity.value for i in format_issues], 25, 12, 4)

        # Structural completeness
        sec_count = len(sections) if sections else (content.count("\n# ") + content.count("\n## ") + 1)
        if sec_count < 2 and len(content) > 300:
            all_issues.append(ValidationIssue(
                severity=IssueSeverity.MEDIUM,
                code="POOR_SECTION_HIERARCHY",
                message=f"Document lacks sufficient section demarcation ({sec_count} section detected).",
                suggestion="Divide content into clear thematic sections with descriptive headings."
            ))
            scorecard.structural_completeness = 70.0
        else:
            scorecard.structural_completeness = 100.0

        # Populate scorecard
        scorecard.issues = all_issues
        scorecard.compute_overall_score()
        scorecard.determine_status(min_pass)

        # Build summary
        crit_count = sum(1 for i in all_issues if i.severity == IssueSeverity.CRITICAL)
        high_count = sum(1 for i in all_issues if i.severity == IssueSeverity.HIGH)
        scorecard.summary = build_qa_verdict_summary(
            len(scorecard.claims), category.value, scorecard.status.value, crit_count, high_count, scorecard.overall_score, min_pass
        )

        self._save_audit_log(scorecard)
        return scorecard

    def generate_correction_instructions(self, scorecard: QualityScorecard) -> List[str]:
        """Formulates targeted correction directives via Rust."""
        return build_correction_directives(
            [(i.severity.value, i.code, i.section, i.message, i.suggestion) for i in scorecard.issues]
        )

    def _save_audit_log(self, scorecard: QualityScorecard):
        """Persists audit scorecard to disk."""
        if not self.config.get("log_audit_trail", True):
            return
        try:
            import sys
            base_root = Path(sys.executable).parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent.parent.parent
            log_dir = base_root / self.config.get("audit_log_dir", "memory/document_qa_logs")
            log_dir.mkdir(parents=True, exist_ok=True)
            slug = "".join(c if c.isalnum() else "_" for c in scorecard.document_title[:24]).strip("_")
            ts = datetime.now().strftime("%Y%m%d_%H%M%S")
            log_file = log_dir / f"qa_audit_{slug}_{ts}.json"
            log_file.write_text(json.dumps(scorecard.to_dict(), indent=2), encoding="utf-8")
        except Exception:
            pass
