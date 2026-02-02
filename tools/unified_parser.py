#!/usr/bin/env python3
"""
Main parser utility for MABT project
Handles both Hebrew and Greek Bible text parsing
"""

import os
import sys
from typing import Dict, List, Optional, Union, Any, Sequence, Mapping

# Import our parsers
from tools.parsers.hebrew_parser import HebrewXMLParser, Verse
from tools.parsers.greek_parser import GreekXMLParser, GreekVerse


class UnifiedParser:
    """Unified interface for parsing both Hebrew and Greek Bible texts"""

    def __init__(self, hebrew_path: str, greek_path: str):
        self.hebrew_path = hebrew_path
        self.greek_path = greek_path
        self.hebrew_parser = HebrewXMLParser(hebrew_path)
        self.greek_parser = GreekXMLParser(greek_path)
        self.hebrew_books: Dict[str, Any] = {}
        self.greek_books: Dict[str, Any] = {}

    def parse_all_texts(self) -> None:
        """Parse all available Hebrew and Greek texts"""
        print("Parsing Hebrew texts...")
        self.hebrew_books = self.hebrew_parser.parse_all_books()
        print(f"Loaded {len(self.hebrew_books)} Hebrew books")

        print("Parsing Greek texts...")
        self.greek_books = self.greek_parser.parse_all_books()
        print(f"Loaded {len(self.greek_books)} Greek books")

    def get_verse(
        self, testament: str, book: str, chapter: int, verse: int
    ) -> Optional[Union[Verse, GreekVerse]]:
        """Get a specific verse by reference"""
        if testament.lower() == "ot":
            return self.hebrew_parser.get_verse(book, chapter, verse)
        elif testament.lower() == "nt":
            return self.greek_parser.get_verse(book, chapter, verse)
        else:
            raise ValueError("Testament must be 'ot' or 'nt'")

    def get_book_verses(
        self, testament: str, book: str, chapter: Optional[int] = None
    ) -> Sequence[Union[Verse, GreekVerse]]:
        """Get all verses for a book, optionally filtered by chapter"""
        if testament.lower() == "ot":
            return list(self.hebrew_parser.get_book_verses(book, chapter))
        elif testament.lower() == "nt":
            return list(self.greek_parser.get_book_verses(book, chapter))
        else:
            raise ValueError("Testament must be 'ot' or 'nt'")

    def get_book_info(self, testament: str, book: str) -> Optional[object]:
        """Get book information"""
        if testament.lower() == "ot":
            return self.hebrew_books.get(book)
        elif testament.lower() == "nt":
            return self.greek_books.get(book)
        else:
            raise ValueError("Testament must be 'ot' or 'nt'")

    def list_books(self, testament: Optional[str] = None) -> Dict[str, List[str]]:
        """List available books"""
        result = {
            "ot": list(self.hebrew_books.keys()),
            "nt": list(self.greek_books.keys()),
        }

        if testament:
            return {testament: result.get(testament.lower(), [])}
        return result

    def get_sample_verses(self) -> Dict[str, Dict[str, str]]:
        """Get sample verses for testing"""
        samples = {}

        # Hebrew samples
        gen_1_1 = self.get_verse("ot", "Genesis", 1, 1)
        if gen_1_1:
            samples["Genesis_1_1"] = {
                "testament": "ot",
                "book": "Genesis",
                "chapter": 1,
                "verse": 1,
                "text": gen_1_1.text,
                "words": gen_1_1.words,
            }

        ps_23_1 = self.get_verse("ot", "Psalms", 23, 1)
        if ps_23_1:
            samples["Psalms_23_1"] = {
                "testament": "ot",
                "book": "Psalms",
                "chapter": 23,
                "verse": 1,
                "text": ps_23_1.text,
                "words": ps_23_1.words,
            }

        # Greek samples
        mat_1_1 = self.get_verse("nt", "Matthew", 1, 1)
        if mat_1_1:
            samples["Matthew_1_1"] = {
                "testament": "nt",
                "book": "Matthew",
                "chapter": 1,
                "verse": 1,
                "text": mat_1_1.text,
                "words": mat_1_1.words,
            }

        rom_1_1 = self.get_verse("nt", "Romans", 1, 1)
        if rom_1_1:
            samples["Romans_1_1"] = {
                "testament": "nt",
                "book": "Romans",
                "chapter": 1,
                "verse": 1,
                "text": rom_1_1.text,
                "words": rom_1_1.words,
            }

        return samples


def test_parsers():
    """Test both Hebrew and Greek parsers"""
    print("Testing MABT Bible Parsers")
    print("=" * 50)

    # Initialize parser
    parser = UnifiedParser(
        hebrew_path="tanach/Books",
        greek_path="byzantine-majority-text/tei-xml-unicode/no-accidents",
    )

    # Parse all texts
    try:
        parser.parse_all_texts()
        print("✓ Successfully parsed all texts")
    except Exception as e:
        print(f"✗ Error parsing texts: {e}")
        return False

    # Test sample verses
    print("\nTesting sample verses:")
    samples = parser.get_sample_verses()

    for ref, sample in samples.items():
        print(f"✓ {ref}: {sample['text'][:50]}...")

    # List books
    print(f"\nAvailable books:")
    books = parser.list_books()
    print(f"OT: {len(books['ot'])} books")
    print(f"NT: {len(books['nt'])} books")

    # Test specific verse lookup
    print(f"\nTesting verse lookup:")
    test_verse = parser.get_verse("ot", "Genesis", 1, 1)
    if test_verse:
        print(f"✓ Genesis 1:1 found with {len(test_verse.words)} words")
    else:
        print("✗ Genesis 1:1 not found")
        return False

    return True


if __name__ == "__main__":
    success = test_parsers()
    if success:
        print("\n✓ All parser tests passed!")
        sys.exit(0)
    else:
        print("\n✗ Some parser tests failed!")
        sys.exit(1)
