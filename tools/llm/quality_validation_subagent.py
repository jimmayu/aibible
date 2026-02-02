#!/usr/bin/env python3
"""
Quality Validation Subagent for MABT Project
Uses gpt-oss-120b for fast quality validation and theological consistency checks
"""

import json
from typing import Dict, List, Tuple, Any, Optional
from dataclasses import dataclass
from enum import Enum

from tools.glossary.technical_glossary import TechnicalGlossary


class QualityIssue(Enum):
    """Types of quality issues"""

    GLOSSARY_VIOLATION = "glossary_violation"
    THEOLOGICAL_IMBALANCE = "theological_imbalance"
    GENDER_LANGUAGE = "gender_language"
    FORMATTING_ERROR = "formatting_error"
    CONSISTENCY_ISSUE = "consistency_issue"
    LITERAL_RENDERING = "literal_rendering"
    INTERPRETIVE_ASSUMPTION = "interpretive_assumption"


@dataclass
class QualityCheckResult:
    """Result of quality validation"""

    overall_score: float
    issues: List[Dict[str, Any]]
    theological_consistency: float
    glossary_adherence: float
    formatting_compliance: float
    recommendations: List[str]


class QualityValidationSubagent:
    """Fast quality validation using gpt-oss-120b model"""

    def __init__(self):
        self.glossary = TechnicalGlossary()
        self.quality_thresholds = {
            "excellent": 0.9,
            "good": 0.8,
            "acceptable": 0.7,
            "needs_revision": 0.6,
        }

        # This would be the actual LLM client for fast validation
        # self.client = OpenAI(
        #     base_url="https://openrouter.ai/api/v1",
        #     api_key=os.getenv("OPENROUTER_API_KEY")
        # )

    def validate_translation_quality(
        self,
        original_text: str,
        translated_text: str,
        book: str,
        chapter: int,
        verse: int,
        footnotes: List[str] = None,
        italics: List[str] = None,
    ) -> QualityCheckResult:
        """Validate translation quality using fast LLM analysis"""

        if footnotes is None:
            footnotes = []
        if italics is None:
            italics = []

        # Build validation prompt
        validation_prompt = self._build_validation_prompt(
            original_text, translated_text, book, chapter, verse, footnotes, italics
        )

        # Execute fast quality check (mock implementation for now)
        result = self._execute_quality_check(validation_prompt)

        return result

    def _build_validation_prompt(
        self,
        original: str,
        translated: str,
        book: str,
        chapter: int,
        verse: int,
        footnotes: List[str],
        italics: List[str],
    ) -> str:
        """Build validation prompt for LLM"""

        prompt = f"""
QUALITY VALIDATION: {book} {chapter}:{verse}

ORIGINAL TEXT: {original}
TRANSLATED TEXT: {translated}

FOOTNOTES ({len(footnotes)}):
{chr(10).join(f"  {i + 1}. {note}" for i, note in enumerate(footnotes))}

ITALICIZED WORDS ({len(italics)}):
{chr(10).join(f"  - {word}" for word in italics)}

VALIDATION CRITERIA:
1. GLOSSARY ADHERENCE: Check if key terms follow the technical glossary
2. THEOLOGICAL CONSISTENCY: Ensure Reformed perspective doesn't override literal meaning
3. FORMATTING COMPLIANCE: Verify italics, footnotes, and verse structure
4. LITERAL FIDELITY: Assess word-for-word accuracy vs. dynamic equivalents
5. GENDER LANGUAGE: Check for gender-accurate renderings
6. TRANSPARENCY: Ensure ambiguous passages show alternatives

Please provide a quality assessment with:
1. Overall quality score (0.0-1.0)
2. Specific issues found (type, description, severity)
3. Theological consistency rating (0.0-1.0)
4. Glossary adherence rating (0.0-1.0)
5. Formatting compliance rating (0.0-1.0)
6. Specific recommendations for improvement

Focus on the TRANSLATION_SPEC.md requirements for essentially literal translation.
"""

        return prompt.strip()

    def _execute_quality_check(self, prompt: str) -> QualityCheckResult:
        """Execute quality check using fast LLM (mock implementation)"""

        # Mock analysis - in production, this would use gpt-oss-120b for fast validation
        issues = []
        overall_score = 0.85

        # Check glossary adherence
        glossary_score = self._check_glossary_adherence(prompt)
        if glossary_score < 0.8:
            issues.append(
                {
                    "type": QualityIssue.GLOSSARY_VIOLATION.value,
                    "description": "Potential glossary violations detected",
                    "severity": "medium",
                    "details": "Some key terms may not follow established glossary",
                }
            )

        # Check theological balance
        theological_score = self._check_theological_balance(prompt)
        if theological_score < 0.8:
            issues.append(
                {
                    "type": QualityIssue.THEOLOGICAL_IMBALANCE.value,
                    "description": "Theological perspective may override literal meaning",
                    "severity": "high",
                    "details": "Reformed perspective should inform, not override, grammatical-historical exegesis",
                }
            )

        # Check formatting
        formatting_score = self._check_formatting_compliance(prompt)
        if formatting_score < 0.8:
            issues.append(
                {
                    "type": QualityIssue.FORMATTING_ERROR.value,
                    "description": "Formatting issues detected",
                    "severity": "low",
                    "details": "Check italics, footnotes, and verse structure",
                }
            )

        # Generate recommendations
        recommendations = self._generate_recommendations(
            issues, glossary_score, theological_score, formatting_score
        )

        return QualityCheckResult(
            overall_score=overall_score,
            issues=issues,
            theological_consistency=theological_score,
            glossary_adherence=glossary_score,
            formatting_compliance=formatting_score,
            recommendations=recommendations,
        )

    def _check_glossary_adherence(self, prompt: str) -> float:
        """Check glossary adherence (mock implementation)"""

        # In production, this would use the fast LLM to analyze the text
        key_terms = ["δικαιοσύνη", "πίστις", "χάρις", "κύριος", "Χριστός"]
        found_terms = [term for term in key_terms if term in prompt]

        adherence = len(found_terms) / len(key_terms) if key_terms else 1.0
        return adherence

    def _check_theological_balance(self, prompt: str) -> float:
        """Check theological balance (mock implementation)"""

        # Check for potential theological overrides
        theological_keywords = ["election", "predestination", "sovereignty", "grace"]
        balance_indicators = ["grammatical", "historical", "context", "literal"]

        theological_weight = sum(
            1 for kw in theological_keywords if kw in prompt.lower()
        )
        balance_weight = sum(1 for bi in balance_indicators if bi in prompt.lower())

        # Balance score: more balance indicators is better
        if theological_weight == 0:
            return 1.0

        balance_score = min(balance_weight / theological_weight, 1.0)
        return balance_score

    def _check_formatting_compliance(self, prompt: str) -> float:
        """Check formatting compliance (mock implementation)"""

        # Check for proper footnote and italics structure
        has_footnotes = "footnote" in prompt.lower()
        has_italics = "italic" in prompt.lower()

        # This would be more sophisticated in production
        compliance_score = 0.9  # Mock high compliance
        return compliance_score

    def _generate_recommendations(
        self,
        issues: List[Dict],
        glossary_score: float,
        theological_score: float,
        formatting_score: float,
    ) -> List[str]:
        """Generate improvement recommendations"""

        recommendations = []

        if glossary_score < 0.8:
            recommendations.append(
                "Review key terms against technical glossary for consistency"
            )

        if theological_score < 0.8:
            recommendations.append(
                "Ensure grammatical-historical exegesis takes priority over theological interpretation"
            )

        if formatting_score < 0.8:
            recommendations.append(
                "Check italicization of supplied words and footnote formatting"
            )

        if not issues:
            recommendations.append("Translation appears to meet quality standards")

        return recommendations

    def batch_validate(
        self, translations: List[Dict[str, Any]]
    ) -> List[QualityCheckResult]:
        """Batch validate multiple translations for efficiency"""

        results = []
        for translation in translations:
            try:
                result = self.validate_translation_quality(
                    original_text=translation["original"],
                    translated_text=translation["translated"],
                    book=translation["book"],
                    chapter=translation["chapter"],
                    verse=translation["verse"],
                    footnotes=translation.get("footnotes", []),
                    italics=translation.get("italics", []),
                )
                results.append(result)
            except Exception as e:
                print(
                    f"Error validating {translation['book']} {translation['chapter']}:{translation['verse']}: {e}"
                )
                # Add error result
                error_result = QualityCheckResult(
                    overall_score=0.0,
                    issues=[
                        {
                            "type": "validation_error",
                            "description": f"Validation failed: {str(e)}",
                            "severity": "high",
                            "details": "Quality check could not be completed",
                        }
                    ],
                    theological_consistency=0.0,
                    glossary_adherence=0.0,
                    formatting_compliance=0.0,
                    recommendations=["Manual review required"],
                )
                results.append(error_result)

        return results

    def generate_quality_report(
        self, results: List[QualityCheckResult], book_name: str
    ) -> Dict[str, Any]:
        """Generate comprehensive quality report for a book"""

        if not results:
            return {"error": "No validation results provided"}

        # Calculate aggregate statistics
        total_verses = len(results)
        average_quality = sum(r.overall_score for r in results) / total_verses
        average_theological = (
            sum(r.theological_consistency for r in results) / total_verses
        )
        average_glossary = sum(r.glossary_adherence for r in results) / total_verses
        average_formatting = (
            sum(r.formatting_compliance for r in results) / total_verses
        )

        # Count issues by type
        issue_counts = {}
        for result in results:
            for issue in result.issues:
                issue_type = issue["type"]
                issue_counts[issue_type] = issue_counts.get(issue_type, 0) + 1

        # Identify verses needing attention
        problematic_verses = [
            {
                "reference": f"{result.book} {result.chapter}:{result.verse}",
                "quality_score": result.overall_score,
                "issues": len(result.issues),
            }
            for result in results
            if result.overall_score < self.quality_thresholds["acceptable"]
        ]

        return {
            "book_name": book_name,
            "total_verses": total_verses,
            "quality_statistics": {
                "overall_average": average_quality,
                "theological_consistency": average_theological,
                "glossary_adherence": average_glossary,
                "formatting_compliance": average_formatting,
            },
            "issue_distribution": issue_counts,
            "problematic_verses": problematic_verses,
            "quality_grade": self._determine_quality_grade(average_quality),
            "recommendations": self._generate_book_recommendations(
                average_quality, average_theological, average_glossary, issue_counts
            ),
        }

    def _determine_quality_grade(self, average_score: float) -> str:
        """Determine overall quality grade"""

        if average_score >= self.quality_thresholds["excellent"]:
            return "Excellent"
        elif average_score >= self.quality_thresholds["good"]:
            return "Good"
        elif average_score >= self.quality_thresholds["acceptable"]:
            return "Acceptable"
        else:
            return "Needs Revision"

    def _generate_book_recommendations(
        self,
        quality_score: float,
        theological_score: float,
        glossary_score: float,
        issue_counts: Dict[str, int],
    ) -> List[str]:
        """Generate book-level recommendations"""

        recommendations = []

        if quality_score < self.quality_thresholds["good"]:
            recommendations.append("Consider overall review of translation quality")

        if theological_score < self.quality_thresholds["good"]:
            recommendations.append(
                "Review theological balance and prioritization of grammatical-historical exegesis"
            )

        if glossary_score < self.quality_thresholds["good"]:
            recommendations.append("Strengthen glossary adherence throughout the book")

        if issue_counts.get("theological_imbalance", 0) > 3:
            recommendations.append(
                "Multiple theological imbalance issues detected - systematic review needed"
            )

        if not recommendations:
            recommendations.append("Book meets quality standards")

        return recommendations


# Test function
def test_quality_validation():
    """Test the quality validation subagent"""

    print("Testing MABT Quality Validation Subagent")
    print("=" * 50)

    # Initialize subagent
    validator = QualityValidationSubagent()

    # Test translation data
    test_translations = [
        {
            "book": "Ephesians",
            "chapter": 1,
            "verse": 1,
            "original": "Παῦλος ἀπόστολος Χριστοῦ Ἰησοῦ διὰ θεληματος θεοῦ",
            "translated": "Paul an apostle of Christ Jesus through the will of God",
            "footnotes": ["The Greek word for apostle is *apostolos*"],
            "italics": ["the"],
        },
        {
            "book": "Ephesians",
            "chapter": 1,
            "verse": 2,
            "original": "χάρις ὑμῖν καὶ εἰρὴν παρὰ θεοῦ πατρὸς ἡμῶν καὶ κυρίου Ἰησοῦ Χριστοῦ",
            "translated": "Grace to you and peace from God our Father and the Lord Jesus Christ",
            "footnotes": [],
            "italics": [],
        },
    ]

    # Validate individual translations
    print("Validating individual translations...")
    for i, translation in enumerate(test_translations, 1):
        print(
            f"\nTranslation {i}: {translation['book']} {translation['chapter']}:{translation['verse']}"
        )

        result = validator.validate_translation_quality(
            original_text=translation["original"],
            translated_text=translation["translated"],
            book=translation["book"],
            chapter=translation["chapter"],
            verse=translation["verse"],
            footnotes=translation["footnotes"],
            italics=translation["italics"],
        )

        print(f"Overall Quality: {result.overall_score:.2f}")
        print(f"Theological Consistency: {result.theological_consistency:.2f}")
        print(f"Glossary Adherence: {result.glossary_adherence:.2f}")
        print(f"Issues: {len(result.issues)}")
        print(f"Recommendations: {len(result.recommendations)}")

    # Batch validation
    print("\nPerforming batch validation...")
    batch_results = validator.batch_validate(test_translations)

    # Generate quality report
    print("\nGenerating quality report...")
    report = validator.generate_quality_report(batch_results, "Ephesians")

    print(f"Book: {report['book_name']}")
    print(f"Total Verses: {report['total_verses']}")
    print(f"Overall Average: {report['quality_statistics']['overall_average']:.2f}")
    print(f"Quality Grade: {report['quality_grade']}")
    print(f"Issue Distribution: {report['issue_distribution']}")
    print(f"Recommendations: {report['recommendations']}")

    return True


if __name__ == "__main__":
    test_quality_validation()
