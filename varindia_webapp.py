import os
import re
import csv
import uuid
import shutil
from pathlib import Path
from collections import Counter
from typing import List, Dict

from flask import Flask, request, render_template_string, send_file, redirect, url_for, flash

# ----------------------------
# OPTIONAL OCR LIBRARIES
# ----------------------------
PDFPLUMBER_AVAILABLE = False
PDF2IMAGE_AVAILABLE = False
PYTESSERACT_AVAILABLE = False

try:
    import pdfplumber
    PDFPLUMBER_AVAILABLE = True
except Exception:
    PDFPLUMBER_AVAILABLE = False

try:
    from pdf2image import convert_from_path
    PDF2IMAGE_AVAILABLE = True
except Exception:
    PDF2IMAGE_AVAILABLE = False

try:
    import pytesseract
    PYTESSERACT_AVAILABLE = True
except Exception:
    PYTESSERACT_AVAILABLE = False


# ----------------------------
# CORE EXTRACTOR CLASS
# ----------------------------
class OfflineVARIndiaExtractor:
    """Extract leads from VARIndia PDFs using pattern matching + optional OCR"""

    def __init__(self):
        self.positions = self._build_positions()

        self.company_suffixes = [
            'Pvt Ltd', 'Private Limited', 'Limited', 'Ltd', 'Inc',
            'Corporation', 'Corp', 'Technologies', 'Systems', 'Solutions',
            'Services', 'India', 'Global', 'International', 'Software',
            'Networks', 'Digital', 'Innovations', 'Infotech'
        ]

        self.email_pattern = re.compile(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b')
        self.phone_pattern = re.compile(r'(?:\+91[\s-]?)?[6-9]\d{9}|\d{3,4}[\s.-]?\d{6,8}')
        self.url_pattern = re.compile(r'(?:www\.|https?://)[^\s]+')

    def _build_positions(self) -> List[str]:
        return [
            'CEO', 'Chief Executive Officer',
            'CFO', 'Chief Financial Officer',
            'CTO', 'Chief Technology Officer',
            'CIO', 'Chief Information Officer',
            'COO', 'Chief Operating Officer',
            'CMO', 'Chief Marketing Officer',
            'CISO', 'CSO', 'CDO', 'CPO', 'CRO',
            'President', 'Vice President', 'VP', 'SVP', 'EVP',
            'Managing Director', 'MD', 'Director',
            'Co-Founder', 'Founder', 'Chairman', 'Chairperson',
            'Head', 'Manager', 'General Manager', 'GM',
            'Country Manager', 'Regional Manager',
            'Business Head', 'Sales Head', 'Marketing Head',
            'Country Head', 'Regional Head', 'India Head',
            'Partner', 'Principal', 'Architect'
        ]

    def extract_text_from_pdf(self, pdf_path: str, poppler_path: str = "") -> str:
        """Extract text from PDF using pdfplumber. If low text, attempt OCR."""
        all_text = []

        # 1) Direct extraction via pdfplumber
        if PDFPLUMBER_AVAILABLE:
            try:
                with pdfplumber.open(pdf_path) as pdf:
                    for page in pdf.pages:
                        all_text.append(page.extract_text() or "")
            except Exception as e:
                all_text.append(f"\n[WARN] pdfplumber failed: {e}\n")
        else:
            all_text.append(
                "\n[WARN] pdfplumber not installed. Install it for best results.\n"
            )

        full_text = "\n\n".join(all_text)

        # 2) OCR fallback if text is too low
        if len(full_text.strip()) < 1000:
            if PDF2IMAGE_AVAILABLE and PYTESSERACT_AVAILABLE:
                try:
                    ocr_text = self._ocr_pdf(pdf_path, poppler_path=poppler_path)
                    if ocr_text.strip():
                        full_text += "\n\n" + ocr_text
                except Exception as e:
                    full_text += f"\n\n[WARN] OCR failed: {e}\n"
            else:
                full_text += (
                    "\n\n[INFO] OCR not performed because pdf2image/pytesseract not available.\n"
                    "Install them + Poppler + Tesseract to enable OCR.\n"
                )

        return full_text

    def _ocr_pdf(self, pdf_path: str, poppler_path: str = "") -> str:
        """OCR the PDF pages by converting them to images."""
        kwargs = {"dpi": 200}
        if poppler_path.strip():
            kwargs["poppler_path"] = poppler_path.strip()

        images = convert_from_path(pdf_path, **kwargs)

        text_out = []
        for img in images:
            text_out.append(pytesseract.image_to_string(img))
        return "\n\n".join(text_out)

    def extract_appointment_announcements(self, text: str) -> List[Dict]:
        results = []

        patterns = [
            r'([A-Z][A-Z\s&]{3,30}?)\s+(?:has\s+)?(?:appointed|elevated|named)\s+([A-Z][a-z]+(?:\s+[A-Z][\.a-z]+){1,4})\s+as\s+([^.,\n]{5,50})',
            r'([A-Z][a-z]+(?:\s+[A-Z][\.a-z]+){1,4})\s+(?:joins|joined)\s+([A-Z][A-Z\s&]{3,30}?)\s+as\s+([^.,\n]{5,50})',
        ]

        for pattern in patterns:
            for match in re.finditer(pattern, text):
                company = match.group(1).strip()
                name = match.group(2).strip()
                position = match.group(3).strip()

                if len(name) >= 5 and any(suffix in company for suffix in self.company_suffixes):
                    results.append({
                        'company': company,
                        'name': name,
                        'position': position,
                        'context': match.group(0)[:200]
                    })

        return results

    def extract_from_bylines(self, text: str) -> List[Dict]:
        results = []
        lines = text.split('\n')

        for i in range(len(lines) - 2):
            line1 = lines[i].strip()
            line2 = lines[i + 1].strip()
            line3 = lines[i + 2].strip()

            name_match = re.match(r'^([A-Z][a-z]+(?:\s+[A-Z][\.a-z]+){1,3})$', line1)
            if not name_match:
                continue

            name = name_match.group(1)

            position = None
            company = None

            for pos_keyword in self.positions:
                if pos_keyword.lower() in line2.lower():
                    position = line2
                    company = line3
                    break
                elif pos_keyword.lower() in line3.lower():
                    position = line3
                    company = line2
                    break

            if position and company:
                position = re.sub(r'[,\s]+$', '', position)
                company = re.sub(r'[,\s]+$', '', company)

                results.append({
                    'company': company,
                    'name': name,
                    'position': position,
                    'context': f"{line1} {line2} {line3}"
                })

        return results

    def extract_from_quotes(self, text: str) -> List[Dict]:
        results = []
        quote_pattern = r'["“”]([^"“”]{20,200})["“”],?\s*(?:says?|said|explains?|notes?|adds?|comments?)\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+){1,3}),\s*([^,\n]{5,50}),\s*([^.\n]{5,60})'

        for match in re.finditer(quote_pattern, text):
            quote = match.group(1)
            name = match.group(2).strip()
            position = match.group(3).strip()
            company = match.group(4).strip()

            results.append({
                'company': company,
                'name': name,
                'position': position,
                'context': quote[:150] + '...'
            })

        return results

    def extract_position_name_pairs(self, text: str) -> List[Dict]:
        results = []

        for position in self.positions:
            pattern = r'\b' + re.escape(position) + r'\b'

            for match in re.finditer(pattern, text, re.IGNORECASE):
                pos_start = match.start()
                pos_end = match.end()

                context_start = max(0, pos_start - 200)
                context_end = min(len(text), pos_end + 200)
                context = text[context_start:context_end]

                name_pattern = r'\b([A-Z][a-z]+(?:\s+[A-Z][\.a-z]+){1,3})\b'
                names = re.findall(name_pattern, context)

                company = None
                for suffix in self.company_suffixes:
                    company_pattern = r'([A-Z][A-Za-z0-9\s&]{3,40}?\s+' + re.escape(suffix) + r')'
                    company_match = re.search(company_pattern, context)
                    if company_match:
                        company = company_match.group(1)
                        break

                if names:
                    valid_names = [n for n in names if n not in ['The', 'India', 'Company', 'This']]
                    if valid_names:
                        results.append({
                            'company': company or 'Unknown',
                            'name': valid_names[0],
                            'position': position,
                            'context': context.strip()[:200]
                        })

        return results

    def extract_contacts(self, text: str) -> Dict[str, List[str]]:
        return {
            'emails': list(set(self.email_pattern.findall(text))),
            'phones': list(set(self.phone_pattern.findall(text))),
            'urls': list(set(self.url_pattern.findall(text)))
        }

    def match_contacts_to_results(self, results: List[Dict], text: str):
        contacts = self.extract_contacts(text)

        for result in results:
            name = result.get('name', '')
            if not name:
                continue

            name_parts = name.lower().split()
            for email in contacts['emails']:
                if any(part in email.lower() for part in name_parts):
                    result['email'] = email
                    break

            name_pos = text.lower().find(name.lower())
            if name_pos != -1:
                nearby = text[max(0, name_pos - 300):min(len(text), name_pos + 300)]
                nearby_phones = self.phone_pattern.findall(nearby)
                if nearby_phones:
                    result['phone'] = nearby_phones[0]

    def deduplicate(self, results: List[Dict]) -> List[Dict]:
        seen = set()
        unique = []

        for result in results:
            key = (
                result.get('company', '').lower().strip(),
                result.get('name', '').lower().strip(),
                result.get('position', '').lower().strip()
            )
            if key not in seen and all(key):
                seen.add(key)
                unique.append(result)

        return unique

    def filter_results(self, results: List[Dict]) -> List[Dict]:
        filtered = []
        for r in results:
            if not r.get('name') or not r.get('position'):
                continue
            if len(r.get('name', '')) < 5:
                continue
            if r.get('position') in ['Unknown', 'Company']:
                continue

            name = r.get('name', '')
            if any(suffix in name for suffix in self.company_suffixes):
                continue
            if name in ['India', 'Mumbai', 'Delhi', 'Bangalore']:
                continue

            filtered.append(r)

        return filtered

    def process_pdf(self, pdf_path: str, poppler_path: str = "") -> List[Dict]:
        text = self.extract_text_from_pdf(pdf_path, poppler_path=poppler_path)

        results = []
        results.extend(self.extract_appointment_announcements(text))
        results.extend(self.extract_from_bylines(text))
        results.extend(self.extract_from_quotes(text))
        results.extend(self.extract_position_name_pairs(text))

        self.match_contacts_to_results(results, text)
        results = self.deduplicate(results)
        results = self.filter_results(results)

        return results


# ----------------------------
# FLASK WEB APP
# ----------------------------
app = Flask(__name__)
app.secret_key = "varindia_secret_key_change_me"
app.config["MAX_CONTENT_LENGTH"] = 50 * 1024 * 1024  # 50MB limit

BASE_DIR = Path(__file__).resolve().parent
UPLOAD_DIR = BASE_DIR / "uploads"
OUTPUT_DIR = BASE_DIR / "outputs"
UPLOAD_DIR.mkdir(exist_ok=True)
OUTPUT_DIR.mkdir(exist_ok=True)

HTML_PAGE = """
<!DOCTYPE html>
<html>
<head>
    <title>VARIndia PDF Lead Extractor</title>
    <style>
        body { font-family: Arial; background:#0b1220; color:#e8eefc; margin:0; padding:0; }
        .container { max-width: 900px; margin: 30px auto; background:#121b2f; padding: 20px; border-radius: 12px; }
        h1 { margin-top: 0; }
        .box { background:#0f172a; padding: 15px; border-radius: 10px; margin-top: 15px; }
        input, button { padding: 10px; border-radius: 8px; border:none; width: 100%; margin-top: 10px; }
        button { cursor:pointer; background:#2563eb; color:white; font-weight:bold; }
        button:hover { background:#1d4ed8; }
        .small { font-size: 13px; opacity: 0.85; }
        .warn { background:#3b1d1d; padding:10px; border-radius:8px; margin-top:10px; }
        .ok { background:#173b2a; padding:10px; border-radius:8px; margin-top:10px; }
        table { width:100%; border-collapse: collapse; margin-top: 10px; }
        th, td { border-bottom: 1px solid #334155; padding: 8px; text-align:left; font-size: 14px; }
        th { background:#111c33; }
        a { color:#60a5fa; }
    </style>
</head>
<body>
<div class="container">
    <h1>📄 VARIndia PDF Lead Extractor</h1>
    <p class="small">Upload a PDF and extract company + name + position + email/phone (if found).</p>

    {% with messages = get_flashed_messages() %}
      {% if messages %}
        <div class="warn">
          {% for msg in messages %}
            <div>⚠️ {{ msg }}</div>
          {% endfor %}
        </div>
      {% endif %}
    {% endwith %}

    <div class="box">
        <form action="/upload" method="POST" enctype="multipart/form-data">
            <label><b>Upload PDF:</b></label>
            <input type="file" name="pdf_file" accept=".pdf" required>

            <label class="small"><b>Optional Poppler Path (Windows)</b> (for OCR via pdf2image):</label>
            <input type="text" name="poppler_path" placeholder="Example: C:\\poppler\\Library\\bin">

            <button type="submit">🚀 Extract Leads</button>
        </form>
    </div>

    <div class="box">
        <h3>ℹ️ OCR Status</h3>
        <ul class="small">
            <li>pdfplumber: <b>{{ "OK" if pdfplumber_ok else "NOT INSTALLED" }}</b></li>
            <li>pdf2image: <b>{{ "OK" if pdf2image_ok else "NOT INSTALLED" }}</b></li>
            <li>pytesseract: <b>{{ "OK" if pytesseract_ok else "NOT INSTALLED" }}</b></li>
        </ul>
        <p class="small">
            If the PDF has selectable text, OCR is not required.<br>
            If it's scanned images, install Poppler + Tesseract for OCR.
        </p>
    </div>

    {% if results %}
    <div class="box ok">
        <h3>✅ Extraction Completed</h3>
        <p><b>Total Leads:</b> {{ results|length }}</p>
        <p><a href="{{ download_url }}"><b>⬇️ Download CSV</b></a></p>

        <h3>Preview (Top 10)</h3>
        <table>
            <tr>
                <th>Name</th>
                <th>Position</th>
                <th>Company</th>
                <th>Email</th>
                <th>Phone</th>
            </tr>
            {% for r in results[:10] %}
            <tr>
                <td>{{ r.get("name","") }}</td>
                <td>{{ r.get("position","") }}</td>
                <td>{{ r.get("company","") }}</td>
                <td>{{ r.get("email","") }}</td>
                <td>{{ r.get("phone","") }}</td>
            </tr>
            {% endfor %}
        </table>
    </div>
    {% endif %}

</div>
</body>
</html>
"""


def save_results_csv(results: List[Dict], output_csv_path: str):
    fieldnames = ['company', 'name', 'position', 'email', 'phone', 'context', 'source']
    with open(output_csv_path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction='ignore')
        writer.writeheader()
        writer.writerows(results)


@app.route("/", methods=["GET"])
def home():
    return render_template_string(
        HTML_PAGE,
        results=None,
        download_url=None,
        pdfplumber_ok=PDFPLUMBER_AVAILABLE,
        pdf2image_ok=PDF2IMAGE_AVAILABLE,
        pytesseract_ok=PYTESSERACT_AVAILABLE,
    )


@app.route("/upload", methods=["POST"])
def upload():
    try:
        # Debug prints in terminal
        print("\n===== UPLOAD DEBUG =====")
        print("request.files keys:", list(request.files.keys()))
        print("request.form keys:", list(request.form.keys()))
        print("========================\n")

        if "pdf_file" not in request.files:
            flash("Upload failed: No file field named 'pdf_file' received.")
            return redirect(url_for("home"))

        file = request.files["pdf_file"]

        if not file or file.filename.strip() == "":
            flash("Upload failed: No file selected.")
            return redirect(url_for("home"))

        if not file.filename.lower().endswith(".pdf"):
            flash("Upload failed: Only PDF files are allowed.")
            return redirect(url_for("home"))

        poppler_path = request.form.get("poppler_path", "").strip()

        safe_id = str(uuid.uuid4())[:8]
        upload_path = UPLOAD_DIR / f"{safe_id}_{Path(file.filename).name}"
        file.save(str(upload_path))

        extractor = OfflineVARIndiaExtractor()
        results = extractor.process_pdf(str(upload_path), poppler_path=poppler_path)

        for r in results:
            r["source"] = Path(file.filename).name

        output_csv = OUTPUT_DIR / f"leads_{safe_id}.csv"
        save_results_csv(results, str(output_csv))

        download_url = url_for("download_csv", filename=output_csv.name)

        return render_template_string(
            HTML_PAGE,
            results=results,
            download_url=download_url,
            pdfplumber_ok=PDFPLUMBER_AVAILABLE,
            pdf2image_ok=PDF2IMAGE_AVAILABLE,
            pytesseract_ok=PYTESSERACT_AVAILABLE,
        )

    except Exception as e:
        flash(f"Upload failed due to server error: {e}")
        return redirect(url_for("home"))



@app.route("/download/<filename>", methods=["GET"])
def download_csv(filename):
    path = OUTPUT_DIR / filename
    if not path.exists():
        flash("CSV not found.")
        return redirect(url_for("home"))
    return send_file(str(path), as_attachment=True)


@app.route("/cleanup", methods=["GET"])
def cleanup():
    """Optional cleanup endpoint to delete uploaded/output files"""
    try:
        if UPLOAD_DIR.exists():
            shutil.rmtree(UPLOAD_DIR)
        if OUTPUT_DIR.exists():
            shutil.rmtree(OUTPUT_DIR)
        UPLOAD_DIR.mkdir(exist_ok=True)
        OUTPUT_DIR.mkdir(exist_ok=True)
        flash("Cleanup completed.")
    except Exception as e:
        flash(f"Cleanup failed: {e}")
    return redirect(url_for("home"))


if __name__ == "__main__":
    print("\n==============================================")
    print(" VARIndia PDF Lead Extractor Web App (Windows)")
    print("==============================================")
    print("Open in browser: http://127.0.0.1:5000")
    print("Upload PDFs and download extracted leads CSV.")
    print("==============================================\n")

    app.run(host="127.0.0.1", port=5000, debug=True)
