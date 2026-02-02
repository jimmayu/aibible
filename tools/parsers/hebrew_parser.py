#!/usr/bin/env python3
"""
Hebrew Bible XML Parser for MABT Project
Parses tanach.us XML format to extract verses and word-level content
"""

import xml.etree.ElementTree as ET
import os
import re
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass


@dataclass
class Verse:
    """Represents a single verse with its content"""

    book: str
    chapter: int
    verse: int
    text: str
    words: List[str]
    raw_xml: str


@dataclass
class Book:
    """Represents a biblical book"""

    name: str
    hebrew_name: str
    total_chapters: int
    total_verses: Dict[int, int]  # chapter -> verse count
    verses: List[Verse]


class HebrewXMLParser:
    """Parser for Hebrew Bible XML from tanach.us"""

    def __init__(self, source_path: str):
        self.source_path = source_path
        self.books: Dict[str, Book] = {}

    def parse_book(self, filename: str) -> Book:
        """Parse a single Hebrew XML book file"""
        filepath = os.path.join(self.source_path, filename)

        if not os.path.exists(filepath):
            raise FileNotFoundError(f"Hebrew book file not found: {filepath}")

        tree = ET.parse(filepath)
        root = tree.getroot()

        # Extract book metadata
        book_name = self._extract_book_name(root, filename)
        hebrew_name = self._extract_hebrew_name(root)

        # Find all verses in the text body
        verses = []
        chapter_verses = {}

        # Look for verse elements in the text
        for verse_elem in root.findall(".//v"):
            verse_num = verse_elem.get("n")
            if not verse_num:
                continue

            try:
                chapter, verse = self._parse_verse_reference(verse_num)
                words = [w.text for w in verse_elem.findall("w") if w.text]
                verse_text = " ".join(words)

                verse_obj = Verse(
                    book=book_name,
                    chapter=chapter,
                    verse=verse,
                    text=verse_text,
                    words=words,
                    raw_xml=ET.tostring(verse_elem, encoding="unicode"),
                )

                verses.append(verse_obj)
                chapter_verses[chapter] = chapter_verses.get(chapter, 0) + 1

            except (ValueError, AttributeError) as e:
                print(f"Warning: Could not parse verse {verse_num} in {filename}: {e}")
                continue

        # Calculate total chapters and verses
        total_chapters = max(chapter_verses.keys()) if chapter_verses else 0
        total_verses_per_chapter = {
            ch: max([v.verse for v in verses if v.chapter == ch])
            for ch in chapter_verses
        }

        book = Book(
            name=book_name,
            hebrew_name=hebrew_name,
            total_chapters=total_chapters,
            total_verses=total_verses_per_chapter,
            verses=verses,
        )

        self.books[book_name] = book
        return book

    def _extract_book_name(self, root: ET.Element, filename: str) -> str:
        """Extract English book name from XML metadata"""
        # Try to get from title element
        title_elem = root.find('.//title[@level="a"][@type="main"]')
        if title_elem is not None and title_elem.text:
            return title_elem.text

        # Fallback to filename (remove .xml extension)
        return filename.replace(".xml", "")

    def _extract_hebrew_name(self, root: ET.Element) -> str:
        """Extract Hebrew book name from XML metadata"""
        hebrew_title = root.find('.//title[@level="a"][@type="mainhebrew"]')
        if hebrew_title is not None:
            return hebrew_title.text or ""
        return ""

    def _parse_verse_reference(self, verse_ref: str) -> Tuple[int, int]:
        """Parse verse reference like '1:1' into (chapter, verse)"""
        if ":" not in verse_ref:
            raise ValueError(f"Invalid verse reference format: {verse_ref}")

        chapter_str, verse_str = verse_ref.split(":", 1)
        return int(chapter_str), int(verse_str)

    def parse_all_books(self) -> Dict[str, Book]:
        """Parse all Hebrew XML files in the source directory"""
        xml_files = [f for f in os.listdir(self.source_path) if f.endswith(".xml")]

        for xml_file in xml_files:
            try:
                print(f"Parsing Hebrew book: {xml_file}")
                self.parse_book(xml_file)
            except Exception as e:
                print(f"Error parsing {xml_file}: {e}")
                continue

        return self.books

    def get_verse(self, book_name: str, chapter: int, verse: int) -> Optional[Verse]:
        """Get a specific verse by reference"""
        book = self.books.get(book_name)
        if not book:
            return None

        for v in book.verses:
            if v.chapter == chapter and v.verse == verse:
                return v
        return None

    def get_book_verses(
        self, book_name: str, chapter: Optional[int] = None
    ) -> List[Verse]:
        """Get all verses for a book, optionally filtered by chapter"""
        book = self.books.get(book_name)
        if not book:
            return []

        if chapter is None:
            return book.verses

        return [v for v in book.verses if v.chapter == chapter]


def test_parser():
    """Test the Hebrew XML parser with sample data"""
    parser = HebrewXMLParser("tanach/Books")

    # Test parsing Genesis
    try:
        genesis = parser.parse_book("Genesis.xml")
        print(f"Successfully parsed Genesis: {len(genesis.verses)} verses")

        # Test getting specific verses
        gen_1_1 = parser.get_verse("Genesis", 1, 1)
        if gen_1_1:
            print(f"Genesis 1:1: {gen_1_1.text}")

        # Test getting chapter 1
        gen_ch1 = parser.get_book_verses("Genesis", 1)
        print(f"Genesis chapter 1 has {len(gen_ch1)} verses")

        return True

    except Exception as e:
        print(f"Test failed: {e}")
        return False


if __name__ == "__main__":
    test_parser()
