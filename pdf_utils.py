from PyPDF2 import PdfReader
from pdf2image import convert_from_path
from PIL import Image
import pytesseract
import re

def extract_text_from_any_pdf(pdf_path, poppler_path=None):
    text = ""
    try:
        reader = PdfReader(pdf_path)
        for page in reader.pages:
            page_text = page.extract_text()
            if page_text:
                text += page_text + "\n"
    except Exception as e:
        print("Error extracting text with PyPDF2:", e)

    if not text.strip():
        print("No text found in PDF; trying OCR...")
        try:
            if poppler_path:
                pages = convert_from_path(pdf_path, poppler_path=poppler_path)
            else:
                pages = convert_from_path(pdf_path)
            for idx, page_image in enumerate(pages):
                page_text = pytesseract.image_to_string(page_image)
                text += page_text + "\n"
        except Exception as ex:
            print("OCR failed:", ex)
            return "ERROR: Could not extract text from PDF (OCR and text extraction failed)."
    return text

def parse_features_from_text(text):
    features = {}
    # Clean and split text
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    # List the lab features in order as per the report (adjust as needed)
    feature_list = [
        "Hemoglobin", "RBC_COUNT", "PCV", "MCV", "MCH", "MCHC",
        "RDW", "WBC_COUNT", "Neutrophils", "Lymphocytes", "Eosinophils",
        "Monocytes", "Basophils", "Platelet_Count"
    ]
    # Find the line index right after 'Result' or 'Blood'
    val_start = None
    for idx, ln in enumerate(lines):
        if ln.lower() == "result" or ln.lower() == "blood":
            val_start = idx
            break
    if val_start is not None:
        # Gather next N numbers following that line
        value_lines = []
        for l in lines[val_start+1:]:
            nums = re.findall(r"[-+]?\d*\.\d+|\d+", l)
            if nums:
                value_lines.extend(nums)
            # Stop after enough values found
            if len(value_lines) >= len(feature_list):
                break
        # Map in order:
        for i, key in enumerate(feature_list):
            if i < len(value_lines):
                try:
                    features[key] = float(value_lines[i])
                except Exception:
                    features[key] = value_lines[i]
    return features
