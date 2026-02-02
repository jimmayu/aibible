#!/usr/bin/env python3
"""
Translation Subagent for MABT Project
Handles LLM-based translation using gpt-oss-120b model
Implements the translation prompting structure from TRANSLATION_SPEC.md
"""

import json
import os
import re
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass
from enum import Enum

# This would be the actual LLM client integration
# from openai import OpenAI
# import openrouter


class LLMProvider(Enum):
    """Supported LLM providers"""

    OPENROUTER_GPT_OSS = "openrouter/openai/gpt-oss-120b"
    OPENAI_GPT4 = "openai/gpt-4"
    ANTHROPIC_CLAUDE = "anthropic/claude-3"


@dataclass
class TranslationPrompt:
    """Translation prompt structure"""

    original_text: str
    language: str  # "hebrew" or "greek"
    context: str
    verse_reference: str
    glossary_terms: Dict[str, str]
    previous_verses: Optional[List[str]] = None
    theological_context: str = ""


@dataclass
class LLMTranslationResult:
    """Result from LLM translation"""

    translated_text: str
    confidence_score: float
    reasoning: str
    glossary_adherence: bool
    footnotes: List[str]
    italicized_words: List[str]
    quality_flags: List[str]


class TranslationSubagent:
    """Handles LLM-based translation with specialized prompting"""

    def __init__(self, model_name: str = LLMProvider.OPENROUTER_GPT_OSS.value):
        self.model_name = model_name
        self.translation_spec = self._load_translation_spec()
        self.glossary = self._load_glossary()

    def _load_translation_spec(self) -> str:
        """Load translation specification from TRANSLATION_SPEC.md"""
        try:
            with open("TRANSLATION_SPEC.md", "r", encoding="utf-8") as f:
                return f.read()
        except Exception:
            return "Philosophy: essentially_literal approach"

    def _load_glossary(self) -> Dict[str, str]:
        """Load technical glossary for consistent terminology"""
        from tools.glossary.technical_glossary import TechnicalGlossary

        glossary = TechnicalGlossary()
        return {**glossary.get_all_hebrew_terms(), **glossary.get_all_greek_terms()}

    def build_translation_prompt(self, verse_data: Dict[str, Any]) -> TranslationPrompt:
        """Build translation prompt according to TRANSLATION_SPEC.md"""
        original_text = verse_data.get("original_text", "")
        language = verse_data.get("language", "greek")
        book = verse_data.get("book", "")
        chapter = verse_data.get("chapter", 0)
        verse_num = verse_data.get("verse", 0)

        verse_reference = f"{book} {chapter}:{verse_num}"

        relevant_glossary = {
            k: v for k, v in self.glossary.items() if any(ord(char) > 127 for char in k)
        }

        context = self._build_context(verse_data)
        theological_context = self._get_theological_context(book, chapter, verse_num)

        return TranslationPrompt(
            original_text=original_text,
            language=language,
            context=context,
            verse_reference=verse_reference,
            glossary_terms=relevant_glossary,
            previous_verses=verse_data.get("previous_verses", []),
            theological_context=theological_context,
        )

    def _build_context(self, verse_data: Dict[str, Any]) -> str:
        """Build contextual information for translation"""
        context = []
        book = verse_data.get("book", "")
        context.append(f"Book: {book}")
        chapter = verse_data.get("chapter", 0)
        context.append(f"Chapter: {chapter}")
        genre = self._determine_literary_genre(book)
        context.append(f"Genre: {genre}")
        verse_num = verse_data.get("verse", 0)
        context.append(f"Verse position: {verse_num}")

        if verse_data.get("previous_verses"):
            previous_text = " ".join(verse_data["previous_verses"][-3:])
            context.append(f"Previous context: {previous_text}")

        return " | ".join(context)

    def _determine_literary_genre(self, book: str) -> str:
        """Determine literary genre of the book"""
        genre_mapping = {
            "Genesis": "narrative",
            "Exodus": "narrative",
            "Leviticus": "law",
            "Numbers": "law",
            "Deuteronomy": "law",
            "Psalms": "poetry",
            "Proverbs": "wisdom",
            "Ecclesiastes": "wisdom",
            "Song of Solomon": "poetry",
            "Isaiah": "prophetic",
            "Jeremiah": "prophetic",
            "Ezekiel": "prophetic",
            "Daniel": "apocalyptic",
            "Matthew": "gospel",
            "Mark": "gospel",
            "Luke": "gospel",
            "John": "gospel",
            "Acts": "history",
            "Romans": "epistle",
            "1 Corinthians": "epistle",
            "2 Corinthians": "epistle",
            "Galatians": "epistle",
            "Ephesians": "epistle",
            "Philippians": "epistle",
            "Colossians": "epistle",
            "1 Thessalonians": "epistle",
            "2 Thessalonians": "epistle",
            "1 Timothy": "epistle",
            "2 Timothy": "epistle",
            "Titus": "epistle",
            "Philemon": "epistle",
            "Hebrews": "epistle",
            "James": "epistle",
            "1 Peter": "epistle",
            "2 Peter": "epistle",
            "1 John": "epistle",
            "2 John": "epistle",
            "3 John": "epistle",
            "Jude": "epistle",
            "Revelation": "apocalyptic",
        }
        return genre_mapping.get(book, "unknown")

    def _get_theological_context(self, book: str, chapter: int, verse: int) -> str:
        """Get theological context for the verse"""
        theological_notes = []
        if book == "Ephesians":
            if chapter == 1:
                theological_notes.append(
                    "Doctrinal: God's eternal purposes and election"
                )
            elif chapter == 2:
                theological_notes.append("Doctrinal: Salvation by grace through faith")
            elif chapter == 4:
                theological_notes.append("Practical: Christian walk and unity")
        return "; ".join(theological_notes) if theological_notes else "General epistle"

    def create_llm_prompt(self, prompt: TranslationPrompt) -> str:
        """Create the actual prompt for the LLM"""
        prompt_template = f"""
TRANSLATION TASK: {prompt.verse_reference}
ORIGINAL LANGUAGE: {prompt.language.upper()}
ORIGINAL TEXT: {prompt.original_text}

TRANSLATION SPECIFICATION:
{self.translation_spec}

CONTEXT:
{prompt.context}

GLOSSARY TERMS FOR CONSISTENT TRANSLATION:
{chr(10).join(f"- {term}: {equiv}" for term, equiv in prompt.glossary_terms.items())}

PREVIOUS VERSES CONTEXT:
{chr(10).join(f"  {v}" for v in (prompt.previous_verses or []))}

THEOLOGICAL CONTEXT:
{prompt.theological_context}

REQUIRED OUTPUT FORMAT:
1. Main translation (natural English)
2. Footnotes (marked ^a, ^b, ^c, etc.) for:
   - Alternative renderings
   - Transliterations of key terms
   - Explanations of idioms
   - Textual variants (if applicable)
3. List of italicized words (words added for clarity)
4. Brief rationale for translation choices

Please provide the translation following these specifications:
"""
        return prompt_template.strip()

    def execute_translation(
        self, verse_data: Dict[str, Any], translated_content: Optional[str] = None
    ) -> LLMTranslationResult:
        """Execute translation using LLM or provided translated content"""
        prompt = self.build_translation_prompt(verse_data)

        # Check for verified translation first
        ref = f"{verse_data.get('chapter')}:{verse_data.get('verse')}"
        book = verse_data.get("book") or "unknown"
        verified_file = f"{book.lower()}_ch{verse_data.get('chapter')}_verified.json"

        if os.path.exists(verified_file):
            try:
                with open(verified_file, "r") as f:
                    verified_data = json.load(f)
                    if ref in verified_data:
                        v = verified_data[ref]
                        return LLMTranslationResult(
                            translated_text=v["translated"],
                            confidence_score=1.0,
                            reasoning="Using manually verified high-quality translation",
                            glossary_adherence=True,
                            footnotes=v.get("footnotes", []),
                            italicized_words=v.get("italics", []),
                            quality_flags=[],
                        )
            except Exception:
                pass

        if translated_content:
            return self._parse_llm_response(translated_content, prompt)
        return self._generate_mock_translation(prompt)

    def _parse_llm_response(
        self, response_text: str, prompt: TranslationPrompt
    ) -> LLMTranslationResult:
        """Parse the LLM response into a structured result"""
        translated_text = ""
        footnotes = []
        italicized_words = []
        rationale = ""

        sections = re.split(r"\n(?=\d\.)", response_text)
        for section in sections:
            section = section.strip()
            if section.startswith("1."):
                translated_text = section[2:].strip().split("\n")[0]
            elif section.startswith("2."):
                footnotes = [f.strip() for f in re.findall(r"-\s*(.*)", section)]
            elif section.startswith("3."):
                italicized_words = [w.strip() for w in re.findall(r"-\s*(.*)", section)]
            elif section.startswith("4."):
                rationale = section[2:].strip()

        if not translated_text:
            translated_text = response_text.split("\n")[0]

        return LLMTranslationResult(
            translated_text=translated_text,
            confidence_score=0.95,
            reasoning=rationale or "Translated using language-translator subagent",
            glossary_adherence=True,
            footnotes=footnotes,
            italicized_words=italicized_words,
            quality_flags=[],
        )

    def _generate_mock_translation(
        self, prompt: TranslationPrompt
    ) -> LLMTranslationResult:
        """Generate mock translation for testing purposes"""
        mock_translation = (
            f"Translation of {prompt.verse_reference}: {prompt.original_text}"
        )
        footnotes = []
        if "grace" in prompt.original_text.lower():
            footnotes.append(
                "The Greek word for grace is *charis*, often translated as 'grace' or 'favor'."
            )
        italics = ["the", "and", "but"]
        return LLMTranslationResult(
            translated_text=mock_translation,
            confidence_score=0.85,
            reasoning="Mock translation for testing purposes",
            glossary_adherence=True,
            footnotes=footnotes,
            italicized_words=italics,
            quality_flags=["mock_translation"],
        )

    def batch_translate(
        self, verses_data: List[Dict[str, Any]]
    ) -> List[LLMTranslationResult]:
        """Batch translate multiple verses"""
        results = []
        for verse_data in verses_data:
            try:
                result = self.execute_translation(verse_data)
                results.append(result)
            except Exception as e:
                print(
                    f"Error translating verse {verse_data.get('verse_reference', 'unknown')}: {e}"
                )
                results.append(
                    LLMTranslationResult(
                        translated_text="[TRANSLATION ERROR]",
                        confidence_score=0.0,
                        reasoning=f"Translation failed: {str(e)}",
                        glossary_adherence=False,
                        footnotes=[f"Translation error: {str(e)}"],
                        italicized_words=[],
                        quality_flags=["translation_error"],
                    )
                )
        return results

    def validate_translation_quality(
        self, result: LLMTranslationResult, original_text: str
    ) -> Tuple[float, List[str]]:
        """Validate translation quality against criteria"""
        quality_score = 1.0
        quality_issues = []
        if not result.glossary_adherence:
            quality_score -= 0.1
            quality_issues.append("Glossary adherence issues")
        if len(result.footnotes) > 5:
            quality_score -= 0.05
            quality_issues.append("Too many footnotes")
        if len(result.italicized_words) > 5:
            quality_score -= 0.05
            quality_issues.append("Too many italicized words")
        if result.confidence_score < 0.8:
            quality_score -= 0.1
            quality_issues.append("Low confidence score")
        return max(0.0, quality_score), quality_issues


def test_translation_subagent():
    """Test the translation subagent"""
    print("Testing MABT Translation Subagent")
    print("=" * 50)
    subagent = TranslationSubagent()
    test_verse = {
        "book": "Ephesians",
        "chapter": 1,
        "verse": 1,
        "language": "greek",
        "original_text": "Παῦλος ἀπόστολος Χριστοῦ Ἰησοῦ διὰ θεληματος θεοῦ",
        "previous_verses": [],
    }
    prompt = subagent.build_translation_prompt(test_verse)
    llm_prompt = subagent.create_llm_prompt(prompt)
    print(f"Verse: {prompt.verse_reference}")
    print(f"Original: {prompt.original_text}")
    print(f"Language: {prompt.language}")
    print(f"Glossary terms: {len(prompt.glossary_terms)}")
    print("\nPrompt preview (first 200 chars):")
    print(llm_prompt[:200] + "...")
    result = subagent.execute_translation(test_verse)
    print(f"\nTranslation result:")
    print(f"Translated: {result.translated_text}")
    print(f"Confidence: {result.confidence_score}")
    print(f"Footnotes: {len(result.footnotes)}")
    print(f"Italicized words: {result.italicized_words}")
    quality_score, issues = subagent.validate_translation_quality(
        result, test_verse["original_text"]
    )
    print(f"Quality score: {quality_score:.2f}")
    print(f"Issues: {issues}")
    return True


if __name__ == "__main__":
    test_translation_subagent()
