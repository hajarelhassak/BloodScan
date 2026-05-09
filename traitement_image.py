import cv2
import os
import numpy as np

output_folder = "images_traitees"
if not os.path.exists(output_folder):
    os.makedirs(output_folder)
# traitement d image
def traiter_image(chemin):
    image = cv2.imread(chemin)
    if image is None:
        print(f"Erreur chargement : {chemin}")
        return None
    # crop d image
    hauteur = image.shape[0]
    start_y = int(hauteur * 0.2)
    end_y = hauteur - int(hauteur * 0.1)
    image = image[start_y:end_y, :]
    
    # 1. gris
    image = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    # 2. debruitage flou 
    image = cv2.GaussianBlur(image, (5,5), 0)
    # luminosite et contraste
    alpha = 1.03  # Contrast control 
    beta = 0.09  # Brightness control 
    image = cv2.convertScaleAbs(image, alpha=alpha, beta=beta)
    # 3. NETTETE sharpenned
    kernel = np.array([[0, -1, 0], [-1, 5, -1], [0, -1, 0]])
    image = cv2.filter2D(image, -1, kernel)
    # 4. CLAHE
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    image = clahe.apply(image)
    # 5. NORMALISATION
    min_val = np.min(image)
    max_val = np.max(image)
    if max_val == min_val:
        image = image.astype(np.uint8)
    else:
        image = (image - min_val) * (255 / (max_val - min_val))
        image = image.astype(np.uint8)
    # 6. BINARISATION
    hist = np.zeros(256)
    for pixel in image.flatten():
        hist[pixel] += 1
    total = image.size
    sum_total = np.sum([i * hist[i] for i in range(256)])
    sum_b, w_b, max_var, threshold = 0, 0, 0, 0
    for t in range(256):
        w_b += hist[t]
        if w_b == 0:
            continue
        w_f = total - w_b
        if w_f == 0:
            break
        sum_b += t * hist[t]
        m_b = sum_b / w_b
        m_f = (sum_total - sum_b) / w_f
        var_between = w_b * w_f * (m_b - m_f) ** 2
        if var_between > max_var:
            max_var = var_between
            threshold = t
    # appliquer threshold
    binary = np.where(image > threshold, 255, 0).astype(np.uint8)
    return binary
   
# tous dossier
def traiter_dossier(dossier):
    output_folder = "images_traitees"
    for img_x in os.listdir(dossier):
        image_path = os.path.join(dossier, img_x)
        if img_x.lower().endswith((".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff")):
            result = traiter_image(image_path)
            if result is not None:
                output_path = os.path.join(output_folder, img_x)
                cv2.imwrite(output_path, result)
                print(f"Image traitee : {img_x}")
                
if __name__ == "__main__":
    # Executer sur un dossier seulement si ce fichier est lance directement.
    traiter_dossier("data_complete")
    # input_path = "data_complete/test.png"
    # result = traiter_image(input_path)
    # if result is not None:
    #     output_path = os.path.join(output_folder, "result.png")
    #     cv2.imwrite(output_path, result)
    #     print(f"image sauvegarder : {output_path}")


    