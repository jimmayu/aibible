#!/usr/bin/env python3
"""
Technical Glossary for MABT Project
Contains consistent English equivalents for key Hebrew and Greek terms
Based on TRANSLATION_SPEC.md requirements
"""

from typing import Dict, List, Optional


class TechnicalGlossary:
    """Technical glossary for consistent translation of key biblical terms"""

    def __init__(self):
        self.hebrew_terms: Dict[str, Dict[str, str]] = {}
        self.greek_terms: Dict[str, Dict[str, str]] = {}
        self._initialize_glossary()

    def _initialize_glossary(self):
        """Initialize the glossary with key terms from TRANSLATION_SPEC.md"""

        # Hebrew terms
        self.hebrew_terms = {
            "חסד": {
                "english": "steadfast love",
                "notes": "Key covenant term; avoid 'lovingkindness' or 'mercy'",
                "frequency": "high",
            },
            "צדקה": {
                "english": "righteousness",
                "notes": "Legal/forensic righteousness; avoid 'justice' unless context demands",
                "frequency": "high",
            },
            "בשר": {
                "english": "flesh",
                "notes": "Physical human nature; avoid 'sinful nature' or interpretive expansions",
                "frequency": "high",
            },
            "אמונה": {
                "english": "faith",
                "notes": "Trust, belief, faithfulness; context-dependent",
                "frequency": "high",
            },
            "יְהוָה": {
                "english": "LORD",
                "notes": "Rendered in small caps; personal name of God",
                "frequency": "very_high",
            },
            "אֱלֹהִים": {
                "english": "God",
                "notes": "Generic term for deity; use 'God Most High' for emphasis",
                "frequency": "very_high",
            },
            "מָשִׁיחַ": {
                "english": "Messiah",
                "notes": "Anointed one; translate as 'Christ' in NT context",
                "frequency": "medium",
            },
            "תּוֹרָה": {
                "english": "law",
                "notes": "Instruction, teaching; can be 'the Law' or 'law' depending on context",
                "frequency": "high",
            },
            "חַיִּים": {
                "english": "life",
                "notes": "Physical and spiritual life; eternal life in theological context",
                "frequency": "high",
            },
            "לֵבָב": {
                "english": "heart",
                "notes": "Mind, will, emotions; center of human existence",
                "frequency": "high",
            },
        }

        # Greek terms
        self.greek_terms = {
            "δικαιοσύνη": {
                "english": "righteousness",
                "notes": "Righteousness, justice; key theological term",
                "frequency": "very_high",
            },
            "πίστις": {
                "english": "faith",
                "notes": "Trust, belief, faithfulness; avoid 'faithfulness' unless context clearly indicates reliability",
                "frequency": "very_high",
            },
            "σαρξ": {
                "english": "flesh",
                "notes": "Physical human nature; avoid 'sinful nature' or interpretive expansions",
                "frequency": "very_high",
            },
            "χάρις": {
                "english": "grace",
                "notes": "Unmerited favor, kindness",
                "frequency": "very_high",
            },
            "ἀγάπη": {
                "english": "love",
                "notes": "Selfless, sacrificial love; distinguish from φιλία (friendship)",
                "frequency": "very_high",
            },
            "κύριος": {
                "english": "Lord",
                "notes": "Master, Lord; use 'LORD' (small caps) for YHWH references",
                "frequency": "very_high",
            },
            "Χριστός": {
                "english": "Christ",
                "notes": "Anointed one, Messiah; use 'Christ' consistently",
                "frequency": "very_high",
            },
            "σωτήρ": {
                "english": "Savior",
                "notes": "Deliverer, rescuer",
                "frequency": "medium",
            },
            "ἐκκλησία": {
                "english": "church",
                "notes": "Assembly, congregation; can be 'the church' or 'church'",
                "frequency": "high",
            },
            "βασιλεία": {
                "english": "kingdom",
                "notes": "Reign, rule, domain; 'kingdom of God' or 'kingdom of heaven'",
                "frequency": "high",
            },
            "διδασκαλία": {
                "english": "teaching",
                "notes": "Instruction, doctrine",
                "frequency": "medium",
            },
            "ἡγέμων": {
                "english": "leader",
                "notes": "Ruler, commander",
                "frequency": "low",
            },
            "οἶκος": {
                "english": "house",
                "notes": "Household, family, building",
                "frequency": "medium",
            },
            "υἱοθεσία": {
                "english": "adoption as sons",
                "notes": "Preserve legal weight of heirship in Roman context",
                "frequency": "medium",
            },
            "μυστήριον": {
                "english": "mystery",
                "notes": "Sacred secret, revealed truth (not a puzzle); require clarifying footnote",
                "frequency": "medium",
            },
            "πλήρωμα": {
                "english": "fullness",
                "notes": "Reflect organic union of the church with Christ",
                "frequency": "medium",
            },
            "ἀνακεφαλαιώσασθαι": {
                "english": "to sum up",
                "notes": "Bringing everything under one head (kephalē)",
                "frequency": "low",
            },
            "ἐκληρώθημεν": {
                "english": "claimed as His possession",
                "notes": "Passive nuance of being made an inheritance for God",
                "frequency": "low",
            },
            "ἀρραβών": {
                "english": "earnest",
                "notes": "Legal/commercial term for a guarantee or down payment",
                "frequency": "low",
            },
        }

    def get_hebrew_translation(self, term: str) -> Optional[str]:
        """Get English translation for Hebrew term"""
        entry = self.hebrew_terms.get(term)
        return entry["english"] if entry else None

    def get_greek_translation(self, term: str) -> Optional[str]:
        """Get English translation for Greek term"""
        entry = self.greek_terms.get(term)
        return entry["english"] if entry else None

    def get_hebrew_entry(self, term: str) -> Optional[Dict[str, str]]:
        """Get complete Hebrew term entry"""
        return self.hebrew_terms.get(term)

    def get_greek_entry(self, term: str) -> Optional[Dict[str, str]]:
        """Get complete Greek term entry"""
        return self.greek_terms.get(term)

    def add_hebrew_term(
        self, term: str, english: str, notes: str = "", frequency: str = "medium"
    ):
        """Add a new Hebrew term to the glossary"""
        self.hebrew_terms[term] = {
            "english": english,
            "notes": notes,
            "frequency": frequency,
        }

    def add_greek_term(
        self, term: str, english: str, notes: str = "", frequency: str = "medium"
    ):
        """Add a new Greek term to the glossary"""
        self.greek_terms[term] = {
            "english": english,
            "notes": notes,
            "frequency": frequency,
        }

    def get_all_hebrew_terms(self) -> Dict[str, str]:
        """Get all Hebrew terms with their English translations"""
        return {term: entry["english"] for term, entry in self.hebrew_terms.items()}

    def get_all_greek_terms(self) -> Dict[str, str]:
        """Get all Greek terms with their English translations"""
        return {term: entry["english"] for term, entry in self.greek_terms.items()}

    def get_high_frequency_terms(self) -> Dict[str, Dict[str, str]]:
        """Get high frequency terms from both languages"""
        high_freq = {}

        for term, entry in self.hebrew_terms.items():
            if entry.get("frequency") in ["high", "very_high"]:
                high_freq[f"HEBREW_{term}"] = entry

        for term, entry in self.greek_terms.items():
            if entry.get("frequency") in ["high", "very_high"]:
                high_freq[f"GREEK_{term}"] = entry

        return high_freq

    def validate_consistency(self, term: str, proposed_translation: str) -> bool:
        """Validate if a proposed translation matches glossary requirements"""
        # Check Hebrew terms
        if term in self.hebrew_terms:
            return self.hebrew_terms[term]["english"] == proposed_translation

        # Check Greek terms
        if term in self.greek_terms:
            return self.greek_terms[term]["english"] == proposed_translation

        # Term not in glossary, allow translation
        return True

    def export_glossary(self, format_type: str = "json") -> str:
        """Export glossary in specified format"""
        if format_type == "json":
            import json

            return json.dumps(
                {"hebrew_terms": self.hebrew_terms, "greek_terms": self.greek_terms},
                indent=2,
                ensure_ascii=False,
            )

        elif format_type == "markdown":
            md_content = "# MABT Technical Glossary\n\n"
            md_content += "## Hebrew Terms\n\n"

            for term, entry in self.hebrew_terms.items():
                md_content += f"### {term}\n"
                md_content += f"**English:** {entry['english']}\n"
                if entry["notes"]:
                    md_content += f"**Notes:** {entry['notes']}\n"
                md_content += f"**Frequency:** {entry['frequency']}\n\n"

            md_content += "## Greek Terms\n\n"

            for term, entry in self.greek_terms.items():
                md_content += f"### {term}\n"
                md_content += f"**English:** {entry['english']}\n"
                if entry["notes"]:
                    md_content += f"**Notes:** {entry['notes']}\n"
                md_content += f"**Frequency:** {entry['frequency']}\n\n"

            return md_content

        else:
            raise ValueError(f"Unsupported format: {format_type}")


def create_test_glossary() -> TechnicalGlossary:
    """Create and test the glossary"""
    glossary = TechnicalGlossary()

    print("MABT Technical Glossary Test")
    print("=" * 40)

    # Test basic translations
    print(f"Hebrew 'חסד' -> {glossary.get_hebrew_translation('חסד')}")
    print(f"Greek 'δικαιοσύνη' -> {glossary.get_greek_translation('δικαιοσύνη')}")

    # Test consistency validation
    print(f"\nConsistency test:")
    print(
        f"חסד -> 'steadfast love': {glossary.validate_consistency('חסד', 'steadfast love')}"
    )
    print(f"חסד -> 'mercy': {glossary.validate_consistency('חסד', 'mercy')}")

    # Test high frequency terms
    high_freq = glossary.get_high_frequency_terms()
    print(f"\nHigh frequency terms: {len(high_freq)}")
    for term_key, entry in list(high_freq.items())[:5]:
        print(f"  {term_key}: {entry['english']}")

    # Test export
    print(f"\nGlossary export test:")
    json_export = glossary.export_glossary("json")
    print(f"JSON export length: {len(json_export)} characters")

    return glossary


if __name__ == "__main__":
    create_test_glossary()
