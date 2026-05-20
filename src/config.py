# Modern AI Bible Translation (MABT)
# Project Configuration

PROJECT_NAME = "MABT"
PROJECT_VERSION = "1.0.0"
SOURCE_LANGUAGE = "English"
TARGET_LANGUAGE = "English"
THEOLOGICAL_PERSPECTIVE = "Reformed"

# Source Text Paths
HEBREW_SOURCE_PATH = "source-texts/tanach/Books"
GREEK_SOURCE_PATH = "source-texts/byzantine-majority-text/tei-xml-unicode/no-accents"

# Output Paths
RAW_OUTPUT_PATH = "output/raw"
PROCESSED_OUTPUT_PATH = "output/processed"
FORMATTED_OUTPUT_PATH = "output/formatted"

# Tool Paths
PARSER_PATH = "tools/parsers"
WORKFLOW_PATH = "tools/workflow"
GLOSSARY_PATH = "tools/glossary"
VALIDATION_PATH = "tools/validation"

# Test Data
TEST_BOOKS = ["Genesis", "Psalms", "John", "Romans"]
SAMPLE_VERSES = ["1:1", "1:2", "1:3"]

# Quality Thresholds
GLOSSARY_TERMS_REQUIRED = 50
PARSING_SUCCESS_THRESHOLD = 100  # percentage
TRANSLATION_CONSISTENCY_THRESHOLD = 95  # percentage
VARIATION_THRESHOLD = 3  # percentage across books
