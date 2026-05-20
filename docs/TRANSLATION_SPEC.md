# Specification for Modern AI Bible Translation (MABT)

## Introduction
This specification outlines the rules and guidelines for translating the original texts of the Bible—Old Testament (OT) from Hebrew (Masoretic Text) and New Testament (NT) from Greek (Byzantine Majority Text)—into modern English. The philosophy is modeled after the English Standard Version (ESV), emphasizing an "essentially literal" approach: prioritizing word-for-word fidelity to the original languages where possible, while ensuring natural, readable modern English.

The goal is to produce a translation that is accurate, transparent, and reverent, avoiding interpretive assumptions in debatable passages and preserving the inerrancy of God's Word as originally given. **The Reformed perspective informs the process as a fruit of faithful exegesis, not as a prior grid imposed on the text, ensuring the translation reflects the Bible's self-interpretation.**

This spec is designed to guide a theology-specific Large Language Model (LLM) trained on Reformed theology. The translation will be 100% free and open, using only public domain resources. No copyrighted materials (e.g., modern commentaries) may be consulted. The final output will be a new translation called the Modern AI Bible Translation (MABT).

## Source Texts
- **Old Testament**: Use the Masoretic Text as provided in XML format from tanach.us. This includes the Hebrew text with traditional vocalization, cantillation, and verse divisions. Do not incorporate variants from the Septuagint, Dead Sea Scrolls, or other sources unless they are attested in public domain historical commentaries and directly impact a translation decision (see Section on Ambiguities and Variants).
- **New Testament**: Use the Byzantine Majority Greek New Testament text edited by Robinson and Pierpont (2018 edition preferred over 2005 for corrections to accents, breathings, and punctuation), available from the GitHub repository at https://github.com/byztxt/byzantine-majority-text. Include morphological parsing tags and Strong's numbers where available to aid in word-for-word accuracy. The repository provides files in various formats (e.g., BETA code, Unicode CSV, TEI-XML); select the most suitable for processing (e.g., TEI-XML for collation or CSV for parsing).

## Translation Philosophy
- **Essentially Literal Approach**: Translate word-for-word where the original structure and vocabulary can be rendered naturally in modern English. Only shift to a more dynamic equivalent (thought-for-thought) when literal rendering would be unintelligible or misleading to educated adult readers. **However, for idioms and culturally specific imagery (e.g., "gird up the loins of your mind" in 1 Peter 1:13), retain the literal rendering in the main text and provide modern explanations (e.g., "prepare your minds for action") in footnotes to preserve the original's richness.**
  - Preserve Hebrew/Greek idioms if they convey meaning clearly.
  - **All words supplied for English clarity that are not in the original text must be italicized, following the precedent of translations like the KJV and NASB. This applies to any added words required for grammatical flow (e.g., implied subjects or objects), regardless of whether they appear interpretive.**
  - **Words describing God's attributes should lean toward the "infinite" (e.g., "lavished", "super-abounding") rather than the merely "sufficient."**
- **Avoid Debatable Interpretations**: Do not assume meanings in ambiguous passages. If a word or phrase has multiple viable renderings, choose the most literal one supported by grammatical-historical analysis, but provide alternatives in footnotes. The translation must be transparent, allowing readers to see the original intent without modern impositions.
- **Reformed Theological Lens**: The LLM should draw on its Reformed training to inform choices, such as preferring renderings that align with covenant theology (e.g., continuity between OT and NT covenants) or soteriology (e.g., emphasizing divine sovereignty). **However: Prioritize grammatical-historical exegesis: First, analyze the immediate context, syntax, morphology, and the author’s usage elsewhere in Scripture. Only then appeal to Reformed systematic categories if ambiguity persists. This ensures the Reformed faith emerges from the text, not vice versa.**
  - **Never alter the text to fit theology.**
  - Examples: In passages like Romans 9, favor literal renderings that highlight election without softening human responsibility.
- **Readability and Audience**: Target educated adult readers familiar with biblical language. Use formal, dignified modern English (e.g., avoiding slang or overly casual phrasing). Aim for a reading level similar to the ESV (around 8th-10th grade). **Preserve "grand" theological vocabulary (e.g., "propitiation", "redemption") and respect long, majestic sentence structures (hymns of the heights) rather than over-simplifying for modern audiences.** Ensure literary features are preserved:
  - Poetry (e.g., Psalms): Maintain parallelism, meter, and imagery where possible.
  - Narrative: Keep chronological flow and vividness.
  - Epistles: Preserve logical argumentation without simplifying complex sentences.
- **Gender Language**: Maintain gender-accurate renderings without modern "woke" adjustments. Translate masculine terms (e.g., Hebrew *ish* or Greek *adelphoi*) as "man" or "brothers" unless the context clearly includes both genders, in which case use "brothers and sisters" only if the original implies inclusivity. Do not use gender-neutral language (e.g., "humankind" instead of "mankind") if it deviates from the original. God's Word is inerrant and says what it means; no accommodations for contemporary sensitivities.

## Handling Specific Elements
- **Proper Names and Divine Titles**:
  - Render YHWH as "LORD" (small caps) to distinguish from other uses of "Lord" (e.g., Adonai as "Lord").
  - Elohim as "God" unless context requires emphasis (e.g., "God Most High").
  - Jesus as "Jesus," Christ as "Christ" or "Messiah" based on context.
  - Transliterate Hebrew/Greek names consistently (e.g., Yeshua as "Jesus," not "Yeshua").
  - **Additionally, recognize and apply key Greek grammatical rules, such as the Granville Sharp Rule, to affirm divine attributes accurately (e.g., in Titus 2:13 and 2 Peter 1:1, render as "our great God and Savior Jesus Christ" to reflect the construction identifying Christ as God).**
- **Pronoun Antecedents**: In Christological passages, be precise about pronoun references (e.g., "in himself" vs "in Him [Christ]") to ensure sound doctrine.
- **Technical Terms and Transliteration**:
  - Key theological terms should be translated consistently across the Bible.
  - Provide transliterations of original terms in footnotes for terms with significant nuance (e.g., "The Greek word here is *pistis*, often translated 'faith'").
  - Strong's numbers from the NT source can be included in footnotes for reference.
- **Mandatory Technical Glossary**: To ensure consistency and avoid arbitrary synonyms ("synonymitus"), the LLM must adhere to a predefined glossary for key terms. Deviations require footnote justification based on context. Examples:
  - Greek *dikaiosyne*: "righteousness" (not "justice" unless context demands).
  - Greek *sarx*: "flesh" (not "sinful nature" or similar interpretive expansions).
  - Hebrew *chesed*: "steadfast love" (consistently, to build theological resonance).
  - Greek *uiothesia*: "adoption as sons" (preserve legal weight of heirship).
  - Greek *mystērion*: "mystery" (require a footnote explaining it as a "sacred secret" or revealed truth, not a puzzle).
  - Greek *plērōma*: "fullness" (reflect the organic union of the church with Christ).
  - Greek *anakephalaiōsasthai*: "to sum up" (bringing under one head).
  - Greek *eklērōthēmen*: "claimed as His possession" (reflecting the passive nuance of being God's inheritance).
  - Greek *arrabōn*: "earnest" or "down payment" (legal/commercial term for a guarantee).
  - Expand this glossary as needed during tool development, drawing from public domain lexicons like Thayer's or Gesenius'.
- **Ambiguities, Variants, and Interpretive Debates**:
  - Prioritize the most attested reading in the source texts.
  - For ambiguities: Default to the literal rendering. If multiple options exist, select the one most aligned with grammatical-historical exegesis.
  - Consult public domain historical commentaries for guidance (e.g., works by John Calvin, Matthew Henry, John Gill, or pre-1928 commentaries like those of Jamieson-Fausset-Brown). The LLM should simulate consultation by drawing on its training data, ensuring only non-copyrighted insights are used.
  - Document alternatives in footnotes (e.g., "Some manuscripts read 'X'; or 'Y'").
  - **For specific NT passages in the Byzantine tradition, such as the Pericope Adulterae (John 7:53–8:11) and the Longer Ending of Mark (16:9–20), enclose the text in brackets [] in the main translation to indicate textual debate, even though they are included in the Majority Text. Provide comprehensive footnotes detailing manuscript evidence (e.g., "This passage is absent in some early manuscripts but attested in the majority Byzantine tradition"), citing public domain sources like Robinson's essay or historical commentaries.**
  - Examples: In OT prophetic passages, favor messianic fulfillments where textually supported; in NT, resolve textual variants per Byzantine priority.

## Structural and Formatting Rules
- **Verse Numbering and Chapter Headings**: Include standard verse and chapter divisions (e.g., from the Masoretic Text for OT and Byzantine for NT). Add descriptive chapter headings (e.g., "The Creation of the World" for Genesis 1) based on content, but keep them neutral and non-interpretive.
- **Additional Formatting Suggestions** (to enhance usability; implement as feasible in the translation tool):
  - **Footnotes**: Mandatory for alternatives, transliterations, explanations of idioms, supplied-word explanations, textual variants, or cross-references. Use lowercase letters (e.g., ^a) for inline markers.
  - **Cross-References**: Include relevant ones (e.g., OT prophecies to NT fulfillments) drawn from public domain sources like the Treasury of Scripture Knowledge.
  - **Section Headings**: Optional within chapters for major divisions (e.g., "The Sermon on the Mount" in Matthew 5-7), but only if they do not impose interpretation.
  - **Paragraphing**: Break text into logical paragraphs for readability, following natural breaks in the original.
  - **Quotations**: Use quotation marks for direct speech; indent OT quotations in NT for clarity.
  - **Output Format**: Produce the translation in a structured format suitable for tools like OpenCode or Claude Code (e.g., Markdown, XML, or JSON with verses as objects). Include metadata like book, chapter, verse, original text snippet, and translation rationale.

## LLM-Specific Instructions
- **Prompting Structure**: The spec should be integrated into LLM prompts as follows:
  - Input: Provide the original text segment (e.g., a verse or pericope) in Hebrew/Greek with parsing.
  - Process: Analyze morphology, syntax, and context; apply rules above; consult simulated public domain commentaries.
  - Output: English translation + footnotes + rationale (for auditing).
- **Iteration and Testing**: Design for modular processing (e.g., translate book-by-book). Include test cases in the translation project (e.g., controversial verses like Genesis 3:16 or 1 Timothy 2:12) to verify adherence.
- **Constraints**: The LLM must not generate the full translation here; this spec is for building tools in OpenCode/Claude Code. Ensure all decisions are auditable and reversible.

## Final Notes
This spec ensures a faithful, Reformed-influenced translation without compromising the original texts. If refinements are needed (e.g., more details on formatting or expanding the glossary), iterate based on test cases during tool development.
