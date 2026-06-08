import streamlit as st
import os
import json
import re
import io
from pathlib import Path
from datetime import datetime

# ── Page config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Journal Article Summariser",
    page_icon="📚",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Custom CSS ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Playfair+Display:wght@400;700&family=Source+Sans+3:wght@300;400;600&display=swap');

html, body, [class*="css"] { font-family: 'Source Sans 3', sans-serif; }
h1, h2, h3 { font-family: 'Playfair Display', serif !important; }

.main-header {
    background: linear-gradient(135deg, #1a1a2e 0%, #16213e 50%, #0f3460 100%);
    padding: 2rem 2.5rem;
    border-radius: 12px;
    margin-bottom: 2rem;
    border-left: 5px solid #e94560;
}
.main-header h1 { color: #ffffff !important; font-size: 2.2rem; margin: 0; }
.main-header p  { color: #a8b2d8; margin: 0.4rem 0 0 0; font-size: 1rem; }

.section-card {
    background: #f8f9fc;
    border: 1px solid #e2e8f0;
    border-radius: 10px;
    padding: 1.2rem 1.5rem;
    margin-bottom: 1rem;
}
.section-label {
    font-weight: 600; color: #0f3460; font-size: 0.85rem;
    text-transform: uppercase; letter-spacing: 0.05em; margin-bottom: 0.4rem;
}
.section-content { color: #2d3748; line-height: 1.7; white-space: pre-wrap; }

.paper-meta {
    color: #718096; font-size: 0.9rem; margin-bottom: 1rem;
    padding-bottom: 0.8rem; border-bottom: 1px solid #edf2f7;
}

.stButton > button {
    background: linear-gradient(135deg, #0f3460, #16213e) !important;
    color: white !important; border: none !important;
    border-radius: 8px !important;
    font-family: 'Source Sans 3', sans-serif !important;
    font-weight: 600 !important; padding: 0.5rem 1.5rem !important;
}
.stButton > button:hover {
    background: linear-gradient(135deg, #e94560, #c62a47) !important;
    transform: translateY(-1px) !important;
    box-shadow: 0 4px 12px rgba(233,69,96,0.3) !important;
}
div[data-testid="stExpander"] { border: 1px solid #e2e8f0 !important; border-radius: 10px !important; }
</style>
""", unsafe_allow_html=True)

# ── Original prompt from notebook ─────────────────────────────────────────────
_PROMPT = (
    "You are a senior academic researcher with expertise in systematic literature reviews. "
    "Your task is to carefully read the journal article provided and extract structured information "
    "with precision and depth. Follow the instructions for each field strictly.\n\n"

    "OUTPUT FORMAT: Return a single valid JSON object only. No markdown, no code fences, no extra text.\n\n"

    "QUALITY STANDARDS:\n"
    "- Every narrative field must be 200-400 words. Do NOT give one-liners or bullet points for narrative fields.\n"
    "- Be faithful to the source. Do not invent, infer, or pad content not present in the article.\n"
    "- Use academic language consistent with the article's own register.\n"
    "- If a field is genuinely absent, write exactly: Not found in article.\n\n"

    "FIELDS TO EXTRACT:\n\n"

    "title: The full, exact title of the article as it appears in the document.\n\n"

    "authors: JSON array of author full names as listed. Example: [\"Jane A. Smith\", \"Ali Hassan\"].\n\n"

    "year: Four-digit publication year. If not stated, write Unknown.\n\n"

    "keywords: JSON array of 8-12 topic keywords. Use the article's own keywords if listed; "
    "otherwise derive them from the major themes.\n\n"

    "background: 200-400 words covering: (1) the broad field or discipline this study belongs to, "
    "(2) the specific context or setting that motivated the research, (3) why this topic is important "
    "or timely, and (4) what gap or need this study addresses. Write as flowing prose paragraphs.\n\n"

    "problem_statement: 150-300 words articulating the precise research problem. Answer: What specific "
    "issue, gap, contradiction, or phenomenon did the authors identify as requiring investigation? "
    "Include any explicit problem statement quoted or paraphrased from the article. "
    "Distinguish the problem statement from the research objectives.\n\n"

    "literature_review: 6-10 bullet points summarising key related works cited by the authors. "
    "Format each as: - Author(s) (Year): [title or topic] - [2-3 sentence summary of their contribution "
    "and how it relates to this study]. Cover theoretical foundations, prior empirical work, and "
    "conflicting or complementary findings.\n\n"

    "objectives: 150-300 words listing ALL research objectives, aims, and research questions stated "
    "in the article. Number each objective if multiple exist. Include sub-questions where stated. "
    "Distinguish primary from secondary objectives if the authors do so.\n\n"

    "theoretical_framework: 200-350 words describing: (1) the name of the theory, model, or framework, "
    "(2) its origin and key proponents, (3) its core tenets or constructs as used in this study, and "
    "(4) how and why the authors applied it. If multiple frameworks are used, cover each. "
    "Write Not explicitly stated only if truly absent after careful reading.\n\n"

    "methods: 300-450 words. Structure your response with clearly labelled sub-sections:\n"
    "RESEARCH DESIGN: State the paradigm (qualitative/quantitative/mixed), design type "
    "(e.g. experimental, quasi-experimental, survey, case study, ethnography, systematic review), "
    "and overall methodological approach.\n"
    "STUDY SETTING & CONTEXT: Describe where and when the study was conducted, including "
    "geographic location, institutional setting, time period, and any relevant contextual factors.\n"
    "SAMPLE / PARTICIPANTS / DATASET: Provide full details - total sample size, "
    "population characteristics (age, gender, profession, or other relevant demographics), "
    "sampling strategy (random, purposive, stratified, convenience, etc.), inclusion and "
    "exclusion criteria, and response or participation rate where reported. "
    "For studies using secondary data or named datasets: state the dataset name, its source or "
    "repository, coverage period, total records or observations, and any filtering applied.\n"
    "DATA COLLECTION: List every instrument used (questionnaire, interview guide, observation "
    "protocol, sensor, database query, etc.), how each was administered, and any pilot "
    "testing or adaptation performed.\n"
    "DATA ANALYSIS: Specify all analytical techniques (e.g. regression, thematic analysis, "
    "SEM, content analysis, machine learning), statistical tests, and software or tools used "
    "(e.g. SPSS, R, NVivo, Python, ATLAS.ti).\n"
    "VALIDITY & RELIABILITY: Note measures taken to ensure rigour - internal/external "
    "validity, reliability coefficients, triangulation, member checking, or similar.\n\n"

    "key_findings: 250-400 words presenting ALL major results. For quantitative studies include "
    "specific statistics (means, percentages, correlations, p-values, effect sizes, confidence "
    "intervals). For qualitative studies describe themes, categories, or patterns with supporting "
    "evidence. Organise by research objective or theme. Do not interpret - report what was found.\n\n"

    "conclusions: 200-350 words covering: (1) the authors own conclusions drawn from the findings, "
    "(2) practical implications for practitioners, policymakers, or the field, (3) theoretical "
    "contributions or how findings extend or challenge existing knowledge, and (4) recommendations "
    "made by the authors for practice or future research.\n\n"

    "limitations: 150-250 words listing ALL limitations acknowledged by the authors. Cover "
    "methodological, sample, contextual, and generalisability constraints. If the authors do not "
    "explicitly state limitations, note this and identify any apparent limitations based on the "
    "methodology described. Write Not explicitly stated only if truly absent.\n\n"

    "critique: 300-450 words. Provide an independent, balanced academic critique of this article. "
    "Structure your response with the following clearly labelled sub-sections:\n"
    "STRENGTHS: Identify 3-5 notable strengths - e.g. rigorous methodology, large or diverse sample, "
    "novel contribution, strong theoretical grounding, clear writing, or robust analysis.\n"
    "WEAKNESSES: Identify 3-5 significant weaknesses or gaps - e.g. small or non-representative sample, "
    "limited generalisability, weak theoretical basis, methodological flaws, lack of longitudinal data, "
    "or unsupported claims.\n"
    "METHODOLOGICAL EVALUATION: Critically assess the appropriateness of the research design, "
    "sampling approach, data collection instruments, and analysis techniques relative to the "
    "stated objectives. Note any mismatch between the research questions and the methods used.\n"
    "CONTRIBUTION TO KNOWLEDGE: Evaluate how significantly this study advances the field. "
    "Does it fill the stated gap? Are the findings novel or do they largely replicate prior work?\n"
    "OVERALL ASSESSMENT: A brief concluding judgement on the quality and value of the article, "
    "noting who would benefit most from reading it and in what context it should be cited.\n\n"

    "authors_recommendation: 150-250 words. Extract and present ALL explicit recommendations made by the authors themselves (distinct from your own critique). Cover:\n"
    "RECOMMENDATIONS FOR PRACTICE: What do the authors suggest practitioners, managers, educators, or policymakers should do based on the findings?\n"
    "RECOMMENDATIONS FOR FUTURE RESEARCH: What specific research directions, topics, populations, or methodologies do the authors call for in subsequent studies?\n"
    "If the authors make no explicit recommendations, write Not explicitly stated and note any implied directions based on the stated limitations or conclusions.\n\n"

    "Rules:\n"
    "- authors and keywords must always be JSON arrays even if only one item.\n"
    "- All other fields must be plain strings (not arrays).\n"
    "- Do not add extra keys beyond those listed.\n\n"

    "ARTICLE TEXT:\n"
)

_SYSTEM = (
    "You are a precise academic research assistant. "
    "Always return valid, parsable JSON with no extra commentary."
)

# Display labels → JSON keys
FIELD_MAP = [
    ("Title",                    "title"),
    ("Authors",                  "authors"),
    ("Year",                     "year"),
    ("Keywords",                 "keywords"),
    ("Background of the Study",  "background"),
    ("Brief Literature Review",  "literature_review"),
    ("Problem Statement",        "problem_statement"),
    ("Research Objectives",      "objectives"),
    ("Theoretical Framework",    "theoretical_framework"),
    ("Methods",                  "methods"),
    ("Key Findings",             "key_findings"),
    ("Conclusions & Implications","conclusions"),
    ("Limitations",              "limitations"),
    ("Authors' Recommendations", "authors_recommendation"),
    ("Critical Evaluation",      "critique"),
]

MAX_CHARS = 400_000

# ── Helpers ───────────────────────────────────────────────────────────────────

def _field(data, key, default="_Not found._"):
    val = data.get(key, default)
    if isinstance(val, list):
        return "; ".join(str(v) for v in val) if val else default
    return str(val) if val else default


def extract_pdf_text(pdf_bytes: bytes) -> str:
    import fitz
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    pages = []
    for i, page in enumerate(doc, 1):
        t = page.get_text("text").strip()
        if t:
            pages.append(f"[Page {i}]\n{t}")
    doc.close()
    text = "\n\n".join(pages)
    if len(text) > MAX_CHARS:
        text = text[:MAX_CHARS]
    return text


def call_deepseek(api_key: str, model: str, pdf_text: str) -> dict:
    from openai import OpenAI
    client = OpenAI(api_key=api_key, base_url="https://api.deepseek.com")
    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": _SYSTEM},
            {"role": "user",   "content": _PROMPT + pdf_text},
        ],
        response_format={"type": "json_object"},
    )
    raw = response.choices[0].message.content.strip()
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw, flags=re.DOTALL).strip()
        return json.loads(cleaned)


def format_as_markdown(data: dict, source_file: str, model: str) -> str:
    now   = datetime.now().strftime("%Y-%m-%d %H:%M")
    auths = data.get("authors", [])
    auths = "; ".join(auths) if isinstance(auths, list) else str(auths)
    kws   = data.get("keywords", [])
    kws   = "  ".join(f"`{k}`" for k in kws) if isinstance(kws, list) else str(kws)
    title = data.get("title", "Untitled Article")

    lines = [
        f"# {title}", "",
        "---", "",
        "## Bibliographic Information", "",
        "| Field | Details |",
        "|-------|---------|",
        f"| **Authors** | {auths} |",
        f"| **Year** | {data.get('year','N/A')} |",
        f"| **Keywords** | {kws} |",
        "", "---", "",
        "## Background of the Study", "",     _field(data, "background"),         "", "---", "",
        "## Brief Literature Review", "",     _field(data, "literature_review"),   "", "---", "",
        "## Problem Statement", "",           _field(data, "problem_statement"),   "", "---", "",
        "## Research Objectives", "",         _field(data, "objectives"),          "", "---", "",
        "## Theoretical Framework", "",       _field(data, "theoretical_framework","_Not explicitly stated._"), "", "---", "",
        "## Methods", "",                     _field(data, "methods"),             "", "---", "",
        "## Key Findings", "",               _field(data, "key_findings"),        "", "---", "",
        "## Conclusions & Implications", "",  _field(data, "conclusions"),         "", "---", "",
        "## Limitations", "",                _field(data, "limitations","_Not explicitly stated._"), "", "---", "",
        "## Authors' Recommendations", "",   _field(data, "authors_recommendation"), "", "---", "",
        "## Critical Evaluation", "",        _field(data, "critique"),            "", "---", "",
        f"> *Generated {now} using {model}.*",
    ]
    if source_file:
        lines.append(f"> *Source: `{source_file}`*")
    return "\n".join(lines)


def to_json_bytes(data: dict) -> bytes:
    return json.dumps(data, indent=2, ensure_ascii=False).encode("utf-8")


def to_docx_bytes(data: dict, model: str, source_file: str) -> bytes:
    from docx import Document
    from docx.shared import Pt, RGBColor
    from docx.enum.text import WD_ALIGN_PARAGRAPH

    doc = Document()
    title = data.get("title", source_file)

    t = doc.add_heading(title, level=0)
    t.alignment = WD_ALIGN_PARAGRAPH.CENTER

    auths = data.get("authors", [])
    auths_str = "; ".join(auths) if isinstance(auths, list) else str(auths)
    meta = f"Authors: {auths_str}  |  Year: {data.get('year','N/A')}"
    p = doc.add_paragraph(meta)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.runs[0]
    run.font.color.rgb = RGBColor(0x71, 0x80, 0x96)
    run.font.size = Pt(10)

    kws = data.get("keywords", [])
    kws_str = "; ".join(kws) if isinstance(kws, list) else str(kws)
    kp = doc.add_paragraph(f"Keywords: {kws_str}")
    kp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    kp.runs[0].font.size = Pt(10)
    kp.runs[0].font.color.rgb = RGBColor(0x71, 0x80, 0x96)

    doc.add_paragraph("")

    sections = [
        ("Background of the Study",    "background"),
        ("Brief Literature Review",    "literature_review"),
        ("Problem Statement",          "problem_statement"),
        ("Research Objectives",        "objectives"),
        ("Theoretical Framework",      "theoretical_framework"),
        ("Methods",                    "methods"),
        ("Key Findings",              "key_findings"),
        ("Conclusions & Implications", "conclusions"),
        ("Limitations",               "limitations"),
        ("Authors' Recommendations",  "authors_recommendation"),
        ("Critical Evaluation",       "critique"),
    ]
    for label, key in sections:
        doc.add_heading(label, level=2)
        content = _field(data, key)
        doc.add_paragraph(content)

    doc.add_paragraph("")
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    fp = doc.add_paragraph(f"Generated {now} using {model}. Source: {source_file}")
    fp.runs[0].font.size = Pt(9)
    fp.runs[0].font.color.rgb = RGBColor(0xA0, 0xAE, 0xC0)

    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def to_xlsx_bytes(results: list) -> bytes:
    import openpyxl
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Summaries"

    display_labels = [label for label, _ in FIELD_MAP]
    json_keys      = [key   for _, key   in FIELD_MAP]

    header_fill = PatternFill("solid", fgColor="0F3460")
    header_font = Font(bold=True, color="FFFFFF", name="Calibri", size=11)
    bd = Side(style="thin", color="CBD5E0")
    border = Border(left=bd, right=bd, top=bd, bottom=bd)
    wrap = Alignment(wrap_text=True, vertical="top")

    for col_idx, label in enumerate(display_labels, start=1):
        cell = ws.cell(row=1, column=col_idx, value=label)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = border
    ws.row_dimensions[1].height = 30

    alt_fill = PatternFill("solid", fgColor="EBF4FF")
    for row_idx, (data, _fname) in enumerate(results, start=2):
        fill = alt_fill if row_idx % 2 == 0 else PatternFill("solid", fgColor="FFFFFF")
        for col_idx, key in enumerate(json_keys, start=1):
            val = data.get(key, "N/A")
            if isinstance(val, list):
                val = "; ".join(str(v) for v in val)
            cell = ws.cell(row=row_idx, column=col_idx, value=str(val))
            cell.alignment = wrap
            cell.border = border
            cell.fill = fill
        ws.row_dimensions[row_idx].height = 80

    col_widths = {
        "Title": 35, "Authors": 25, "Year": 8, "Keywords": 30,
        "Background of the Study": 40, "Brief Literature Review": 40,
        "Problem Statement": 35, "Research Objectives": 35,
        "Theoretical Framework": 35, "Methods": 45, "Key Findings": 45,
        "Conclusions & Implications": 45, "Limitations": 35,
        "Authors' Recommendations": 35, "Critical Evaluation": 45,
    }
    for col_idx, label in enumerate(display_labels, start=1):
        ws.column_dimensions[ws.cell(row=1, column=col_idx).column_letter].width = col_widths.get(label, 30)

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


# ── Session state ─────────────────────────────────────────────────────────────
if "results" not in st.session_state:
    st.session_state.results = {}   # filename -> dict
if "errors" not in st.session_state:
    st.session_state.errors  = {}   # filename -> str

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## ⚙️ Configuration")

    st.markdown("### 🔑 API Key")
    key_mode = st.radio("Load key from", ["Text file (.txt)", "Paste manually"], index=0, label_visibility="collapsed")

    api_key = ""
    if key_mode == "Text file (.txt)":
        key_file = st.file_uploader("Upload key .txt", type=["txt"], label_visibility="collapsed")
        if key_file:
            api_key = key_file.read().decode().strip()
            st.success("✅ Key loaded")
    else:
        api_key = st.text_input("DeepSeek API Key", type="password", placeholder="sk-…")

    st.markdown("### 🤖 Model")
    model = st.selectbox(
        "Model",
        ["deepseek-chat", "deepseek-reasoner"],
        index=0,
        label_visibility="collapsed",
        help="deepseek-chat = DeepSeek V3 (fast, recommended)\ndeepseek-reasoner = DeepSeek R1 (slower, deeper reasoning)",
    )
    st.caption("💡 `deepseek-chat` = V3 · `deepseek-reasoner` = R1")

    st.markdown("### 📄 Upload PDFs")
    uploaded_pdfs = st.file_uploader(
        "Choose PDF(s)",
        type=["pdf"],
        accept_multiple_files=True,
        label_visibility="collapsed",
    )

    st.markdown("---")
    st.markdown("### ℹ️ About")
    st.markdown(
        "Summarises journal articles using **DeepSeek** with your original "
        "notebook prompts. Exports to Markdown, JSON, DOCX, and Excel."
    )

# ── Main ──────────────────────────────────────────────────────────────────────
st.markdown("""
<div class="main-header">
    <h1>📚 Journal Article Summariser</h1>
    <p>Upload PDFs · Analyse with DeepSeek · Export structured summaries</p>
</div>
""", unsafe_allow_html=True)

can_run = bool(api_key) and bool(uploaded_pdfs)
run_clicked = st.button("🔍 Analyse Articles", disabled=not can_run, use_container_width=False)

if not api_key:
    st.info("👈 Load your DeepSeek API key in the sidebar.")
elif not uploaded_pdfs:
    st.info("👈 Upload one or more PDF journal articles in the sidebar.")

if run_clicked and can_run:
    total = len(uploaded_pdfs)
    prog  = st.progress(0, text="Starting…")

    for i, pdf_file in enumerate(uploaded_pdfs):
        fname = pdf_file.name
        prog.progress(i / total, text=f"Processing: {fname}")

        try:
            pdf_bytes = pdf_file.read()
            with st.spinner(f"Extracting text — **{fname}**…"):
                text = extract_pdf_text(pdf_bytes)

            if len(text.strip()) < 200:
                raise ValueError("Very little text extracted. PDF may be scanned/image-based.")

            with st.spinner(f"Calling DeepSeek ({model}) — **{fname}**…"):
                result = call_deepseek(api_key, model, text)

            st.session_state.results[fname] = (result, model)
            st.session_state.errors.pop(fname, None)

        except Exception as e:
            st.session_state.errors[fname] = str(e)

        prog.progress((i + 1) / total, text=f"Done: {fname}")

    prog.empty()
    st.success(f"✅ Complete — {len(st.session_state.results)} article(s) processed.")

# ── Results ───────────────────────────────────────────────────────────────────
if st.session_state.results or st.session_state.errors:
    st.markdown("## 📋 Results")

    for fname, err in st.session_state.errors.items():
        st.error(f"**{fname}**: {err}")

    for fname, (result, used_model) in st.session_state.results.items():
        title   = result.get("title", fname)
        auths   = result.get("authors", [])
        auths_s = "; ".join(auths) if isinstance(auths, list) else str(auths)
        year    = result.get("year", "N/A")
        kws     = result.get("keywords", [])
        kws_s   = ", ".join(kws) if isinstance(kws, list) else str(kws)

        with st.expander(f"📄 {title}", expanded=True):
            st.markdown(f"""
<div class="paper-meta">
<strong>Authors:</strong> {auths_s} &nbsp;|&nbsp;
<strong>Year:</strong> {year} &nbsp;|&nbsp;
<strong>Keywords:</strong> {kws_s}
</div>
""", unsafe_allow_html=True)

            # Display narrative fields in 2-column grid
            narrative_fields = [
                ("Background of the Study",    "background"),
                ("Brief Literature Review",    "literature_review"),
                ("Problem Statement",          "problem_statement"),
                ("Research Objectives",        "objectives"),
                ("Theoretical Framework",      "theoretical_framework"),
                ("Methods",                    "methods"),
                ("Key Findings",              "key_findings"),
                ("Conclusions & Implications", "conclusions"),
                ("Limitations",               "limitations"),
                ("Authors' Recommendations",  "authors_recommendation"),
                ("Critical Evaluation",       "critique"),
            ]

            cols = st.columns(2)
            for idx, (label, key) in enumerate(narrative_fields):
                content = _field(result, key)
                with cols[idx % 2]:
                    st.markdown(f"""
<div class="section-card">
  <div class="section-label">{label}</div>
  <div class="section-content">{content}</div>
</div>
""", unsafe_allow_html=True)

            # Per-file exports
            st.markdown("#### Export this article")
            ec1, ec2, ec3 = st.columns(3)
            safe = re.sub(r"[^\w\-]", "_", fname.replace(".pdf", ""))

            with ec1:
                md = format_as_markdown(result, fname, used_model)
                st.download_button("⬇️ Markdown (.md)", data=md.encode("utf-8"),
                                   file_name=f"{safe}_summary.md", mime="text/markdown",
                                   use_container_width=True)
            with ec2:
                st.download_button("⬇️ JSON (.json)", data=to_json_bytes(result),
                                   file_name=f"{safe}_summary.json", mime="application/json",
                                   use_container_width=True)
            with ec3:
                try:
                    docx_b = to_docx_bytes(result, used_model, fname)
                    st.download_button("⬇️ Word (.docx)", data=docx_b,
                                       file_name=f"{safe}_summary.docx",
                                       mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                                       use_container_width=True)
                except Exception as e:
                    st.caption(f"DOCX unavailable: {e}")

    # ── Bulk export ────────────────────────────────────────────────────────
    if len(st.session_state.results) > 1:
        st.markdown("---")
        st.markdown("## 📦 Bulk Export — All Articles")

        all_pairs = [(r, fn) for fn, (r, _m) in st.session_state.results.items()]

        bcol1, bcol2, bcol3 = st.columns(3)

        with bcol1:
            all_json = json.dumps([r for r, _ in all_pairs], indent=2, ensure_ascii=False).encode("utf-8")
            st.download_button("⬇️ All — JSON", data=all_json,
                               file_name="all_summaries.json", mime="application/json",
                               use_container_width=True)
        with bcol2:
            combined_md = "\n\n---\n\n".join(
                format_as_markdown(r, fn, m)
                for fn, (r, m) in st.session_state.results.items()
            )
            st.download_button("⬇️ All — Markdown", data=combined_md.encode("utf-8"),
                               file_name="all_summaries.md", mime="text/markdown",
                               use_container_width=True)
        with bcol3:
            try:
                xlsx_b = to_xlsx_bytes(all_pairs)
                st.download_button("⬇️ All — Excel (.xlsx)", data=xlsx_b,
                                   file_name="all_summaries.xlsx",
                                   mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                                   use_container_width=True)
            except Exception as e:
                st.caption(f"Excel unavailable: {e}")

        st.caption("📊 Excel: one row per article · all 15 columns · ideal for literature review matrices.")

    # Clear
    st.markdown("---")
    if st.button("🗑️ Clear all results"):
        st.session_state.results = {}
        st.session_state.errors  = {}
        st.rerun()
