#!/usr/bin/env python3
"""
Greek New Testament XML Parser for MABT Project
Parses TEI XML format from Byzantine Majority Text to extract verses and word-level content
"""

import xml.etree.ElementTree as ET
import os
import re
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass


@dataclass
class GreekVerse:
    """Represents a single Greek verse with its content"""

    book: str
    book_code: str  # B01 for Matthew, etc.
    chapter: int
    verse: int
    text: str
    words: List[str]
    raw_xml: str


@dataclass
class GreekBook:
    """Represents a Greek New Testament book"""

    name: str
    book_code: str
    total_chapters: int
    total_verses: Dict[int, int]  # chapter -> verse count
    verses: List[GreekVerse]


class GreekXMLParser:
    """Parser for Greek NT TEI XML from Byzantine Majority Text"""

    def __init__(self, source_path: str):
        self.source_path = source_path
        self.books: Dict[str, GreekBook] = {}
        self.book_metadata = self._load_book_metadata()

    def _load_book_metadata(self) -> Dict[str, Dict[str, str]]:
        """Load book metadata mapping codes to names"""
        return {
            "B01": {"name": "Matthew", "greek_name": "Κατά Ματθαίον"},
            "B02": {"name": "Mark", "greek_name": "Κατά Μάρκον"},
            "B03": {"name": "Luke", "greek_name": "Κατά Λουκάν"},
            "B04": {"name": "John", "greek_name": "Κατά Ιωάννην"},
            "B05": {"name": "Acts", "greek_name": "Πράξεις"},
            "B06": {"name": "Romans", "greek_name": "Προς Ρωμαίους"},
            "B07": {"name": "1 Corinthians", "greek_name": "Προς Κορινθίους Α"},
            "B08": {"name": "2 Corinthians", "greek_name": "Προς Κορινθίους Β"},
            "B09": {"name": "Galatians", "greek_name": "Προς Γαλάτας"},
            "B10": {"name": "Ephesians", "greek_name": "Προς Εφεσίους"},
            "B11": {"name": "Philippians", "greek_name": "Προς Φιλιππησίους"},
            "B12": {"name": "Colossians", "greek_name": "Προς Κολασσαείς"},
            "B13": {"name": "1 Thessalonians", "greek_name": "Προς Θεσσαλονικείς Α"},
            "B14": {"name": "2 Thessalonians", "greek_name": "Προς Θεσσαλονικείς Β"},
            "B15": {"name": "1 Timothy", "greek_name": "Προς Τίμοθεον Α"},
            "B16": {"name": "2 Timothy", "greek_name": "Προς Τίμοθεον Β"},
            "B17": {"name": "Titus", "greek_name": "Προς Τίτον"},
            "B18": {"name": "Philemon", "greek_name": "Προς Φιλήμονα"},
            "B19": {"name": "Hebrews", "greek_name": "Προς Εβραίους"},
            "B20": {"name": "James", "greek_name": "Ιακώβου"},
            "B21": {"name": "1 Peter", "greek_name": "Πέτρου Α"},
            "B22": {"name": "2 Peter", "greek_name": "Πέτρου Β"},
            "B23": {"name": "1 John", "greek_name": "Ιωάννου Α"},
            "B24": {"name": "2 John", "greek_name": "Ιωάννου Β"},
            "B25": {"name": "3 John", "greek_name": "Ιωάννου Γ"},
            "B26": {"name": "Jude", "greek_name": "Ιούδα"},
            "B27": {"name": "Revelation", "greek_name": "Αποκάλυψις"},
        }

    def parse_book(self, filename: str) -> GreekBook:
        """Parse a single Greek TEI XML book file"""
        filepath = os.path.join(self.source_path, filename)

        if not os.path.exists(filepath):
            raise FileNotFoundError(f"Greek book file not found: {filepath}")

        tree = ET.parse(filepath)
        root = tree.getroot()

        # Try finding book element with and without namespace
        book_elem = root.find('.//div[@type="book"]')
        if book_elem is None:
            namespaces = {"tei": "http://www.tei-c.org/ns/1.0"}
            book_elem = root.find('.//tei:div[@type="book"]', namespaces)
        if book_elem is None:
            raise ValueError(f"Could not find book element in {filename}")

        # Define TEI namespace
        namespaces = {"tei": "http://www.tei-c.org/ns/1.0"}

        book_code = book_elem.get("n", "")
        book_info = self.book_metadata.get(book_code, {})
        book_name = book_info.get("name", filename.replace(".xml", ""))

        # Debug output
        if filename == "EPH.xml":
            print(f"Debug: Found {filename} with code {book_code}, name {book_name}")

        # Find all verses (ab elements) in the book - try both with and without namespace
        verses = []
        chapter_verses = {}

        verse_elements = root.findall(".//ab", namespaces)
        if not verse_elements:
            verse_elements = root.findall(".//tei:ab", namespaces)

        for verse_elem in verse_elements:
            verse_id = verse_elem.get("n")
            if not verse_id:
                continue

            # Debug output for EPH.xml
            if filename == "EPH.xml" and len(verses) < 3:
                print(f"Debug: Found verse {verse_id} in {filename}")

            try:
                chapter, verse = self._parse_verse_reference(verse_id)

                # Try finding word elements with and without namespace
                word_elements = verse_elem.findall(".//w", namespaces)
                if not word_elements:
                    word_elements = verse_elem.findall(".//tei:w", namespaces)

                words = [w.text for w in word_elements if w.text]
                verse_text = " ".join(words)

                verse_obj = GreekVerse(
                    book=book_name,
                    book_code=book_code,
                    chapter=chapter,
                    verse=verse,
                    text=verse_text,
                    words=words,
                    raw_xml=ET.tostring(verse_elem, encoding="unicode"),
                )

                verses.append(verse_obj)
                chapter_verses[chapter] = chapter_verses.get(chapter, 0) + 1

            except (ValueError, AttributeError) as e:
                print(f"Warning: Could not parse verse {verse_id} in {filename}: {e}")
                continue

        # Calculate total chapters and verses
        total_chapters = max(chapter_verses.keys()) if chapter_verses else 0
        total_verses_per_chapter = {
            ch: max([v.verse for v in verses if v.chapter == ch])
            for ch in chapter_verses
        }

        book = GreekBook(
            name=book_name,
            book_code=book_code,
            total_chapters=total_chapters,
            total_verses=total_verses_per_chapter,
            verses=verses,
        )

        self.books[book_name] = book
        return book

    def _parse_verse_reference(self, verse_id: str) -> Tuple[int, int]:
        """Parse TEI verse reference like 'B01K1V1' into (chapter, verse)"""
        parts = verse_id.split("K")[1].split("V")
        if len(parts) != 2:
            raise ValueError(f"Invalid verse ID format: {verse_id}")

        chapter = int(parts[0])
        verse = int(parts[1])
        return chapter, verse

    def parse_all_books(self) -> Dict[str, GreekBook]:
        """Parse all Greek XML files in the source directory"""
        xml_files = [f for f in os.listdir(self.source_path) if f.endswith(".xml")]

        for xml_file in xml_files:
            try:
                print(f"Parsing Greek book: {xml_file}")
                self.parse_book(xml_file)
            except Exception as e:
                print(f"Error parsing {xml_file}: {e}")
                continue

        return self.books

    def get_verse(
        self, book_name: str, chapter: int, verse: int
    ) -> Optional[GreekVerse]:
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
    ) -> List[GreekVerse]:
        """Get all verses for a book, optionally filtered by chapter"""
        book = self.books.get(book_name)
        if not book:
            return []

        if chapter is None:
            return book.verses

        return [v for v in book.verses if v.chapter == chapter]


def test_parser():
    """Test the Greek XML parser with sample data"""
    parser = GreekXMLParser(
        "source-texts/byzantine-majority-text/tei-xml-unicode/no-accents"
    )

    # Test parsing Matthew
    try:
        matthew = parser.parse_book("MAT.xml")
        print(f"Successfully parsed Matthew: {len(matthew.verses)} verses")

        # Test getting specific verses
        mat_1_1 = parser.get_verse("Matthew", 1, 1)
        if mat_1_1:
            print(f"Matthew 1:1: {mat_1_1.text}")

        # Test getting chapter 1
        mat_ch1 = parser.get_book_verses("Matthew", 1)
        print(f"Matthew chapter 1 has {len(mat_ch1)} verses")

        return True

    except Exception as e:
        print(f"Test failed: {e}")
        return False


if __name__ == "__main__":
    test_parser()
