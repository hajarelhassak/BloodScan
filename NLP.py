import os
import re
from pathlib import Path

from symspellpy.symspellpy import SymSpell, Verbosity

_BLOODSCAN_DIR = Path(__file__).resolve().parent
# Même valeur que le constructeur ; évite max_dictionary_edit_distance (API symspellpy variable).
_MAX_DICTIONARY_EDIT_DISTANCE = 2
sym_spell = SymSpell(
    max_dictionary_edit_distance=_MAX_DICTIONARY_EDIT_DISTANCE, prefix_length=10
)
dictionnaire = str(_BLOODSCAN_DIR / "medical_terms.txt")
sym_spell.load_dictionary(dictionnaire, term_index=0, count_index=1)

dossier_output = "txts_NLP"
if not os.path.exists(dossier_output):
    os.makedirs(dossier_output)

def scs_esp(txt):
    txt = re.sub(r'[^a-zA-Z0-9\s./:%-]', '', txt)
    txt = re.sub(r'\s+', ' ', txt).strip()
    return txt

def corriger_mot(mot):
    if len(mot) < 3 or mot.isdigit():
        return mot
    if re.fullmatch(r"\d+\.?\d*", mot):
        return mot

    mot = mot.lower()
    mot_a_corrige = {
        "terol": "cholesterol", "hemoglbin": "hemoglobin", "haemoglbin": "hemoglobin", "haemoglobin": "hemoglobin",
        "haemogiodin": "hemoglobin", "haemoglogin": "hemoglobin", "haematocrit": "hematocrit", "haematocri": "hematocrit",
        "leucocyte": "leukocyte", "leucocute": "leukocyte", "lymphocte": "lymphocyte", "lymphocye": "lymphocyte",
        "neutophil": "neutrophil", "neutrophl": "neutrophil", "eosinphil": "eosinophil", "eosinophil": "eosinophil",
        "basophil": "basophil", "basophl": "basophil", "monocye": "monocyte", "eosinophils": "eosinophil",
        "neutrophils": "neutrophil", "lymphocytes": "lymphocyte", "monocytes": "monocyte", "basophils": "basophil",
        "reticulocyte": "reticulocyte", "hct": "hematocrit", "hb": "hemoglobin", "hgb": "hemoglobin", "plt": "platelet",
        "creatinin": "creatinine", "creatinie": "creatinine", "bilirubn": "bilirubin", "bilirubin": "bilirubin",
        "bilirubine": "bilirubin", "boot": "sgpt", "sept": "alt", "urea": "urea", "uree": "urea", "bun": "bun",
        "glucose": "glucose", "glucoe": "glucose", "sugar": "glucose", "alp": "alkaline_phosphatase",
        "sgpt": "alt", "sgot": "ast", "protein": "protein", "proteins": "protein", "albumin": "albumin",
        "albumine": "albumin", "globulin": "globulin", "ag_ratio": "a/g_ratio", "bilirubin_total": "total_bilirubin",
        "bilirubin_direct": "direct_bilirubin", "bilirubin_indirect": "indirect_bilirubin",
        "sodium": "sodium", "potassium": "potassium", "kalium": "potassium", "chloride": "chloride",
        "calcium": "calcium", "phosphorus": "phosphorus", "phosphorous": "phosphorus", "bicarbonate": "bicarbonate",
        "bicarbonat": "bicarbonate", "magnesium": "magnesium", "cholesterol": "cholesterol", "cholestrol": "cholesterol",
        "triglyceride": "triglyceride", "triglyeride": "triglyceride", "hdl": "hdl",
        "rq/dl": "mg/dl", "gm%": "g/dl", "cumm": "/ul", "meq/l": "mEq/l", "k/ul": "k/ul",
        "mm3": "/ul", "mg/dl": "mg/dl", "g/dl": "g/dl", "ng/ml": "ng/ml", "pus_cells": "wbc", "rbc_urine": "rbc",
        "hyaline_cast": "hyaline_cast", "crystals": "crystals", "proteinuria": "protein", "glycosuria": "glucose",
        "ketones": "ketone", "urobilinogen": "urobilinogen", "bile_salts": "bile_salts", "bile_pigments": "bile_pigments",
        "c_reactive_protein": "crp", "procalcitonin": "procalcitonin", "pt": "prothrombin_time"
    }

    if mot in mot_a_corrige:
        return mot_a_corrige[mot].upper()

    suggestions = sym_spell.lookup(
        mot, Verbosity.CLOSEST, max_edit_distance=_MAX_DICTIONARY_EDIT_DISTANCE
    )
    if suggestions:
        correction = suggestions[0].term
        if levenshtein(mot, correction) <= _MAX_DICTIONARY_EDIT_DISTANCE:
            return correction.upper()

    return mot.upper()


def levenshtein(mot1, mot2):
    if len(mot1) < len(mot2):
        return levenshtein(mot2, mot1)
    if len(mot2) == 0:
        return len(mot1)

    ligne_un = range(len(mot2) + 1)
    for i, c1 in enumerate(mot1):
        nv_ligne = [i + 1]
        for j, c2 in enumerate(mot2):
            insert = ligne_un[j + 1] + 1
            delete = nv_ligne[j] + 1
            replace = ligne_un[j] + (c1 != c2)
            nv_ligne.append(min(insert, delete, replace))
        ligne_un = nv_ligne
    return ligne_un[-1]

# traiter tout le dossier
def traiter_dossier(dossier_input):
    for fichier in os.listdir(dossier_input):
        if fichier.endswith(".txt"):
            chemin_input = os.path.join(dossier_input, fichier)
            chemin_output = os.path.join(dossier_output, fichier)
            with open(chemin_input, 'r', encoding='utf-8') as f:
                text = f.read()
            txt = scs_esp(text)
            mots = txt.split()
            mots_corriges = [corriger_mot(mot) for mot in mots]
            txt = " ".join(mots_corriges)
            with open(chemin_output, 'w', encoding='utf-8') as f:
                f.write(txt)
            print(f"Traiter : {fichier}")


def nettoyer_texte(text):
    """Nettoie et corrige le texte OCR (SymSpell + dictionnaire médical) pour script.py."""
    if not text or not str(text).strip():
        return ""
    text = str(text)
    # Virgule décimale type 7,7 % -> 7.7 (avant scs_esp qui supprime les virgules)
    text = re.sub(r"(\d),(\d)", r"\1.\2", text)
    txt = scs_esp(text)
    mots = txt.split()
    mots_corriges = [corriger_mot(mot) for mot in mots]
    return " ".join(mots_corriges)


# traiter un seul fichier
def traiter_fichier(fichier):
    with open(fichier, 'r', encoding='utf-8') as f:
        text = f.read()
    txt = scs_esp(text)
    mots = txt.split()
    mots_corriges = [corriger_mot(mot) for mot in mots]
    txt = " ".join(mots_corriges)
    output_path = os.path.join(dossier_output, os.path.basename(fichier))
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(txt)
    print(f"Traiter : {fichier}")

# rexecuter
# traiter_dossier("texts_txt")
# traiter_fichier("texts_txt/PUN-0425-PA-0011414_Lab Report_27-04-2025_0949-24_PM@F.pdf_page_10.txt")













































































































































