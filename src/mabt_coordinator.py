#!/usr/bin/env python3
"""
MABT Project Coordinator - Clean Implementation
Main entry point for the Modern AI Bible Translation project
Implements the one-book-at-a-time approach starting with Ephesians
"""

import os
import sys
import json
import argparse
from typing import Dict, List, Optional
from datetime import datetime

# Import config directly to avoid import issues
try:
    import config

    PROJECT_NAME = config.PROJECT_NAME
    PROJECT_VERSION = config.PROJECT_VERSION
    HEBREW_SOURCE_PATH = config.HEBREW_SOURCE_PATH
    GREEK_SOURCE_PATH = config.GREEK_SOURCE_PATH
    PROCESSED_OUTPUT_PATH = config.PROCESSED_OUTPUT_PATH

    from tools.unified_parser import UnifiedParser
    from tools.workflow.translation_workflow import (
        TranslationWorkflow,
        TranslationStatus,
    )
    from tools.glossary.technical_glossary import TechnicalGlossary
except ImportError as e:
    print(f"Error importing tools: {e}")
    sys.exit(1)


class MABTProject:
    """Main project coordinator for MABT translation"""

    def __init__(self):
        self.project_name = PROJECT_NAME
        self.project_version = PROJECT_VERSION
        self.source_paths = {"hebrew": HEBREW_SOURCE_PATH, "greek": GREEK_SOURCE_PATH}
        self.parser = None
        self.workflow = None
        self.glossary = None
        self.translation_history = []

        # Initialize components
        self._initialize_components()

    def _initialize_components(self):
        """Initialize all project components"""

        print(f"Initializing {self.project_name} v{self.project_version}")
        print("=" * 60)

        # Initialize glossary
        print("Loading technical glossary...")
        self.glossary = TechnicalGlossary()
        print(f"✓ Loaded {len(self.glossary.get_all_hebrew_terms())} Hebrew terms")
        print(f"✓ Loaded {len(self.glossary.get_all_greek_terms())} Greek terms")

        # Initialize parser
        print("Initializing text parser...")
        try:
            self.parser = UnifiedParser(
                hebrew_path=self.source_paths["hebrew"],
                greek_path=self.source_paths["greek"],
            )
            self.parser.parse_all_texts()
            print("✓ Text parser initialized successfully")
        except Exception as e:
            print(f"✗ Error initializing parser: {e}")
            raise

        # Initialize workflow
        print("Initializing translation workflow...")
        self.workflow = TranslationWorkflow(self.source_paths)
        print("✓ Translation workflow initialized")

        print(f"✓ All components initialized successfully")

    def list_available_books(self) -> Dict[str, List[str]]:
        """List all available books for translation"""

        if not self.parser:
            raise RuntimeError("Parser not initialized")

        books = self.parser.list_books()

        print("\nAvailable Books for Translation:")
        print("=" * 40)
        ot_books = books.get("ot", [])
        nt_books = books.get("nt", [])

        print(f"Old Testament ({len(ot_books)} books):")
        for book in ot_books[:5]:  # Show first 5
            print(f"  - {book}")
        if len(ot_books) > 5:
            print(f"  ... and {len(ot_books) - 5} more")

        print(f"\nNew Testament ({len(nt_books)} books):")
        for book in nt_books[:5]:  # Show first 5
            print(f"  - {book}")
        if len(nt_books) > 5:
            print(f"  ... and {len(nt_books) - 5} more")

        return books

    def translate_book(
        self, book_name: str, testament: str, export_formats: List[str] = ["json"]
    ) -> bool:
        """Translate a single book according to PLAN.md guidelines"""

        print(f"\nStarting translation of {book_name}")
        print("=" * 50)

        try:
            # Validate book availability
            available_books = self.parser.list_books()
            testament_lower = testament.lower()

            if testament_lower not in available_books:
                print(f"✗ Invalid testament: {testament}")
                return False

            if book_name not in available_books[testament_lower]:
                print(f"✗ Book '{book_name}' not found in {testament}")
                available_books_list = available_books[testament_lower]
                print(f"Available books: {', '.join(available_books_list[:10])}")
                if len(available_books_list) > 10:
                    print(f"... and {len(available_books_list) - 10} more")
                return False

            # Translate the book
            book_translation = self.workflow.translate_book(testament, book_name)

            # Export the translation
            self._export_book_translation(book_translation, export_formats)

            # Store in history
            self.translation_history.append(book_translation)

            # Generate report
            self._generate_translation_report(book_translation)

            print(f"\n✓ Successfully translated {book_name}")
            print(f"  - Total verses: {book_translation.total_verses}")
            print(f"  - Overall quality: {book_translation.overall_quality:.2f}")
            print(f"  - Status: {book_translation.status.value}")

            return True

        except Exception as e:
            print(f"✗ Error translating {book_name}: {e}")
            return False

    def _export_book_translation(self, book_translation, export_formats: List[str]):
        """Export book translation in specified formats"""

        book_name = book_translation.book_name
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        for format_type in export_formats:
            try:
                if format_type == "json":
                    filename = f"{book_name}_{timestamp}.json"
                    filepath = os.path.join(PROCESSED_OUTPUT_PATH, filename)
                    content = self.workflow.export_translation(book_translation, "json")

                    os.makedirs(os.path.dirname(filepath), exist_ok=True)
                    with open(filepath, "w", encoding="utf-8") as f:
                        f.write(content)

                elif format_type == "markdown":
                    filename = f"{book_name}_{timestamp}.md"
                    filepath = os.path.join(PROCESSED_OUTPUT_PATH, filename)
                    content = self.workflow.export_translation(
                        book_translation, "markdown"
                    )

                    os.makedirs(os.path.dirname(filepath), exist_ok=True)
                    with open(filepath, "w", encoding="utf-8") as f:
                        f.write(content)

                print(f"✓ Exported {format_type}: {filename}")

            except Exception as e:
                print(f"✗ Error exporting {format_type}: {e}")

    def _generate_translation_report(self, book_translation):
        """Generate translation quality report"""

        book_name = book_translation.book_name
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{book_name}_report_{timestamp}.json"
        filepath = os.path.join("output/reports", filename)

        # Calculate statistics
        total_verses = len(book_translation.translated_verses)
        high_quality_verses = sum(
            1 for v in book_translation.translated_verses if v.quality_score >= 0.9
        )
        medium_quality_verses = sum(
            1
            for v in book_translation.translated_verses
            if 0.8 <= v.quality_score < 0.9
        )
        low_quality_verses = sum(
            1 for v in book_translation.translated_verses if v.quality_score < 0.8
        )

        total_footnotes = sum(
            len(v.footnotes) for v in book_translation.translated_verses
        )
        total_italics = sum(
            len(v.italicized_words) for v in book_translation.translated_verses
        )

        report = {
            "book_name": book_name,
            "testament": book_translation.testament,
            "translation_date": timestamp,
            "statistics": {
                "total_verses": total_verses,
                "high_quality_verses": high_quality_verses,
                "medium_quality_verses": medium_quality_verses,
                "low_quality_verses": low_quality_verses,
                "overall_quality_score": book_translation.overall_quality,
                "total_footnotes": total_footnotes,
                "total_italicized_words": total_italics,
            },
            "quality_distribution": {
                "excellent": high_quality_verses,
                "good": medium_quality_verses,
                "draft": low_quality_verses,
            },
            "review_notes": book_translation.review_notes,
        }

        try:
            os.makedirs(os.path.dirname(filepath), exist_ok=True)
            with open(filepath, "w", encoding="utf-8") as f:
                json.dump(report, f, indent=2, ensure_ascii=False)

            print(f"✓ Generated report: {filename}")

        except Exception as e:
            print(f"✗ Error generating report: {e}")

    def get_translation_history(self) -> List[Dict]:
        """Get translation history summary"""

        history = []
        for book_trans in self.translation_history:
            history.append(
                {
                    "book": book_trans.book_name,
                    "testament": book_trans.testament,
                    "total_verses": book_trans.total_verses,
                    "overall_quality": book_trans.overall_quality,
                    "status": book_trans.status.value,
                    "translation_date": "Completed",
                }
            )

        return history

    def run_pilot_phase(self) -> bool:
        """Run pilot phase translating Ephesians as first book"""

        print("\nStarting Pilot Phase - Ephesians Translation")
        print("=" * 60)
        print("According to PLAN.md, Ephesians is the first book to be translated")
        print("to validate the translation workflow before proceeding to other books.")

        # Check if Ephesians is available
        available_books = self.parser.list_books()
        nt_books = available_books.get("nt", [])

        if "Ephesians" not in nt_books:
            print("✗ Ephesians not found in available books")
            print("Available NT books:", nt_books)
            return False

        # Translate Ephesians
        success = self.translate_book("Ephesians", "nt", ["json", "markdown"])

        if success:
            print("\n✓ Pilot phase completed successfully!")
            print(
                "Ephesians translation serves as the quality standard for subsequent books."
            )
        else:
            print("\n✗ Pilot phase failed. Workflow needs refinement.")

        return success

    def run_full_production(self, books: List[str] = None) -> bool:
        """Run full-scale production translating remaining books one at a time"""

        print("\nStarting Full-Scale Production")
        print("=" * 60)
        print("Translating remaining books one at a time using established workflow")

        # Get available books
        available_books = self.parser.list_books()
        nt_books = available_books.get("nt", [])

        # Filter books (skip already translated ones)
        translated_books = [trans.book_name for trans in self.translation_history]
        remaining_books = [book for book in nt_books if book not in translated_books]

        if not remaining_books:
            print("✓ All NT books already translated")
            return True

        # If no specific books list, translate all remaining
        if books is None:
            books_to_translate = remaining_books
        else:
            books_to_translate = [book for book in books if book in remaining_books]

        print(f"Remaining books to translate: {len(books_to_translate)}")
        print("Books:", ", ".join(books_to_translate))

        # Translate each book one at a time
        for i, book in enumerate(books_to_translate, 1):
            print(f"\nTranslating book {i}/{len(books_to_translate)}: {book}")

            success = self.translate_book(book, "nt", ["json", "markdown"])

            if not success:
                print(f"✗ Failed to translate {book}. Continuing with next book.")
                continue

            # Quality validation - compare with Ephesians baseline
            if self.translation_history:
                ephesians_quality = next(
                    (
                        t.overall_quality
                        for t in self.translation_history
                        if t.book_name == "Ephesians"
                    ),
                    0.85,
                )
                current_book_quality = self.translation_history[-1].overall_quality

                if current_book_quality < ephesians_quality * 0.9:
                    print(
                        f"⚠ Warning: {book} quality ({current_book_quality:.2f}) is significantly lower than Ephesians baseline ({ephesians_quality:.2f})"
                    )

        print(f"\n✓ Full-scale production completed!")
        return True


def main():
    """Main entry point for MABT project"""

    parser = argparse.ArgumentParser(description="MABT - Modern AI Bible Translation")
    parser.add_argument(
        "--list-books", action="store_true", help="List available books"
    )
    parser.add_argument("--translate", type=str, help="Translate a specific book")
    parser.add_argument(
        "--testament", type=str, choices=["ot", "nt"], help="Testament for translation"
    )
    parser.add_argument(
        "--pilot", action="store_true", help="Run pilot phase (Ephesians)"
    )
    parser.add_argument(
        "--production", action="store_true", help="Run full-scale production"
    )
    parser.add_argument(
        "--export-format",
        nargs="+",
        default=["json"],
        choices=["json", "markdown"],
        help="Export formats",
    )
    parser.add_argument(
        "--history", action="store_true", help="Show translation history"
    )

    args = parser.parse_args()

    # Initialize project
    try:
        project = MABTProject()
    except Exception as e:
        print(f"Failed to initialize project: {e}")
        sys.exit(1)

    # Handle commands
    if args.list_books:
        project.list_available_books()

    elif args.translate:
        if not args.testament:
            print("Error: --testament required when using --translate")
            sys.exit(1)

        success = project.translate_book(
            args.translate, args.testament, args.export_format
        )
        sys.exit(0 if success else 1)

    elif args.pilot:
        success = project.run_pilot_phase()
        sys.exit(0 if success else 1)

    elif args.production:
        success = project.run_full_production()
        sys.exit(0 if success else 1)

    elif args.history:
        history = project.get_translation_history()
        print("\nTranslation History:")
        print("=" * 40)
        for entry in history:
            print(
                f"{entry['book']} ({entry['testament']}): {entry['overall_quality']:.2f} - {entry['status']}"
            )

    else:
        # Default: show help and available books
        parser.print_help()
        print("\n")
        project.list_available_books()


if __name__ == "__main__":
    main()
