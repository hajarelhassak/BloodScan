import json
import re
import sys
from pathlib import Path

import cv2
import matplotlib.pyplot as plt
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QImage, QPixmap
from PyQt5.QtWidgets import (
    QApplication,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from NLP import nettoyer_texte
from OCR import extraire_text
from script import process_file
from traitement_image import traiter_image


class MedicalOCRApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("BloodScan - OCR and NLP Interface")
        self.setMinimumSize(1300, 820)

        self.current_image_path = None
        self.processed_image = None
        self.raw_text = ""
        self.nlp_text = ""
        self.latest_structured_json = None
        self.latest_interpretation_json = None
        self.reference_db = self._load_reference_database()
        self.parameter_aliases = {
            "ABSOLUTE NEUTROPHIL COUNT": "ABSOLUTE NEUTROPHIL COUNT",
            "ANC": "ABSOLUTE NEUTROPHIL COUNT",
            "BLOOD": "BLOOD",
            "HCT": "HEMATOCRIT",
            "H.T": "HEMATOCRIT",
        }

        self._build_ui()
        self.log("Application started.")

    def log(self, message):
        self.log_output.append(message)
        print(message, flush=True)

    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        layout.setSpacing(10)

        title = QLabel("BloodScan - Image Processing, OCR, NLP, Graph")
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet("font-size: 20px; font-weight: bold;")
        layout.addWidget(title)

        button_layout = QHBoxLayout()
        self.btn_upload = QPushButton("1) Upload Image")
        self.btn_process = QPushButton("2) Run Processing")
        self.btn_ocr = QPushButton("3) Run OCR")
        self.btn_nlp = QPushButton("4) Run NLP")
        self.btn_graph = QPushButton("Show JSON Graph")

        self.btn_process.setEnabled(False)
        self.btn_ocr.setEnabled(False)
        self.btn_nlp.setEnabled(False)

        self.btn_upload.clicked.connect(self.upload_image)
        self.btn_process.clicked.connect(self.process_image)
        self.btn_ocr.clicked.connect(self.run_ocr)
        self.btn_nlp.clicked.connect(self.run_nlp)
        self.btn_graph.clicked.connect(self.show_graph)

        button_layout.addWidget(self.btn_upload)
        button_layout.addWidget(self.btn_process)
        button_layout.addWidget(self.btn_ocr)
        button_layout.addWidget(self.btn_nlp)
        button_layout.addWidget(self.btn_graph)
        layout.addLayout(button_layout)

        images_layout = QHBoxLayout()
        self.original_label = QLabel("Image before processing")
        self.original_label.setAlignment(Qt.AlignCenter)
        self.original_label.setStyleSheet("border: 1px solid #333;")
        self.original_label.setMinimumHeight(280)

        self.processed_label = QLabel("Image after processing")
        self.processed_label.setAlignment(Qt.AlignCenter)
        self.processed_label.setStyleSheet("border: 1px solid #333;")
        self.processed_label.setMinimumHeight(280)

        images_layout.addWidget(self.original_label)
        images_layout.addWidget(self.processed_label)
        layout.addLayout(images_layout)

        text_layout = QHBoxLayout()
        self.ocr_output = QTextEdit()
        self.ocr_output.setReadOnly(True)
        self.ocr_output.setPlaceholderText("OCR result will appear here.")

        self.nlp_output = QTextEdit()
        self.nlp_output.setReadOnly(True)
        self.nlp_output.setPlaceholderText("NLP cleaned result will appear here.")

        text_layout.addWidget(self.ocr_output)
        text_layout.addWidget(self.nlp_output)
        layout.addLayout(text_layout)

        self.log_output = QTextEdit()
        self.log_output.setReadOnly(True)
        self.log_output.setMaximumHeight(120)
        self.log_output.setPlaceholderText("Execution log.")
        layout.addWidget(self.log_output)

    def upload_image(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Choose an image",
            "",
            "Images (*.png *.jpg *.jpeg *.bmp *.tif *.tiff)",
        )

        if not file_path:
            self.log("No image selected.")
            return

        self.current_image_path = file_path
        self.processed_image = None
        self.raw_text = ""
        self.nlp_text = ""

        self.ocr_output.clear()
        self.nlp_output.clear()
        self._display_image(file_path, self.original_label)
        self.processed_label.setText("Image after processing")

        self.btn_process.setEnabled(True)
        self.btn_ocr.setEnabled(False)
        self.btn_nlp.setEnabled(False)
        self.log(f"Image loaded: {file_path}")

    def process_image(self):
        if not self.current_image_path:
            QMessageBox.warning(self, "Missing image", "Please upload an image first.")
            return

        self.log("Processing started.")
        try:
            result = traiter_image(self.current_image_path)
        except Exception as exc:
            self.log(f"Processing error: {exc}")
            QMessageBox.critical(self, "Processing error", str(exc))
            return

        if result is None:
            self.log("Processing returned no image.")
            QMessageBox.warning(self, "Processing", "Unable to process this image.")
            return

        self.processed_image = result
        self._display_cv_image(result, self.processed_label)
        self.btn_ocr.setEnabled(True)
        self.log("Processing completed.")

    def run_ocr(self):
        if self.processed_image is None:
            QMessageBox.warning(self, "Missing processed image", "Run processing first.")
            return

        self.log("OCR started.")
        temp_path = Path("temp_processed_ui.png")
        cv2.imwrite(str(temp_path), self.processed_image)

        try:
            text = extraire_text(str(temp_path))
        except Exception as exc:
            self.log(f"OCR error: {exc}")
            QMessageBox.critical(self, "OCR error", str(exc))
            return

        self.raw_text = (text or "").strip()
        self.ocr_output.clear()

        if not self.raw_text:
            self.ocr_output.setPlainText("No OCR text detected.")
            self.log("OCR completed: no text found.")
            self.btn_nlp.setEnabled(False)
            return

        self.ocr_output.setPlainText(self.raw_text)
        self.btn_nlp.setEnabled(True)
        self.log("OCR completed.")

    def run_nlp(self):
        if not self.raw_text.strip():
            QMessageBox.warning(self, "Missing OCR text", "Run OCR first.")
            return

        self.log("NLP processing started.")
        try:
            structured_json, interpretation_json = self._run_script_pipeline_and_interpret()
        except Exception as exc:
            self.log(f"NLP error: {exc}")
            QMessageBox.critical(self, "NLP error", str(exc))
            return

        self.latest_structured_json = structured_json
        self.latest_interpretation_json = interpretation_json
        self.nlp_output.setHtml(self._format_interpretation_html(interpretation_json))
        self.log(
            "NLP processing completed. "
            f"Structured JSON: {structured_json} | Interpretation JSON: {interpretation_json}"
        )

    def _run_script_pipeline_and_interpret(self):
        # Étape 1 : NLP.py (SymSpell + medical_terms.txt), pas de nettoyage léger local.
        cleaned_text = nettoyer_texte(self.raw_text)

        # Step 2: build an input text compatible with BloodScan/script.py split pattern.
        runtime_dir = Path("txts_NLP_0")
        runtime_dir.mkdir(parents=True, exist_ok=True)
        runtime_input = runtime_dir / "bilan_courant.txt"
        structured_json = runtime_dir / "runtime_finalres.json"
        interpretation_json = runtime_dir / "runtime_interpretation.json"
        self.latest_structured_json = structured_json
        self.latest_interpretation_json = interpretation_json

        payload = f"{str(runtime_input.resolve())}\n{cleaned_text}\n"
        runtime_input.write_text(payload, encoding="utf-8")

        # Step 3: use script.py to generate structured JSON.
        process_file(str(runtime_input), str(structured_json))

        # Step 4: create interpretation JSON based on parameter/value/reference_range.
        with structured_json.open("r", encoding="utf-8") as file:
            structured_data = json.load(file)

        interpreted = self._build_interpretation_data(structured_data)
        with interpretation_json.open("w", encoding="utf-8") as file:
            json.dump(interpreted, file, indent=4)
        self.log(f"Structured JSON written to {structured_json}")
        self.log(f"Interpretation JSON written to {interpretation_json}")

        return structured_json, interpretation_json

    def _build_interpretation_data(self, structured_data):
        output = {"documents": {}}
        for doc_id, doc_payload in structured_data.items():
            report_rows = []
            for result in doc_payload.get("results", []):
                row = self._evaluate_result(result)
                report_rows.append(row)

            output["documents"][doc_id] = {
                "source_path": doc_payload.get("source_path"),
                "panels": doc_payload.get("panels", []),
                "specimen": doc_payload.get("specimen"),
                "report": report_rows,
            }
        return output

    def _evaluate_result(self, result):
        parameter = result.get("parameter", "UNKNOWN")
        value = result.get("value")
        unit = result.get("unit")
        reference_range = result.get("reference_range")
        result_type = result.get("type")
        parameter_key = str(parameter).upper().strip()
        parameter_key = self.parameter_aliases.get(parameter_key, parameter_key)
        ref_entry = self.reference_db.get(parameter_key, {})

        status = "unknown"
        explanation = "Aucune interprétation disponible."
        used_reference = reference_range
        diseases_possible = []
        if result_type in ("numeric", "percentage") and isinstance(value, (int, float)):
            low, high = self._parse_reference_range(reference_range)
            if low is None or high is None:
                db_range = ref_entry.get("range")
                if isinstance(db_range, list) and len(db_range) == 2:
                    low = float(db_range[0])
                    high = float(db_range[1])
                    used_reference = f"{low}-{high}"
                    if not unit or str(unit).strip().upper() in {"RT", "/EMM.", "EMM", "NONE"}:
                        unit = ref_entry.get("unit")

            if low is not None and high is not None:
                if value < low:
                    status = "low"
                    diseases_possible = ref_entry.get("low_diseases", [])
                elif value > high:
                    status = "high"
                    diseases_possible = ref_entry.get("high_diseases", [])
                else:
                    status = "normal"
                    diseases_possible = [
                        "Aucune anomalie majeure pour ce parametre."
                    ]
            explanation = self._clinical_hint(parameter, status, result_type="numeric")
        elif result_type == "qualitative":
            status = str(value).lower() if value is not None else "unknown"
            if status in {"abnormal", "positive", "present"}:
                diseases_possible = ref_entry.get(
                    "high_diseases",
                    ["Anomalie qualitative ; corrélation clinique recommandée."],
                )
            elif status in {"normal", "negative", "absent", "adequate"}:
                diseases_possible = [
                    "Résultat qualitatif sans anomalie majeure isolée sur ce marqueur."
                ]
            explanation = self._clinical_hint(parameter, status, result_type="qualitative")

        return {
            "parameter": parameter,
            "value": value,
            "unit": unit,
            "reference_range": used_reference,
            "type": result_type,
            "status": status,
            "possible_clinical_hint": explanation,
            "possible_diseases": diseases_possible,
        }

    @staticmethod
    def _parse_reference_range(reference_range):
        if not reference_range:
            return None, None
        match = re.search(r"(-?\d+(?:\.\d+)?)\s*-\s*(-?\d+(?:\.\d+)?)", str(reference_range))
        if not match:
            return None, None
        return float(match.group(1)), float(match.group(2))

    @staticmethod
    def _clinical_hint(parameter, status, result_type=None):
        """Texte court si aucune liste de maladies n'est affichée ; le JSON sert surtout aux plages et libellés."""
        status_key = str(status).lower()
        if result_type == "qualitative":
            qualitative = {
                "abnormal": "Résultat qualitatif anormal ; à corréler au contexte clinique.",
                "positive": "Résultat positif ; avis médical recommandé.",
                "present": "Présence détectée ; corrélation clinique nécessaire.",
                "normal": "Résultat qualitatif dans la norme.",
                "negative": "Résultat négatif.",
                "absent": "Absence constatée.",
                "adequate": "Niveau qualitatif jugé satisfaisant.",
                "unknown": "Interprétation limitée : statut qualitatif indéterminé.",
            }
            return qualitative.get(
                status_key,
                "Interprétation qualitative à confirmer par un professionnel de santé.",
            )

        if status_key == "unknown":
            return (
                "Interprétation limitée : plage de référence absente ou valeur non comparable."
            )

        key = str(parameter).upper()
        hints = {
            "HEMOGLOBIN": {
                "low": "Anémie ou perte de sang possibles.",
                "high": "Déshydratation ou polyglobulie possibles.",
                "normal": "Dans la plage attendue.",
            },
            "WBC": {
                "low": "Infection virale ou médullaire possible.",
                "high": "Infection ou inflammation possibles.",
                "normal": "Dans la plage attendue.",
            },
            "PLATELET": {
                "low": "Thrombopénie / risque hémorragique à surveiller.",
                "high": "Thrombocytose réactionnelle ou inflammation possibles.",
                "normal": "Dans la plage attendue.",
            },
            "GLUCOSE": {
                "low": "Hypoglycémie possible.",
                "high": "Hyperglycémie ou diabète à confirmer.",
                "normal": "Dans la plage attendue.",
            },
            "CREATININE": {
                "low": "Souvent peu significatif seul.",
                "high": "Insuffisance rénale possible.",
                "normal": "Dans la plage attendue.",
            },
        }
        default_hint = {
            "low": "Valeur sous la plage de référence.",
            "high": "Valeur au-dessus de la plage de référence.",
            "normal": "Valeur dans la plage de référence.",
        }
        parameter_hints = hints.get(key, default_hint)
        return parameter_hints.get(status_key, "Interprétation à confirmer par un professionnel de santé.")

    @staticmethod
    def _load_reference_database():
        db_path = Path(__file__).resolve().parent / "medical_reference_ranges.json"
        if not db_path.exists():
            return {}
        with db_path.open("r", encoding="utf-8") as file:
            return json.load(file)

    def _format_interpretation_html(self, interpretation_json_path):
        with Path(interpretation_json_path).open("r", encoding="utf-8") as file:
            data = json.load(file)

        status_colors = {
            "low": "#b91c1c",
            "high": "#b91c1c",
            "normal": "#166534",
            "unknown": "#92400e",
            "abnormal": "#b91c1c",
            "positive": "#b91c1c",
            "negative": "#166534",
        }
        blocks = []
        for doc_id, payload in data.get("documents", {}).items():
            specimen = payload.get("specimen")
            specimen_txt = specimen if specimen not in (None, "") else "Non renseigné (absent du texte OCR)"
            block = [
                f"<h3>Document : {doc_id}</h3>",
                f"<p><b>Prélèvement / spécimen :</b> {specimen_txt}</p>",
                "<hr>",
            ]
            for item in payload.get("report", []):
                status = str(item.get("status", "unknown")).lower()
                color = status_colors.get(status, "#1f2937")
                ref = item.get("reference_range")
                ref_txt = ref if ref not in (None, "") else "—"
                block.append(
                    "<p>"
                    f"<b>Paramètre</b> = {item.get('parameter')} | "
                    f"<b>Valeur</b> = {item.get('value')} | "
                    f"<b>Unité</b> = {item.get('unit')} | "
                    f"<b>Réf.</b> = {ref_txt} | "
                    f"<b>Statut</b> = <span style='color:{color};'>{item.get('status')}</span>"
                    "</p>"
                )
                diseases = item.get("possible_diseases") or []
                hint = item.get("possible_clinical_hint")
                if diseases:
                    interpretation = ", ".join(diseases)
                else:
                    interpretation = hint if hint is not None else ""
                block.append(
                    f"<p><b>Interprétation :</b> "
                    f"<span style='color:{color};'>{interpretation}</span></p>"
                )
            blocks.append("\n".join(block))

        if not blocks:
            return "<p>Aucun résultat structuré trouvé.</p>"
        return "<br>".join(blocks)

    def show_graph(self):
        json_path = self.latest_structured_json or Path("txts_NLP_0/runtime_finalres.json")
        if not json_path.exists():
            self.log(f"JSON file not found: {json_path}")
            QMessageBox.warning(self, "Missing JSON", f"File not found: {json_path}")
            return

        with json_path.open("r", encoding="utf-8") as file:
            data = json.load(file)

        params, values = [], []
        for doc in data.values():
            for result in doc.get("results", []):
                value = result.get("value")
                parameter = result.get("parameter")
                if parameter and isinstance(value, (int, float)):
                    params.append(parameter)
                    values.append(value)

        if not values:
            self.log("No numeric values in JSON.")
            QMessageBox.information(self, "Graph", "No numeric values found in JSON.")
            return

        self.log(f"Displaying graph for {len(values)} values.")
        plt.figure(figsize=(12, 5))
        plt.bar(params[:40], values[:40])
        plt.xticks(rotation=70, ha="right")
        plt.xlabel("Parameter")
        plt.ylabel("Value")
        plt.title("Numeric values from finalres.json")
        plt.tight_layout()
        plt.show()

    def _display_image(self, path, label):
        pixmap = QPixmap(path)
        if pixmap.isNull():
            label.setText("Unable to display image.")
            return
        label.setPixmap(
            pixmap.scaled(
                label.size(),
                Qt.KeepAspectRatio,
                Qt.SmoothTransformation,
            )
        )

    def _display_cv_image(self, image, label):
        if len(image.shape) == 2:
            rgb = cv2.cvtColor(image, cv2.COLOR_GRAY2RGB)
        else:
            rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)

        h, w, ch = rgb.shape
        qimg = QImage(rgb.data, w, h, ch * w, QImage.Format_RGB888)
        pixmap = QPixmap.fromImage(qimg)
        label.setPixmap(
            pixmap.scaled(
                label.size(),
                Qt.KeepAspectRatio,
                Qt.SmoothTransformation,
            )
        )

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self.current_image_path:
            self._display_image(self.current_image_path, self.original_label)
        if self.processed_image is not None:
            self._display_cv_image(self.processed_image, self.processed_label)


def main():
    app = QApplication(sys.argv)
    window = MedicalOCRApp()
    window.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()