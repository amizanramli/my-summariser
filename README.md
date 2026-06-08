# 📚 Journal Article Summariser

A Streamlit app that reads one or more journal article PDFs, analyses them with the DeepSeek LLM, and exports structured summaries in multiple formats.

## Quick Start

```bash
# 1. Create a virtual environment (recommended)
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run the app
streamlit run app.py
```

## Features

| Feature | Details |
|---------|---------|
| **API Key loading** | Upload a `.txt` file containing your DeepSeek key, or paste it manually |
| **PDF upload** | Single or multiple PDFs via sidebar |
| **Structured extraction** | 15 fields per article (see below) |
| **Per-article export** | Markdown, JSON, DOCX |
| **Bulk export** | JSON, Markdown, **Excel (.xlsx)** when ≥2 articles |

## Extracted Fields

1. Title  
2. Authors  
3. Year  
4. Keywords  
5. Background of the Study  
6. Brief Literature Review  
7. Problem Statement  
8. Research Objectives  
9. Theoretical Framework  
10. Methods  
11. Key Findings  
12. Conclusions & Implications  
13. Limitations  
14. Authors' Recommendations  
15. Critical Evaluation  

## Getting a DeepSeek API Key

1. Go to <https://platform.deepseek.com>
2. Sign up / log in
3. Navigate to **API Keys** and create a new key
4. Save it to a `.txt` file, e.g. `deepseek_key.txt` (one line, no extra spaces)

## Notes

- PDFs must be text-based (not scanned images). For scanned PDFs, run OCR first (e.g. with Adobe Acrobat or `ocrmypdf`).
- Very large PDFs are trimmed to ~120 000 characters to fit the model context window.
- The Excel export puts every article on a separate row with all 15 columns — ideal for literature review matrices.
