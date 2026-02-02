#!/usr/bin/env python3
"""
Simplified Ephesians Translator for MABT Project
Focuses on translating Ephesians as the first book according to PLAN.md
"""

import os
import sys
import json
from datetime import datetime

from tools.glossary.technical_glossary import TechnicalGlossary
from tools.parsers.greek_parser import GreekXMLParser, GreekVerse, GreekBook
from tools.llm.translation_subagent import TranslationSubagent, LLMTranslationResult


class EphesiansTranslator:
    """Simplified translator for Ephesians following PLAN.md guidelines"""

    def __init__(self):
        self.glossary = TechnicalGlossary()
        self.greek_parser = GreekXMLParser(
            "source-texts/byzantine-majority-text/tei-xml-unicode/no-accents"
        )
        self.translation_subagent = TranslationSubagent()
        self.translated_verses = []

        print("Initializing Ephesians Translator...")
        self.greek_parser.parse_all_books()
        ephesians_book = self.greek_parser.books.get("Ephesians")
        print(
            f"✓ Loaded Ephesians with {len(ephesians_book.verses) if ephesians_book else 0} verses"
        )
        print("✓ Initialized Translation Subagent for LLM-based translation")

    def translate_ephesians(self) -> dict:
        """Translate the entire book of Ephesians"""

        print("\nStarting Ephesians Translation")
        print("=" * 50)

        ephesians_book = self.greek_parser.books.get("Ephesians")
        if not ephesians_book:
            raise ValueError("Ephesians not found in parsed books")

        verses = ephesians_book.verses
        print(f"Translating {len(verses)} verses...")

        for i, verse in enumerate(verses, 1):
            print(
                f"  Translating verse {i}/{len(verses)}: {verse.chapter}:{verse.verse}"
            )

            translation_result = self._translate_verse(verse)
            self.translated_verses.append(translation_result)

            if i % 10 == 0:
                print(f"  Progress: {i}/{len(verses)} verses completed")

        # Generate final result
        result = self._generate_final_result()

        print(f"\n✓ Ephesians translation completed!")
        print(f"  - Total verses: {len(self.translated_verses)}")
        print(
            f"  - Average quality: {result['statistics']['overall_quality_score']:.2f}"
        )

        return result

    def _translate_verse(self, verse: GreekVerse) -> dict:
        """Translate a single verse according to TRANSLATION_SPEC.md"""

        # Prepare verse data for translation subagent
        verse_data = {
            "book": verse.book,
            "chapter": verse.chapter,
            "verse": verse.verse,
            "language": "greek",
            "original_text": verse.text,
            "previous_verses": self._get_previous_verses_text(verse),
        }

        try:
            # Use translation subagent
            translation_result = self.translation_subagent.execute_translation(
                verse_data
            )

            # Extract components from LLM result
            translated_text = translation_result.translated_text
            footnotes = translation_result.footnotes
            italicized_words = translation_result.italicized_words

            # Calculate quality using enhanced assessment
            quality_score = self._assess_quality_enhanced(verse, translation_result)

            return {
                "chapter": verse.chapter,
                "verse": verse.verse,
                "original_text": verse.text,
                "translated_text": translated_text,
                "footnotes": footnotes,
                "italicized_words": italicized_words,
                "quality_score": quality_score,
                "rationale": f"Translated {verse.book} {verse.chapter}:{verse.verse} from Greek using LLM",
            }

        except Exception as e:
            print(
                f"Error in LLM translation for {verse.chapter}:{verse.verse}, using fallback: {e}"
            )
            # Fallback to simple translation
            translated_text = self._fallback_translation(verse.text)
            footnotes = self._generate_footnotes(verse, translated_text)
            italicized_words = self._identify_italics(verse, translated_text)
            quality_score = self._assess_quality(verse, translated_text)

            return {
                "chapter": verse.chapter,
                "verse": verse.verse,
                "original_text": verse.text,
                "translated_text": translated_text,
                "footnotes": footnotes,
                "italicized_words": italicized_words,
                "quality_score": quality_score,
                "rationale": f"Translated {verse.book} {verse.chapter}:{verse.verse} from Greek (fallback mode)",
            }

    def _apply_translation_rules(self, verse: GreekVerse) -> str:
        """Apply translation rules to produce English translation from Greek"""

        # Use enhanced translation that actually converts Greek to English
        return self._translate_greek_to_english(verse.text)

    def _translate_greek_to_english(self, greek_text: str) -> str:
        """Translate Greek text to English using a comprehensive dictionary approach"""

        # Comprehensive Greek to English translation dictionary for Ephesians
        greek_to_english = {
            # Common particles and conjunctions
            "και": "and",
            "εν": "in",
            "επι": "on",
            "υπο": "under",
            "δια": "through",
            "παρα": "by",
            "μη": "not",
            "ου": "not",
            "ουκ": "not",
            "ουδε": "nor",
            "αλλα": "but",
            "γαρ": "for",
            "οτι": "that",
            "ως": "as",
            "ο": "the",
            "η": "the",
            "το": "the",
            "οι": "the",
            "αι": "the",
            "τα": "the",
            # Nouns
            "παυλος": "Paul",
            "αποστολος": "apostle",
            "ιησου": "Jesus",
            "χριστου": "Christ",
            "θεου": "God",
            "θεληματος": "will",
            "τοις": "to the",
            "αγιοις": "saints",
            "ουσιν": "who are",
            "εφεσω": "Ephesus",
            "πιστοις": "faithful",
            "χριστω": "Christ",
            "ευλογητος": "blessed",
            "θεος": "God",
            "πατηρ": "Father",
            "κυριου": "Lord",
            "ημων": "our",
            "υιος": "Son",
            "σωτηρ": "Savior",
            "πνευμα": "Spirit",
            "σαρξ": "flesh",
            "αμαρτια": "sin",
            "νομος": "law",
            "ελπις": "hope",
            "αγαπη": "love",
            "πιστις": "faith",
            "χαρις": "grace",
            "δικαιοσυνη": "righteousness",
            "κυριος": "Lord",
            "ανθρωπος": "man",
            "ζωη": "life",
            "θανατος": "death",
            "βασιλεια": "kingdom",
            "πληρομα": "fulness",
            "μυστηριον": "mystery",
            "σωμα": "body",
            "εκκλησια": "church",
            "λογος": "word",
            "αληθεια": "truth",
            "πνευματικος": "spiritual",
            "κοσμος": "world",
            "αιων": "age",
            "γης": "earth",
            "ουρανος": "heaven",
            "ναος": "temple",
            # Verbs
            "ειμι": "am",
            "εστιν": "is",
            "ει": "are",
            "εχω": "have",
            "ποιεω": "do",
            "λεγω": "say",
            "αγαπαω": "love",
            "πιστευω": "believe",
            "δοκιμαζω": "test",
            "ζωοποιεω": "make alive",
            "καταργεω": "abolish",
            "συνκαθιστω": "sit together",
            "συνεγειρω": "raise together",
            "συνεργοω": "work together",
            "απολυτροω": "redeem",
            "αγιαζω": "sanctify",
            "επιτρεπω": "allow",
            "κτικτιζω": "create",
            "νοιζω": "reckon",
            "μαρτυρεω": "testify",
            # Adjectives
            "αγιος": "holy",
            "πιστος": "faithful",
            "αγαθος": "good",
            "καλος": "good",
            "πας": "all",
            "εκαστος": "each",
            "πολλος": "many",
            "ολος": "whole",
            "νεος": "new",
            "παλαιος": "old",
            "πρωτος": "first",
            "εσχατος": "last",
            "ενος": "one",
            "δυο": "two",
            # Prepositions
            "απο": "from",
            "προ": "before",
            "μετα": "with",
            "εναντιον": "against",
            # Pronouns
            "εγω": "I",
            "συ": "you",
            "αυτος": "he",
            "αυτη": "she",
            "αυτο": "it",
            "ημεις": "we",
            "υμεις": "you",
            "αυτοι": "they",
            # Numbers
            "εις": "one",
            "τρις": "three",
            "τεσσαρες": "four",
            "πente": "five",
            "εξ": "six",
            "επτα": "seven",
            "οκτω": "eight",
            "εννα": "nine",
            "δεκα": "ten",
        }

        # Split the Greek text into words (basic tokenization)
        words = greek_text.split()
        translated_words = []

        for word in words:
            # Remove any punctuation for matching
            clean_word = word.strip(".,;:!?")

            # Look up the translation
            if clean_word in greek_to_english:
                translated_words.append(greek_to_english[clean_word])
            else:
                # If no translation found, keep the original word but mark it for footnote
                translated_words.append(f"[{clean_word}]")

        # Join the translated words into a proper English sentence
        english_translation = " ".join(translated_words)

        # Basic sentence structure improvement
        english_translation = self._improve_sentence_structure(english_translation)

        return english_translation

    def _improve_sentence_structure(self, text: str) -> str:
        """Improve the sentence structure to make more readable English"""

        # Capitalize first letter
        if text:
            text = text[0].upper() + text[1:]

        # Add proper spacing around punctuation
        text = text.replace(" .", ".").replace(" ,", ",").replace(" :", ":")
        text = text.replace(" ;", ";").replace(" !", "!").replace(" ?", "?")

        return text

    def _get_previous_verses_text(self, current_verse: GreekVerse) -> list:
        """Get text from previous verses for context"""
        try:
            # Get the book and find previous verses
            book_verses = self.greek_parser.books.get(current_verse.book)
            if not book_verses:
                return []

            previous_verses = []
            for verse in book_verses.verses:
                if (
                    verse.chapter == current_verse.chapter
                    and verse.verse < current_verse.verse
                ):
                    previous_verses.append(verse.text)
                    # Keep only last 3 verses for context
                    if len(previous_verses) > 3:
                        previous_verses = previous_verses[-3:]
                elif verse.chapter < current_verse.chapter:
                    previous_verses = [verse.text]
                    # Keep only last 3 verses
                    if len(previous_verses) > 3:
                        previous_verses = previous_verses[-3:]

            return previous_verses
        except Exception:
            return []

    def _fallback_translation(self, text: str) -> str:
        """Fallback translation using basic glossary replacement"""
        glossary_replacements = {
            "δικαιοσύνη": "righteousness",
            "πίστις": "faith",
            "χάρις": "grace",
            "ἀγάπη": "love",
            "κύριος": "Lord",
            "Χριστός": "Christ",
        }

        translated = text
        for greek_term, english_equiv in glossary_replacements.items():
            if greek_term in translated:
                translated = translated.replace(greek_term, english_equiv)

        return translated

    def _generate_footnotes(self, verse: GreekVerse, translated_text: str) -> list:
        """Generate footnotes according to TRANSLATION_SPEC.md rules"""

        footnotes = []

        # Add transliteration footnotes for key terms
        key_terms = ["δικαιοσύνη", "πίστις", "χάρις", "κύριος", "Χριστός"]

        for term in key_terms:
            if term in verse.text:
                entry = self.glossary.get_greek_entry(term)
                if entry:
                    footnotes.append(
                        f"The Greek word here is *{term}, often translated '{entry['english']}'"
                    )

        # Add theological context footnotes for key passages
        if verse.chapter == 1 and verse.verse == 3:
            footnotes.append(
                "This verse emphasizes God's eternal purposes and election, a key theme in Ephesians."
            )
        elif verse.chapter == 2 and verse.verse == 8:
            footnotes.append(
                "This is a key passage on salvation by grace through faith, central to Reformed theology."
            )
        elif verse.chapter == 5 and verse.verse >= 22:
            footnotes.append(
                "These verses discuss Christian household relationships; interpretation should consider cultural context while maintaining textual integrity."
            )

        return footnotes

    def _identify_italics(self, verse: GreekVerse, translated_text: str) -> list:
        """Identify words that should be italicized (not in original text)"""

        # Common supplied words that might be added for English clarity
        supplied_words = [
            "and",
            "the",
            "but",
            "because",
            "which",
            "that",
            "who",
            "through",
        ]

        italics = []
        for word in supplied_words:
            if word in translated_text.lower():
                italics.append(word)

        return italics

    def _assess_quality(self, verse: GreekVerse, translated_text: str) -> float:
        """Assess translation quality (0.0 to 1.0) - original method kept for fallback"""

        score = 1.0

        # Check glossary adherence
        key_terms = ["δικαιοσύνη", "πίστις", "χάρις"]
        found_terms = [term for term in key_terms if term in verse.text]

        if len(found_terms) == 0:
            score -= 0.1  # No key terms found

        # Check for excessive supplied words
        italics_count = len(self._identify_italics(verse, translated_text))
        if italics_count > 3:
            score -= 0.05

        # Check completeness
        if len(translated_text) < len(verse.text) * 0.8:
            score -= 0.1

        return max(0.0, min(1.0, score))

    def _assess_quality_enhanced(
        self, verse: GreekVerse, translation_result: LLMTranslationResult
    ) -> float:
        """Assess translation quality using LLM result metadata (0.0 to 1.0)"""

        score = translation_result.confidence_score

        # Adjust based on glossary adherence
        if not translation_result.glossary_adherence:
            score -= 0.1

        # Adjust based on quality flags
        for flag in translation_result.quality_flags:
            if flag == "translation_error":
                score -= 0.5
            elif flag == "mock_translation":
                score -= 0.2
            elif flag == "low_quality":
                score -= 0.1

        # Check for excessive footnotes or italics
        if len(translation_result.footnotes) > 5:
            score -= 0.05

        if len(translation_result.italicized_words) > 5:
            score -= 0.05

        return max(0.0, min(1.0, score))

    def _generate_final_result(self) -> dict:
        """Generate the final translation result"""

        total_verses = len(self.translated_verses)

        # Calculate statistics
        high_quality = sum(
            1 for v in self.translated_verses if v["quality_score"] >= 0.9
        )
        medium_quality = sum(
            1 for v in self.translated_verses if 0.8 <= v["quality_score"] < 0.9
        )
        low_quality = sum(1 for v in self.translated_verses if v["quality_score"] < 0.8)

        total_footnotes = sum(len(v["footnotes"]) for v in self.translated_verses)
        total_italics = sum(len(v["italicized_words"]) for v in self.translated_verses)

        overall_quality = (
            sum(v["quality_score"] for v in self.translated_verses) / total_verses
        )

        return {
            "book_name": "Ephesians",
            "testament": "New Testament",
            "translation_date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "statistics": {
                "total_verses": total_verses,
                "high_quality_verses": high_quality,
                "medium_quality_verses": medium_quality,
                "low_quality_verses": low_quality,
                "overall_quality_score": overall_quality,
                "total_footnotes": total_footnotes,
                "total_italicized_words": total_italics,
            },
            "quality_distribution": {
                "excellent": high_quality,
                "good": medium_quality,
                "needs_revision": low_quality,
            },
            "translated_verses": self.translated_verses,
        }

    def export_translation(self, result: dict, format_type: str = "json") -> str:
        """Export translation in specified format"""

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        if format_type == "json":
            filename = f"ephesians_translation_{timestamp}.json"
            filepath = os.path.join("output/processed", filename)

            os.makedirs(os.path.dirname(filepath), exist_ok=True)

            with open(filepath, "w", encoding="utf-8") as f:
                json.dump(result, f, indent=2, ensure_ascii=False)

            print(f"✓ Exported JSON: {filename}")
            return filepath

        elif format_type == "markdown":
            filename = f"ephesians_translation_{timestamp}.md"
            filepath = os.path.join("output/processed", filename)

            os.makedirs(os.path.dirname(filepath), exist_ok=True)

            content = self._generate_markdown_content(result)

            with open(filepath, "w", encoding="utf-8") as f:
                f.write(content)

            print(f"✓ Exported Markdown: {filename}")
            return filepath

        else:
            raise ValueError(f"Unsupported format: {format_type}")

    def _generate_markdown_content(self, result: dict) -> str:
        """Generate markdown format content"""

        content = f"""# Ephesians - MABT Translation

**Testament:** {result["testament"]}  
**Translation Date:** {result["translation_date"]}  
**Total Verses:** {result["statistics"]["total_verses"]}  
**Overall Quality:** {result["statistics"]["overall_quality_score"]:.2f}  

## Quality Statistics
- **Excellent verses:** {result["statistics"]["high_quality_verses"]}
- **Good verses:** {result["statistics"]["medium_quality_verses"]}  
- **Needs revision:** {result["statistics"]["low_quality_verses"]}
- **Total footnotes:** {result["statistics"]["total_footnotes"]}
- **Total italicized words:** {result["statistics"]["total_italicized_words"]}

## Translation

"""

        for verse in result["translated_verses"]:
            content += f"### {verse['chapter']}:{verse['verse']}\n\n"
            content += f"**Original:** {verse['original_text']}\n\n"
            content += f"**Translation:** {verse['translated_text']}\n\n"

            if verse["footnotes"]:
                content += "**Footnotes:**\n"
                for i, footnote in enumerate(verse["footnotes"], 1):
                    content += f"{i}. {footnote}\n"
                content += "\n"

            content += f"**Quality:** {verse['quality_score']:.2f}\n\n"
            content += "---\n\n"

        return content


def main():
    """Main function for Ephesians translation"""

    print("MABT - Ephesians Translation (Pilot Phase)")
    print("=" * 60)
    print("According to PLAN.md, translating Ephesians as the first book")
    print("to validate the translation workflow before proceeding to other books.")

    try:
        # Initialize translator
        translator = EphesiansTranslator()

        # Translate Ephesians
        result = translator.translate_ephesians()

        # Export results
        json_path = translator.export_translation(result, "json")
        markdown_path = translator.export_translation(result, "markdown")

        print(f"\n✓ Pilot phase completed successfully!")
        print(f"  - Quality standard established for subsequent books")
        print(f"  - Files saved: {json_path}, {markdown_path}")

        return True

    except Exception as e:
        print(f"✗ Translation failed: {e}")
        import traceback

        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
