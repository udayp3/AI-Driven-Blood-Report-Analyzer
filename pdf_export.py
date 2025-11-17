from fpdf import FPDF
import os

def trim_long_lines(text, maxlen=50):
    # Split lines for PDF rendering to avoid width errors
    words = []
    for line in text.split('\n'):
        for part in line.split(' '):
            while len(part) > maxlen:
                words.append(part[:maxlen] + '-')
                part = part[maxlen:]
            words.append(part)
        words.append('\n')
    return ' '.join(words)

def export_report_to_pdf(features, output_path="outputs/report.pdf"):
    from fpdf import FPDF
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", size=12)
    pdf.cell(200, 10, txt="Blood Test Report", ln=True, align='C')
    for k, v in features.items():
        pdf.cell(200, 10, txt=f"{k}: {v}", ln=True, align='L')
    pdf.output(output_path)
    return output_path
