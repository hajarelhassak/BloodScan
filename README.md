# BloodScan

Application PyQt : prétraitement d’image → OCR (Tesseract) → NLP (`NLP.py` + SymSpell) → extraction structurée (`script.py`, bilans FR/EN) → interprétation (`medical_reference_ranges.json`).

## Prérequis

- Python 3.x  
- Installer les paquets : `pip install -r requirements.txt`  
- Tesseract OCR installé (adapter le chemin dans `OCR.py` si besoin)  
- Fichier `medical_terms.txt` à la racine du dossier `BloodScan`

## Lancement

```bash
cd BloodScan
python app_pyqt_interface.py
```
