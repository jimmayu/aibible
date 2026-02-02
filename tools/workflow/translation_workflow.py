#!/usr/bin/env python3
"""
Translation Workflow Framework for MABT Project
Implements the translation workflow described in TRANSLATION_SPEC.md
"""

import json
import re
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass
from enum import Enum

from tools.glossary.technical_glossary import TechnicalGlossary
from tools.unified_parser import UnifiedParser


class TranslationStatus(Enum):
    """Translation status enumeration"""

    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    REVIEWED = "reviewed"
    REJECTED = "rejected"


class QualityLevel(Enum):
    """Quality level enumeration"""

    DRAFT = "draft"
    GOOD = "good"
    EXCELLENT = "excellent"


@dataclass
class TranslationResult:
    """Represents a translation result with metadata"""

    book: str
    chapter: int
    verse: int
    original_text: str
    translated_text: str
    footnotes: List[str]
    italicized_words: List[str]
    quality_score: float
    quality_level: QualityLevel
    rationale: str
    status: TranslationStatus


@dataclass
class BookTranslation:
    """Represents a complete book translation"""

    book_name: str
    testament: str
    total_verses: int
    translated_verses: List[TranslationResult]
    overall_quality: float
    review_notes: List[str]
    status: TranslationStatus


class TranslationWorkflow:
    """Main translation workflow class implementing TRANSLATION_SPEC.md rules"""

    def __init__(self, source_paths: Dict[str, str]):
        self.parser = UnifiedParser(
            hebrew_path=source_paths["hebrew"], greek_path=source_paths["greek"]
        )
        self.glossary = TechnicalGlossary()
        self.translation_history: List[BookTranslation] = []
        self.current_book: Optional[BookTranslation] = None

        # Initialize the parser
        self.parser.parse_all_texts()

    def translate_verse(
        self, testament: str, book: str, chapter: int, verse: int
    ) -> TranslationResult:
        """Translate a single verse according to TRANSLATION_SPEC.md rules"""

        # Get the original verse
        original_verse = self.parser.get_verse(testament, book, chapter, verse)
        if not original_verse:
            raise ValueError(f"Verse not found: {book} {chapter}:{verse}")

        # Apply translation rules
        translated_text = self._apply_translation_rules(original_verse)
        footnotes = self._generate_footnotes(original_verse, translated_text)
        italicized_words = self._identify_italics(original_verse, translated_text)

        # Calculate quality score
        quality_score = self._assess_quality(original_verse, translated_text)
        quality_level = self._determine_quality_level(quality_score)

        # Generate rationale
        rationale = self._generate_rationale(original_verse, translated_text)

        return TranslationResult(
            book=book,
            chapter=chapter,
            verse=verse,
            original_text=original_verse.text,
            translated_text=translated_text,
            footnotes=footnotes,
            italicized_words=italicized_words,
            quality_score=quality_score,
            quality_level=quality_level,
            rationale=rationale,
            status=TranslationStatus.COMPLETED,
        )

    def translate_book(self, testament: str, book_name: str) -> BookTranslation:
        """Translate an entire book according to TRANSLATION_SPEC.md rules"""

        print(f"Starting translation of {book_name}...")

        # Get all verses for the book
        all_verses = self.parser.get_book_verses(testament, book_name)
        if not all_verses:
            raise ValueError(f"No verses found for {book_name}")

        # Initialize book translation
        book_translation = BookTranslation(
            book_name=book_name,
            testament=testament,
            total_verses=len(all_verses),
            translated_verses=[],
            overall_quality=0.0,
            review_notes=[],
            status=TranslationStatus.IN_PROGRESS,
        )

        # Translate each verse
        verse_count = 0
        for verse in all_verses:
            try:
                translation_result = self.translate_verse(
                    testament, book_name, verse.chapter, verse.verse
                )
                book_translation.translated_verses.append(translation_result)
                verse_count += 1

                # Progress indicator
                if verse_count % 10 == 0 or verse_count == len(all_verses):
                    print(f"  Translated {verse_count}/{len(all_verses)} verses")

            except Exception as e:
                print(
                    f"Error translating {book_name} {verse.chapter}:{verse.verse}: {e}"
                )
                # Add error placeholder
                error_result = TranslationResult(
                    book=book_name,
                    chapter=verse.chapter,
                    verse=verse.verse,
                    original_text=verse.text,
                    translated_text="[TRANSLATION ERROR]",
                    footnotes=[f"Translation failed: {str(e)}"],
                    italicized_words=[],
                    quality_score=0.0,
                    quality_level=QualityLevel.DRAFT,
                    rationale=f"Translation failed: {str(e)}",
                    status=TranslationStatus.REJECTED,
                )
                book_translation.translated_verses.append(error_result)

        # Calculate overall quality
        if book_translation.translated_verses:
            valid_verses = [
                v for v in book_translation.translated_verses if v.quality_score > 0
            ]
            if valid_verses:
                book_translation.overall_quality = sum(
                    v.quality_score for v in valid_verses
                ) / len(valid_verses)

        # Update status
        book_translation.status = TranslationStatus.COMPLETED
        self.current_book = book_translation
        self.translation_history.append(book_translation)

        print(f"Completed translation of {book_name} with {len(all_verses)} verses")
        print(f"Overall quality score: {book_translation.overall_quality:.2f}")

        return book_translation

    def _apply_translation_rules(self, verse) -> str:
        """Apply translation rules from TRANSLATION_SPEC.md"""

        # Start with the original text (this will be enhanced in the actual LLM integration)
        translated = verse.text

        # Apply glossary rules (simplified version)
        # In full implementation, this would use the actual LLM with glossary integration
        translated = self._apply_glossary_rules(verse.text)

        # Handle YHWH rendering (for Hebrew texts)
        if hasattr(verse, "book") and "Genesis" in verse.book:  # Simplified check
            # This would be more sophisticated in real implementation
            pass

        return translated

    def _apply_glossary_rules(self, text: str) -> str:
        """Apply glossary rules for consistent terminology"""

        # This is a simplified version - in full implementation, this would
        # integrate with the LLM to ensure glossary adherence

        # Example: Replace common Greek terms with glossary equivalents
        replacements = {
            "δικαιοσύνη": "righteousness",
            "πίστις": "faith",
            "χάρις": "grace",
            "ἀγάπη": "love",
            "κύριος": "Lord",
            "Χριστός": "Christ",
        }

        for greek_term, english_equiv in replacements.items():
            if greek_term in text:
                text = text.replace(greek_term, english_equiv)

        return text

    def _generate_footnotes(self, verse, translated_text: str) -> List[str]:
        """Generate footnotes according to TRANSLATION_SPEC.md rules"""

        footnotes = []

        # Add textual variant footnotes
        if hasattr(verse, "raw_xml"):
            # Check for potential textual variants (simplified)
            if "variant" in verse.raw_xml.lower():
                footnotes.append("Some manuscripts read differently")

        # Add transliteration footnotes for key terms
        key_terms = ["δικαιοσύνη", "πίστις", "χάρις"]
        for term in key_terms:
            if term in verse.text:
                entry = self.glossary.get_greek_entry(term)
                if entry:
                    footnotes.append(
                        f"The Greek word here is *{term}, often translated '{entry['english']}'"
                    )

        return footnotes

    def _identify_italics(self, verse, translated_text: str) -> List[str]:
        """Identify words that should be italicized (not in original text)"""

        # This is simplified - in full implementation, this would compare
        # the original text with the translated text to identify supplied words

        italics = []

        # Common supplied words (these would be identified during translation)
        supplied_words = ["and", "the", "but", "because", "which", "that", "who"]

        for word in supplied_words:
            if word in translated_text.lower():
                italics.append(word)

        return italics

    def _assess_quality(self, verse, translated_text: str) -> float:
        """Assess translation quality (0.0 to 1.0)"""

        # This is a simplified quality assessment
        # In full implementation, this would use multiple criteria

        score = 1.0

        # Check glossary adherence
        if not self._check_glossary_adherence(verse.text, translated_text):
            score -= 0.1

        # Check for excessive supplied words
        italics_count = len(self._identify_italics(verse, translated_text))
        if italics_count > 3:  # More than 3 supplied words per verse
            score -= 0.05

        # Check for completeness
        if len(translated_text) < len(verse.text) * 0.8:
            score -= 0.1

        return max(0.0, min(1.0, score))

    def _check_glossary_adherence(self, original: str, translated: str) -> bool:
        """Check if translation adheres to glossary rules"""

        # This is simplified - would check specific term mappings
        return True

    def _determine_quality_level(self, score: float) -> QualityLevel:
        """Determine quality level from score"""

        if score >= 0.9:
            return QualityLevel.EXCELLENT
        elif score >= 0.8:
            return QualityLevel.GOOD
        else:
            return QualityLevel.DRAFT

    def _generate_rationale(self, verse, translated_text: str) -> str:
        """Generate translation rationale"""

        rationale = f"Translated {verse.book} {verse.chapter}:{verse.verse} "
        rationale += f"from {'Greek' if hasattr(verse, 'book_code') else 'Hebrew'}. "
        rationale += f"Original text: {verse.text[:50]}..."

        return rationale

    def export_translation(
        self, book_translation: BookTranslation, format_type: str = "json"
    ) -> str:
        """Export translation in specified format"""

        if format_type == "json":
            return json.dumps(
                {
                    "book_name": book_translation.book_name,
                    "testament": book_translation.testament,
                    "total_verses": book_translation.total_verses,
                    "overall_quality": book_translation.overall_quality,
                    "verses": [
                        {
                            "chapter": v.chapter,
                            "verse": v.verse,
                            "original": v.original_text,
                            "translated": v.translated_text,
                            "footnotes": v.footnotes,
                            "quality": v.quality_score,
                            "rationale": v.rationale,
                        }
                        for v in book_translation.translated_verses
                    ],
                },
                indent=2,
            )

        elif format_type == "markdown":
            md_content = f"# {book_translation.book_name}\n\n"
            md_content += f"**Testament:** {book_translation.testament}\n"
            md_content += f"**Total Verses:** {book_translation.total_verses}\n"
            md_content += (
                f"**Overall Quality:** {book_translation.overall_quality:.2f}\n\n"
            )

            for v in book_translation.translated_verses:
                md_content += f"## {v.chapter}:{v.verse}\n\n"
                md_content += f"**Original:** {v.original_text}\n\n"
                md_content += f"**Translation:** {v.translated_text}\n\n"

                if v.footnotes:
                    md_content += "**Footnotes:**\n"
                    for i, footnote in enumerate(v.footnotes, 1):
                        md_content += f"{i}. {footnote}\n"
                    md_content += "\n"

                md_content += f"**Quality:** {v.quality_score:.2f}\n\n"
                md_content += f"**Rationale:** {v.rationale}\n\n"
                md_content += "---\n\n"

            return md_content

        else:
            raise ValueError(f"Unsupported format: {format_type}")


def test_translation_workflow():
    """Test the translation workflow with Ephesians"""

    print("Testing MABT Translation Workflow")
    print("=" * 50)

    # Initialize workflow
    source_paths = {
        "hebrew": "tanach/Books",
        "greek": "source-texts/byzantine-majority-text/tei-xml-unicode/no-accidents",
    }

    workflow = TranslationWorkflow(source_paths)

    # Test with Ephesians 1:1
    print("Testing Ephesians 1:1 translation...")

    try:
        result = workflow.translate_verse("nt", "Ephesians", 1, 1)
        print(f"✓ Ephesians 1:1 translated successfully")
        print(f"  Original: {result.original_text}")
        print(f"  Translation: {result.translated_text}")
        print(f"  Quality: {result.quality_score:.2f}")
        print(f"  Footnotes: {len(result.footnotes)}")

        return True

    except Exception as e:
        print(f"✗ Translation test failed: {e}")
        return False


if __name__ == "__main__":
    test_translation_workflow()
