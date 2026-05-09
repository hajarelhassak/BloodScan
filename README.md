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

## Publier sur GitHub

1. Créer un dépôt vide sur [GitHub](https://github.com/new) (sans README si tu en ajoutes un localement).
2. Dans ce dossier :

```bash
git init
git add .
git commit -m "Initial commit: BloodScan"
git branch -M main
git remote add origin https://github.com/TON_USER/TON_REPO.git
git push -u origin main
```

Remplace `TON_USER` et `TON_REPO` par tes identifiants.
