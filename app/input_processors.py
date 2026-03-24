import PyPDF2
from docx import Document
import pandas as pd
import os
from langchain_ollama import OllamaLLM
import base64


def read_pdf(file_path: str) -> dict:
    try:
        reader = PyPDF2.PdfReader(file_path)
        text = ""

        for page in reader.pages:
            text  += page.extract_text() + "\n"

        return {
            "success": True,
            "text": text.strip(),
            "pages": len(reader.pages),
            "error": None
        }
    except Exception as e:
        return {
            "success": False,
            "text": None,
            "pages": 0,
            "error": str(e)
        }

def read_docx(file_path: str) -> dict:
    try:
        doc = Document(file_path)
        text = ""
        for para in doc.paragraphs:
            text += para.text + "\n"

        return {
            "success": True,
            "text": text.strip(),
            "paragraphs": len(doc.paragraphs),
            "error": None
        }
    except Exception as e:
        return {
            "success": False,
            "text": None,
            "paragraphs": 0,
            "error": str(e)
        }

def read_excel(file_path: str) -> dict:
    try:
        if file_path.endswith('.csv'):
            df = pd.read_csv(file_path)
        else:
            df = pd.read_excel(file_path)

        summary = f"Rows: {len(df)}, Columns: {len(df.columns)}\n"
        summary += f"Columns: {', '.join(df.columns.tolist())}\n"
        summary += f"First 5 rows: \n{df.head().to_string()}"

        return {
            "success": True,
            "data": df.to_dict('records'),
            "summary": summary,
            "rows": len(df),
            "columns": list(df.columns),
            "error": None
        }
    except Exception as e:
        return {
            "success": False,
            "data": None,
            "summary": None,
            "error": str(e)
        }

def read_txt(file_path: str) -> dict:
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            text = f.read()

        return {
            "success": True,
            "text": text,
            "lines": len(text.split('\n')),
            "error": None
        }
    except Exception as e:
        return {
            "success": False,
            "text": None,
            "lines": 0,
            "error": str(e)
        }


def read_file(file_path: str) -> dict:
    ext = os.path.splitext(file_path)[1].lower()
    if ext == '.pdf':
        return read_pdf(file_path)
    elif ext == '.docx':
        return read_docx(file_path)
    elif ext in ['.xlsx', '.xls']:
        return read_excel(file_path)
    elif ext == '.txt':
        return read_txt(file_path)
    else:
        return {
            "success": False,
            "error": f"Unsupported file type: {ext}"
        }




def analyze_image(image_path: str, question: str = "What is in this image?") -> dict:
    """
    Analyze an image using LLaVA vision model.
    """
    try:
        with open(image_path, 'rb') as img_file:
            image_data = base64.b64encode(img_file.read()).decode('utf-8')

        import requests
        response = requests.post(
            "http://localhost:11434/api/generate",
            json={
                "model": "llava",
                "prompt": question,
                "images": [image_data],
                "stream": False
            }
        )
        result = response.json()
        return {
            "success": True,
            "description": result.get("response", ""),
            "error": None
        }
    except Exception as e:
        return {
            "success": False,
            "description": None,
            "error": str(e)
        }


if __name__ == "__main__":
    print("Input Processors Module")
    print("=" * 50)
    print("Available functions:")
    print("  - speech_to_text(audio_path)")
    print("  - read_pdf(pdf_path)")
    print("  - read_docx(docx_path)")
    print("  - read_excel(excel_path)")
    print("  - read_txt(txt_path)")
    print("  - read_file(any_path) - auto-detect type")
    print("=" * 50)
