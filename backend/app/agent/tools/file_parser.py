import os
from typing import Optional
from langchain_core.tools import tool
import PyPDF2
import openpyxl

@tool
def parse_file(file_path: str) -> str:
    """
    Reads a file from the local disk (PDF, Excel, or TXT) and extracts all text/menu items from it.
    Use this tool when the user uploads an existing menu file.
    Returns the extracted text as a string.
    """
    if not os.path.exists(file_path):
        return f"Error: File not found at {file_path}"
        
    ext = os.path.splitext(file_path)[1].lower()
    
    try:
        if ext == ".pdf":
            return _parse_pdf(file_path)
        elif ext in [".xlsx", ".xls"]:
            return _parse_excel(file_path)
        elif ext in [".txt", ".csv", ".json"]:
            with open(file_path, "r", encoding="utf-8") as f:
                return f.read()
        else:
            return f"Error: Unsupported file format {ext}"
    except Exception as e:
        return f"Error parsing file: {str(e)}"

def _parse_pdf(file_path: str) -> str:
    text = ""
    with open(file_path, "rb") as f:
        reader = PyPDF2.PdfReader(f)
        for page in reader.pages:
            text += page.extract_text() + "\n"
    return text

def _parse_excel(file_path: str) -> str:
    wb = openpyxl.load_workbook(file_path, data_only=True)
    text = ""
    for sheet in wb.worksheets:
        for row in sheet.iter_rows(values_only=True):
            row_items = [str(cell) for cell in row if cell is not None]
            if row_items:
                text += " | ".join(row_items) + "\n"
    return text
