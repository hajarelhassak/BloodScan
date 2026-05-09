import json
import re

try:
    from rapidfuzz import process
except ImportError:  # Optional dependency.
    process = None

# -----------------------------
# Extended medical vocabulary
# -----------------------------
MEDICAL_TERMS = [
    "HEMOGLOBIN", "RBC", "WBC", "PLATELET", "MCV", "MCH", "MCHC",
    "RDW", "HEMATOCRIT", "PCV",
    "NEUTROPHIL", "LYMPHOCYTE", "MONOCYTE", "EOSINOPHIL", "BASOPHIL",
    "ABSOLUTE NEUTROPHIL COUNT", "ABSOLUTE LYMPHOCYTE COUNT",
    "ABSOLUTE MONOCYTE COUNT", "ABSOLUTE EOSINOPHIL COUNT",
    "ABSOLUTE BASOPHIL COUNT",
    "UREA", "CREATININE", "SODIUM", "POTASSIUM", "CHLORIDE",
    "GLUCOSE", "CALCIUM", "PHOSPHORUS", "BILIRUBIN",
    "ALBUMIN", "PROTEIN", "CRP",
    "CHOLESTEROL", "HDL", "LDL", "TRIGLYCERIDES",
    "PH", "SPECIFIC GRAVITY", "KETONES", "PROTEIN", "BLOOD"
]

PANELS = [
    "COMPLETE BLOOD COUNT",
    "RENAL PROFILE",
    "LIPID PROFILE",
    "URINALYSIS",
    "HEMATOLOGY"
]

QUALITATIVE_VALUES = [
    "NEGATIVE", "POSITIVE", "NORMAL", "ABNORMAL",
    "ABSENT", "PRESENT", "ADEQUATE"
]

# "PG" volontairement absent : bruitait l'unité pg (picogramme) sur les bilans FR.
NOISE_WORDS = [
    "ALT", "AST", "TSH", "INR", "CEA", "UL",
    "REPORT", "METHOD", "DETECTION", "CALCULATED",
    "OPTICAL", "FLOWCYTOMETRY",
]

# -----------------------------
# French lab reports (OCR) -> tokens understood by extract_* + MEDICAL_TERMS
# -----------------------------
def normalize_french_lab_ocr(text):
    u = text.upper()
    # Ordre : expressions les plus longues d'abord
    replacements = [
        ("CONCENTRATION CORPUSCULAIRE MOYENNE EN HEMOGLOBINE", "MCHC"),
        ("CONCENTRATION CORPUSCULAIRE MOYENNE EN HB", "MCHC"),
        ("CONC CORP MOY EN HB", "MCHC"),
        ("TENEUR CORPUSCULAIRE MOYENNE EN HEMOGLOBINE", "MCH"),
        ("TENEUR CORP MOY EN HB", "MCH"),
        ("VOLUME GLOBULAIRE MOYEN", "MCV"),
        ("GLOBULES ROUGES", "RBC"),
        ("GLOBULES BLANCS", "WBC"),
        ("HEMOGLOBINE", "HEMOGLOBIN"),
        ("HENEGLOBINE", "HEMOGLOBIN"),
        ("HEMATOCRITE", "HEMATOCRIT"),
        ("PLAQUETTES", "PLATELET"),
        ("POLY NEUTROPHILES", "NEUTROPHIL"),
        ("POLY EOSINOPHILES", "EOSINOPHIL"),
        ("POLY BASOPHILES", "BASOPHIL"),
        ("LYMPHOCYTES", "LYMPHOCYTE"),
        ("MONOCYTES", "MONOCYTE"),
        ("COMPTE RENDU D ANALYSES DE BIOLOGIE MEDICALE", " "),
        ("RESULTATS ANORMALES", " "),
        ("FORMULE LEUCOCYTAIRE", " "),
        ("CYTOMETRIE EN FLUX", " "),
        ("NUMERATION", " "),
        ("ICYTOMETRIE EN FLUX", " "),
        ("ICYCYTONETRIA EN FLUX", " "),
        ("PUTOLOSIS", " "),
        ("ANTERTIORITES", " "),
    ]
    for fr, en in replacements:
        u = u.replace(fr, en)
    # Séparateur de milliers français : "5 230" -> "5230", "292 000" -> "292000"
    prev = None
    while prev != u:
        prev = u
        u = re.sub(r"(?<![\d.])(\d{1,3})\s+(\d{3})(?![\d])", r"\1\2", u)
    return u


def _parse_numeric_value(raw):
    if raw is None:
        return None
    s = str(raw).replace(" ", "").strip()
    if not s:
        return None
    try:
        return float(s)
    except ValueError:
        return None


def dedupe_results(results):
    """Évite doublons ; si même param + valeur en numeric et %, garde le type percentage."""
    by_key = {}
    for r in results:
        v = r.get("value")
        if isinstance(v, float):
            vkey = round(v, 5)
        elif isinstance(v, int):
            vkey = float(v)
        else:
            vkey = v
        key = (r.get("parameter"), vkey)
        prev = by_key.get(key)
        if prev is None:
            by_key[key] = r
        elif r.get("type") == "percentage" and prev.get("type") != "percentage":
            by_key[key] = r
    return list(by_key.values())


# -----------------------------
# Cleaning
# -----------------------------
def clean_text(text):
    text = text.upper()
    for word in NOISE_WORDS:
        text = re.sub(rf"\b{word}\b", " ", text)
    # Garder les retours à la ligne (et |) pour l'extraction ligne à ligne — ne pas tout fusionner en une ligne
    lines = []
    for line in re.split(r"[\r\n]+", text):
        line = re.sub(r"[ \t\f]+", " ", line).strip()
        if line:
            lines.append(line)
    return "\n".join(lines)

# -----------------------------
# Fuzzy matching
# -----------------------------
def correct_term(term):
    if process is None:
        return term if term in MEDICAL_TERMS else None
    match, score, _ = process.extractOne(term, MEDICAL_TERMS)
    return match if score > 80 else None

# -----------------------------
# Extract panels
# -----------------------------
def extract_panels(text):
    return [p for p in PANELS if p in text]

# -----------------------------
# Extract numeric
# -----------------------------
def _iter_lab_lines(text):
    """Découpe le texte OCR en lignes (retours à la ligne ou pipes du tableau)."""
    for block in re.split(r"[\n|]+", text):
        line = block.strip()
        if len(line) >= 5:
            yield line


def extract_numeric(text):
    # Valeur : 14.7 ou 5 230 ou 292 000 — ligne par ligne pour éviter d'engloutir l'en-tête patient
    num = r"(?:\d{1,3}(?:\s+\d{3})+|\d+\.\d+|\d+)"
    pattern = re.compile(
        rf"\b([A-Z][A-Z ]{{2,42}})\b\s*:?\s*({num})\s*"
        r"([A-Z0-9/%\.]+)?\s*"
        r"(\d+\.?\d*\s*-\s*\d+\.?\d*)?"
    )

    results = []

    for line in _iter_lab_lines(text):
        for m in pattern.finditer(line):
            raw_param = re.sub(r"\s+", " ", m.group(1).strip())
            if len(raw_param) < 3:
                continue
            param = correct_term(raw_param)
            if not param:
                continue

            val = _parse_numeric_value(m.group(2))
            if val is None:
                continue

            results.append({
                "parameter": param,
                "value": val,
                "unit": m.group(3),
                "reference_range": m.group(4),
                "type": "numeric"
            })

    return results

# -----------------------------
# Extract percentages
# -----------------------------
def extract_percentages(text):
    pattern = re.compile(r"\b([A-Z][A-Z ]{2,})\b\s*:?\s*(\d+\.?\d*)\s*%")

    results = []

    for line in _iter_lab_lines(text):
        for m in pattern.finditer(line):
            raw_param = re.sub(r"\s+", " ", m.group(1).strip())
            param = correct_term(raw_param)
            if not param:
                continue

            results.append({
                "parameter": param,
                "value": float(m.group(2)),
                "unit": "%",
                "type": "percentage"
            })

    return results

# -----------------------------
# Extract qualitative
# -----------------------------
def extract_qualitative(text):
    results = []

    for val in QUALITATIVE_VALUES:
        pattern = re.compile(rf"([A-Z ]+)\s+{val}")
        for line in _iter_lab_lines(text):
            for m in pattern.finditer(line):
                param = correct_term(m.group(1).strip())
                if not param:
                    continue

                results.append({
                    "parameter": param,
                    "value": val,
                    "type": "qualitative"
                })

    return results

# -----------------------------
# Extract specimen
# -----------------------------
def extract_specimen(text):
    match = re.search(r"SPECIMEN[:\s]+([A-Z ]+)", text)
    if match:
        return match.group(1).strip()
    match = re.search(r"PRELEVEMENT[:\s]+([A-Z0-9 ]+)", text)
    if match:
        return match.group(1).strip()
    if re.search(r"\bSANG\b", text) and "URINAIRE" not in text[:800]:
        return "SANG"
    return None

# -----------------------------
# Extract filename key
# -----------------------------
def extract_filename(path):
    name = path.split("\\")[-1]
    return name.replace(".txt", "")

# -----------------------------
# Split by file
# -----------------------------
def split_by_file(text):
    # Supports both Windows and Unix-like absolute paths.
    pattern = re.compile(
        r"((?:[A-Za-z]:[\\/]|/)[^\r\n]*?\.txt)\s*(.*?)(?=(?:[A-Za-z]:[\\/]|/)[^\r\n]*?\.txt\s*|$)",
        re.DOTALL,
    )
    blocks = [{"file": m.group(1), "content": m.group(2)} for m in pattern.finditer(text)]
    if blocks:
        return blocks
    # Fallback: process full payload as a single logical document.
    return [{"file": "runtime_input.txt", "content": text}]

# -----------------------------
# Main processing
# -----------------------------
def process_file(input_path, output_path):
    with open(input_path, "r", encoding="utf-8") as f:
        raw_text = f.read()

    blocks = split_by_file(raw_text)

    final_output = {}

    for block in blocks:
        normalized = normalize_french_lab_ocr(block["content"])
        cleaned = clean_text(normalized)

        file_id = extract_filename(block["file"])

        results = []
        results += extract_numeric(cleaned)
        results += extract_percentages(cleaned)
        results += extract_qualitative(cleaned)
        results = dedupe_results(results)

        final_output[file_id] = {
            "source_path": block["file"],
            "panels": extract_panels(cleaned),
            "specimen": extract_specimen(cleaned),
            "results": results
        }

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(final_output, f, indent=4)

    return final_output

# -----------------------------
# Run
# -----------------------------
if __name__ == "__main__":

    input = "C:\\Users\\Admin\\Documents\\data science\\s4 projet d app\\txts_NLP_0\\output.txt"
    output = "C:\\Users\\Admin\\Documents\\data science\\s4 projet d app\\txts_NLP_0\\finalres.json" 

    result = process_file(input, output)
    print(json.dumps(result, indent=4))
