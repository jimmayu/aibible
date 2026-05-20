# MABT Translation Benchmark

To ensure consistency and quality across different translation models and prompt iterations, we have defined a set of "Standard Benchmark Verses." Any new translation engine or configuration must be tested against these verses to ensure it adheres to the `TRANSLATION_SPEC.md`.

## Selection Criteria
The chosen verses include:
1.  **Christological High Points**: Passages like Titus 2:13 (Granville Sharp Rule).
2.  **Poetic Complexity**: Passages that require maintaining parallelism and imagery (e.g., Psalms).
3.  **Theological Weight**: Passages involving election, sovereignty, and covenant (e.g., Romans 9).
4.  **Textual Complexity**: Passages with known textual debates (e.g., Mark 16:9-20).
5.  **Idiomatic Challenges**: Passages with cultural imagery that must be translated with appropriate footnotes.

## Benchmark Verses (Draft)
- [ ] Genesis 1:1
- [ ] Romans 9:15-18
- [ ] Titus 2:13
- [ ] Ephesians 1:3-14
- [ ] Mark 16:9 (Textual variance testing)

## Evaluation Procedure
1.  Generate translation for these verses using the current model/config.
2.  Compare against the "Gold Standard" output (manual review against spec requirements).
3.  Document discrepancies, specifically evaluating:
    - Adherence to literalness.
    - Consistency of glossary terms.
    - Proper use of italics for supplied words.
    - Quality and accuracy of footnotes.
