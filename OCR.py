import os
from pathlib import Path
import cv2
import pytesseract

DEFAULT_TESSERACT_PATH = r"C:\Users\Admin\Documents\kitoutils\tesseract\tesseract.exe"
VALID_EXTENSIONS = {".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff"}

def configurer_tesseract():
    tesseract_path = Path(DEFAULT_TESSERACT_PATH)
    pytesseract.pytesseract.tesseract_cmd = str(tesseract_path)

def extraire_text(image_path, lang="eng", timeout=20):
    configurer_tesseract()

    image_path = Path(image_path)
    if not image_path.exists():
        raise FileNotFoundError(f"Image introuvable : {image_path}")

    image = cv2.imread(str(image_path))
    if image is None:
        raise ValueError(f"Impossible de charger l'image : {image_path}")

    text = pytesseract.image_to_string(
        image,
        lang=lang,
        timeout=timeout,
    )
    return text.strip()


def traiter_dossier_txt(dossier, output_folder="texts_txt"):
    configurer_tesseract()

    dossier_path = Path(dossier)
    if not dossier_path.exists():
        raise FileNotFoundError(f"Dossier introuvable : {dossier_path}")

    output_path = Path(output_folder)
    output_path.mkdir(parents=True, exist_ok=True)

    fichiers_traites = 0
    for file_path in sorted(dossier_path.iterdir()):
        if not file_path.is_file() or file_path.suffix.lower() not in VALID_EXTENSIONS:
            continue

        try:
            texte = extraire_text(file_path)
        except RuntimeError:
            print(f"OCR trop lent, fichier ignore : {file_path.name}")
            continue
        except Exception as exc:
            print(f"Erreur OCR sur {file_path.name} : {exc}")
            continue

        txt_path = output_path / f"{file_path.stem}.txt"
        txt_path.write_text(texte, encoding="utf-8")
        fichiers_traites += 1
        print(f"Texte extrait : {txt_path.name}")

    print(f"Traitement termine. Fichiers OCR : {fichiers_traites}")


if __name__ == "__main__":
    try:
        traiter_dossier_txt("images_traitees")
    except Exception as exc:
        print(f"Erreur : {exc}")


























# fichierf.csv
# def traiter_dossier_excel(dossier):
#     output_folder = "texts_csv"
#     if not os.path.exists(output_folder):
#         os.makedirs(output_folder)
    
#     for img_x in os.listdir(dossier):
#             image_path = os.path.join(dossier, img_x)
#             text = extraire_text(image_path)
#             if text is not None:
#                 nom_sans_extension = os.path.splitext(img_x)[0]
#                 with open("texts_csv/texts.csv", "w+", encoding="utf-8") as file:
#                  line = f"{image_path}, {text}\n"
#                  file.write(line)


