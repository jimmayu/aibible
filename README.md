# Modern AI Bible Translation (MABT)

A 100% free and open, essentially literal Bible translation project designed for academic and devotional use.

## Project Goal
To produce an accurate, transparent, and reverent translation of the Bible using a structured, reproducible AI-assisted methodology, prioritizing grammatical-historical exegesis.

## Features
- **Essentially Literal**: Prioritizes word-for-word fidelity.
- **Theologically Grounded**: Reformed theological perspective, ensuring the faith emerges from the text.
- **Reproducible Workflow**: Automated translation pipelines with auditable rationale.
- **Open licensing**: MIT for code; CC0 1.0 for translation text and content.

## Directory Structure
- `/docs`: Project documentation and translation specifications.
- `/src`: Placeholder for the translation pipeline, which is being rebuilt. Historical scripts remain in git history.
- `/data`: Source texts (Hebrew/Greek) and translated outputs.
- `/tests`: Benchmarks and verification scripts for model evaluation.
- `/website`: The static site for hosting the translation.

## Getting Started
1. **Prerequisites**: Install [Hugo (Extended Edition)](https://gohugo.io/installation/) and [Node.js](https://nodejs.org/).
2. **Install Dependencies**:
   ```bash
   cd website
   npm install
   ```
3. **Running the Website**:
   ```bash
   npm start
   ```
4. **Building for Production**:
   ```bash
   npm run build
   ```

## Contributing
Please see `CONTRIBUTING.md` for guidelines.

## License
- **Code** is licensed under the MIT License. See `LICENSE`.
- **Translation text and content** are dedicated under CC0 1.0 Universal. See `LICENSE-CONTENT`.
- **Third-party source texts** keep their original terms. See `LICENSE-DATA.md`.
