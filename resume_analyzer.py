import io
import json
import os

import google.generativeai as genai
import pdfplumber
import streamlit as st

st.set_page_config(page_title="Resume Analyzer", page_icon="📄", layout="wide")

ANALYSIS_SCHEMA = {
    "type": "object",
    "properties": {
        "ats_score": {
            "type": "integer",
            "description": "ATS compatibility score from 0 to 100",
        },
        "matched_skills": {
            "type": "array",
            "items": {"type": "string"},
            "description": "Skills from the resume that match the target role",
        },
        "missing_skills": {
            "type": "array",
            "items": {"type": "string"},
            "description": "Important skills for the role that are absent from the resume",
        },
        "summary": {
            "type": "string",
            "description": "Brief overall assessment of resume fit for the role",
        },
    },
    "required": ["ats_score", "matched_skills", "missing_skills", "summary"],
}

SUGGESTIONS_SCHEMA = {
    "type": "object",
    "properties": {
        "suggestions": {
            "type": "array",
            "description": "Exactly 3 actionable suggestions to address missing skills",
            "items": {
                "type": "object",
                "properties": {
                    "title": {
                        "type": "string",
                        "description": "Short name of the course, certification, or project",
                    },
                    "type": {
                        "type": "string",
                        "enum": ["course", "certification", "project"],
                        "description": "Kind of recommendation",
                    },
                    "detail": {
                        "type": "string",
                        "description": "Actionable steps, resources, and expected outcomes",
                    },
                },
                "required": ["title", "type", "detail"],
            },
            "minItems": 3,
            "maxItems": 3,
        }
    },
    "required": ["suggestions"],
}

SAMPLE_ROLES = ["Software Engineer", "Data Analyst", "DevOps"]


def render_sidebar() -> None:
    with st.sidebar:
        st.title("Resume Analyzer")
        st.markdown(
            """
            **How to use**

            1. Upload a PDF resume in the main panel.
            2. Pick a sample job role below or edit the target role field.
            3. Click **Analyze** to get your ATS score, skill gaps, and suggestions.
            """
        )
        st.selectbox("Sample Job Role", SAMPLE_ROLES, key="sample_role")


def sync_job_role_from_sample() -> None:
    if "job_role" not in st.session_state:
        st.session_state.job_role = st.session_state.sample_role

    if st.session_state.get("_prev_sample") != st.session_state.sample_role:
        st.session_state.job_role = st.session_state.sample_role
        st.session_state._prev_sample = st.session_state.sample_role


def get_api_key() -> str | None:
    if "GOOGLE_API_KEY" in st.secrets:
        return st.secrets["GOOGLE_API_KEY"]
    return os.environ.get("GOOGLE_API_KEY")


def get_model() -> genai.GenerativeModel:
    api_key = get_api_key()
    if not api_key:
        raise ValueError(
            "Google API key not found. Set the GOOGLE_API_KEY environment variable "
            "or add it to .streamlit/secrets.toml."
        )
    genai.configure(api_key=api_key)
    return genai.GenerativeModel("gemini-2.0-flash")


def analyze_resume(resume_text: str, job_role: str) -> dict:
    model = get_model()

    prompt = f"""You are an expert resume reviewer and ATS (Applicant Tracking System) analyst.

Analyze the following resume for the target job role and return a JSON object with:
- ats_score: integer from 0 to 100 indicating how well the resume would perform in an ATS for this role
- matched_skills: list of skills present in the resume that are relevant to the role
- missing_skills: list of important skills for the role that are missing or weak in the resume
- summary: a concise paragraph summarizing the candidate's fit for the role

Target Job Role: {job_role}

Resume:
{resume_text}"""

    response = model.generate_content(
        prompt,
        generation_config=genai.GenerationConfig(
            response_mime_type="application/json",
            response_schema=ANALYSIS_SCHEMA,
        ),
    )

    return parse_analysis_response(response.text)


def parse_analysis_response(raw: str | dict) -> dict:
    data = raw if isinstance(raw, dict) else json.loads(raw)

    for key in ("ats_score", "matched_skills", "missing_skills", "summary"):
        if key not in data:
            raise ValueError(f"Gemini response missing required field: {key}")

    data["ats_score"] = max(0, min(100, int(data["ats_score"])))
    data["matched_skills"] = [str(s) for s in data["matched_skills"]]
    data["missing_skills"] = [str(s) for s in data["missing_skills"]]
    data["summary"] = str(data["summary"])

    return data


def get_skill_suggestions(missing_skills: list[str], job_role: str) -> list[dict]:
    model = get_model()
    skills_list = ", ".join(missing_skills) if missing_skills else "None identified"

    prompt = f"""You are a career coach helping a candidate improve their resume for a target role.

Based on the missing skills below, return exactly 3 actionable suggestions. Each suggestion must be one of:
- course: a specific online course or learning path
- certification: a recognized certification to pursue
- project: a hands-on portfolio project to build

Make each suggestion practical, specific, and directly relevant to closing skill gaps for the role.

Target Job Role: {job_role}
Missing Skills: {skills_list}"""

    response = model.generate_content(
        prompt,
        generation_config=genai.GenerationConfig(
            response_mime_type="application/json",
            response_schema=SUGGESTIONS_SCHEMA,
        ),
    )

    return parse_suggestions_response(response.text)


def parse_suggestions_response(raw: str | dict) -> list[dict]:
    data = raw if isinstance(raw, dict) else json.loads(raw)

    if "suggestions" not in data:
        raise ValueError("Gemini response missing required field: suggestions")

    suggestions = []
    for item in data["suggestions"]:
        if not all(key in item for key in ("title", "type", "detail")):
            raise ValueError("Each suggestion must include title, type, and detail")
        suggestions.append(
            {
                "title": str(item["title"]),
                "type": str(item["type"]),
                "detail": str(item["detail"]),
            }
        )

    return suggestions


def render_skill_badges(skills: list[str], bg: str, color: str) -> str:
    if not skills:
        return "<p><em>None identified.</em></p>"

    badges = "".join(
        f'<span style="display:inline-block;background:{bg};color:{color};'
        f'padding:0.35rem 0.75rem;margin:0.25rem;border-radius:999px;'
        f'font-size:0.875rem;font-weight:500;">{skill}</span>'
        for skill in skills
    )
    return f'<div style="line-height:2.2;">{badges}</div>'


def display_analysis_results(result: dict) -> None:
    score = result["ats_score"]

    st.subheader("Analysis Results")
    st.markdown(f"**ATS Score: {score}/100**")
    st.progress(score / 100)

    col1, col2 = st.columns(2)
    with col1:
        st.markdown("**Matched Skills**")
        st.markdown(
            render_skill_badges(result["matched_skills"], "#d1fae5", "#065f46"),
            unsafe_allow_html=True,
        )
    with col2:
        st.markdown("**Missing Skills**")
        st.markdown(
            render_skill_badges(result["missing_skills"], "#fee2e2", "#991b1b"),
            unsafe_allow_html=True,
        )

    st.info(result["summary"])


def display_suggestions(suggestions: list[dict]) -> None:
    st.subheader("Actionable Suggestions")
    type_labels = {
        "course": "Course",
        "certification": "Certification",
        "project": "Project",
    }

    for index, suggestion in enumerate(suggestions, start=1):
        kind = type_labels.get(suggestion["type"], suggestion["type"].title())
        with st.expander(f"{index}. {suggestion['title']} — {kind}"):
            st.write(suggestion["detail"])


st.title("Resume Analyzer")
st.write("Upload a PDF resume to extract and analyze it against a target job role.")

render_sidebar()
sync_job_role_from_sample()

uploaded_file = st.file_uploader("Choose a PDF file", type=["pdf"])

full_text = ""
if uploaded_file is not None:
    pdf_bytes = uploaded_file.read()
    extracted_text = []

    with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text()
            if page_text:
                extracted_text.append(page_text)

    full_text = "\n\n".join(extracted_text)

    if full_text.strip():
        st.subheader("Extracted Text")
        st.text_area("Raw text", full_text, height=400, disabled=True)
    else:
        st.warning("No text could be extracted from this PDF.")

st.text_input(
    "Target Job Role",
    placeholder="e.g. Senior Data Scientist",
    key="job_role",
)

if st.button("Analyze", type="primary"):
    if not full_text.strip():
        st.error("Please upload a PDF with extractable text first.")
    elif not st.session_state.job_role.strip():
        st.error("Please enter a target job role.")
    else:
        try:
            with st.spinner("Analyzing resume with Gemini..."):
                result = analyze_resume(full_text, st.session_state.job_role.strip())

            display_analysis_results(result)

            with st.spinner("Generating skill-building suggestions..."):
                suggestions = get_skill_suggestions(
                    result["missing_skills"], st.session_state.job_role.strip()
                )

            display_suggestions(suggestions)

        except ValueError as exc:
            st.error(str(exc))
        except Exception as exc:
            st.error(f"Analysis failed: {exc}")
