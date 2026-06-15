import io

import pdfplumber
import streamlit as st

st.set_page_config(page_title="Resume Analyzer", page_icon="📄", layout="wide")

st.title("Resume Analyzer")
st.write("Upload a PDF resume to extract and view its raw text.")

uploaded_file = st.file_uploader("Choose a PDF file", type=["pdf"])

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
        st.text_area("Raw text", full_text, height=500)
    else:
        st.warning("No text could be extracted from this PDF.")
