"""
Registro de personas para el sistema de asistencia.
Toma fotos con la webcam y las guarda en personas/<nombre>/.

Autor: Cesar X. Diaz

Uso:
    python registrar.py
    python registrar.py --camara 1     (si la computadora tiene más de una cámara)
"""

import argparse
import re
import sys
from pathlib import Path

import cv2

CARPETA = Path(__file__).resolve().parent
CARPETA_PERSONAS = CARPETA / "personas"
MAX_FOTOS = 3


def abrir_camara(numero):
    """Abre la webcam. En Windows se usa DirectShow porque abre más rápido."""
    backend = cv2.CAP_DSHOW if sys.platform == "win32" else cv2.CAP_ANY
    camara = cv2.VideoCapture(numero, backend)
    if not camara.isOpened():
        camara.release()
        return None
    return camara


def limpiar_nombre(nombre):
    """Deja el nombre listo para usarse como nombre de carpeta."""
    nombre = re.sub(r'[\\/:*?"<>|]', "", nombre).strip()
    return re.sub(r"\s+", "_", nombre)


def hay_rostro(cuadro):
    """Revisa con el detector de OpenCV que en la foto se vea una cara de frente (las de perfil no sirven)."""
    detector = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
    gris = cv2.cvtColor(cuadro, cv2.COLOR_BGR2GRAY)
    return len(detector.detectMultiScale(gris, scaleFactor=1.1, minNeighbors=10)) > 0


def borrar_cache_deepface():
    """DeepFace guarda los embeddings en archivos .pkl o .npz; se borran para que tome en cuenta las fotos nuevas."""
    for patron in ("*.pkl", "*.npz"):
        for archivo in CARPETA_PERSONAS.glob(patron):
            archivo.unlink()


def main():
    parser = argparse.ArgumentParser(description="Registrar a una persona con fotos de la webcam")
    parser.add_argument("--camara", type=int, default=0, help="número de cámara (0 es la principal)")
    parser.add_argument("--nombre", help="nombre de la persona (si no se da, se pregunta)")
    argumentos = parser.parse_args()

    print("Registro de personas")
    print("Solo registra a personas que hayan dado su consentimiento.\n")
    nombre = limpiar_nombre(argumentos.nombre or input("Nombre de la persona: "))
    if not nombre:
        print("El nombre no puede estar vacío.")
        return

    carpeta = CARPETA_PERSONAS / nombre
    carpeta.mkdir(parents=True, exist_ok=True)
    existentes = len(list(carpeta.glob("*.jpg")))
    if existentes >= MAX_FOTOS:
        print(f"{nombre} ya tiene {existentes} fotos. Borra alguna de {carpeta} si quieres tomar otras.")
        return

    camara = abrir_camara(argumentos.camara)
    if camara is None:
        print("No se pudo abrir la cámara. Revisa que esté conectada y que otro programa no la esté usando.")
        return

    print(f"\nMira a la cámara. ESPACIO = tomar foto (hasta {MAX_FOTOS - existentes}), Q = terminar.")
    tomadas = 0
    try:
        while existentes + tomadas < MAX_FOTOS:
            ok, cuadro = camara.read()
            if not ok:
                print("No se pudo leer la cámara.")
                break

            vista = cuadro.copy()
            cv2.putText(vista, f"{nombre}: {existentes + tomadas}/{MAX_FOTOS} fotos", (10, 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
            cv2.putText(vista, "ESPACIO = foto   Q = terminar", (10, vista.shape[0] - 15),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
            cv2.imshow("Registrar persona", vista)
            cv2.setWindowProperty("Registrar persona", cv2.WND_PROP_TOPMOST, 1)  # siempre al frente

            tecla = cv2.waitKey(1) & 0xFF
            if tecla == ord("q"):
                break
            if tecla == ord(" "):
                if not hay_rostro(cuadro):
                    print("No se detecta una cara de frente. Mira a la cámara, con luz en la cara, e intenta otra vez.")
                    continue
                tomadas += 1
                ruta = carpeta / f"foto{existentes + tomadas}.jpg"
                cv2.imwrite(str(ruta), cuadro)  # se guarda el cuadro limpio, sin letreros
                print(f"Foto guardada: {ruta}")
    finally:
        camara.release()
        cv2.destroyAllWindows()

    if tomadas:
        borrar_cache_deepface()
        print(f"\nListo: {nombre} quedó registrado con {existentes + tomadas} foto(s).")
    else:
        print("\nNo se tomó ninguna foto.")
        if not any(carpeta.iterdir()):
            carpeta.rmdir()


if __name__ == "__main__":
    main()
