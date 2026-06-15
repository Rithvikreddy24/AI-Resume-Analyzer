# Resume Analyzer

An AI-powered Streamlit app that extracts text from PDF resumes, evaluates fit for a target job role using Google Gemini, and recommends actionable steps to close skill gaps.

## Features

- **PDF upload & text extraction** — Upload a resume PDF and view the raw extracted text via `pdfplumber`.
- **ATS scoring** — Gemini returns an ATS compatibility score (0–100) shown as a progress bar.
- **Skill gap analysis** — Matched and missing skills displayed as colored badges in two columns.
- **AI summary** — A concise fit assessment shown in an info box.
- **Actionable suggestions** — A second Gemini call generates 3 recommendations (courses, certifications, or projects) based on missing skills, shown as an expandable numbered list.
- **Sample job roles** — Sidebar dropdown with presets: Software Engineer, Data Analyst, and DevOps.

## Setup

### Prerequisites

- Python 3.10+
- A [Google AI Studio](https://aistudio.google.com/) API key

### Installation

1. Clone or download this repository.

2. Create and activate a virtual environment (optional but recommended):

   ```bash
   python -m venv venv
   # Windows
   venv\Scripts\activate
   # macOS / Linux
   source venv/bin/activate
   ```

3. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

4. Set your Google API key using one of the following:

   **Environment variable**

   ```bash
   # Windows (PowerShell)
   $env:GOOGLE_API_KEY = "your-api-key-here"

   # macOS / Linux
   export GOOGLE_API_KEY="your-api-key-here"
   ```

   **Streamlit secrets** — create `.streamlit/secrets.toml`:

   ```toml
   GOOGLE_API_KEY = "your-api-key-here"
   ```

5. Run the app:

   ```bash
   streamlit run resume_analyzer.py
   ```

6. Open the URL shown in the terminal (typically `http://localhost:8501`).

## Usage

1. Upload a PDF resume.
2. Select a sample job role from the sidebar or enter a custom target role.
3. Click **Analyze** to view your ATS score, skill breakdown, summary, and improvement suggestions.

## Screenshot

<!-- Replace the placeholder below with an actual screenshot after running the app -->
![Resume Analyzer screenshot](docs/screenshot.png)

> **Note:** Add a screenshot by saving an image as `docs/screenshot.png` in the project root.

## Project Structure

```
.
├── resume_analyzer.py   # Streamlit application
├── requirements.txt     # Python dependencies
└── README.md
```

## Tech Stack

- [Streamlit](https://streamlit.io/) — Web UI
- [pdfplumber](https://github.com/jsvine/pdfplumber) — PDF text extraction
- [Google Gemini API](https://ai.google.dev/) — Resume analysis and suggestions
