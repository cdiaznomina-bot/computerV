"""
Sistema de asistencia automatizada con reconocimiento facial (DeepFace).
Abre la webcam, reconoce a las personas registradas y anota su llegada en asistencia.csv
(una sola vez por día por persona). Se cierra con la tecla Q.

Autor: Cesar X. Diaz

Uso:
    python asistencia.py
    python asistencia.py --camara 1
"""

import argparse
import csv
import os
import sys
import time
from datetime import datetime
from pathlib import Path

os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")  # menos mensajes de TensorFlow en la consola

import cv2

CARPETA = Path(__file__).resolve().parent
CARPETA_PERSONAS = CARPETA / "personas"
RUTA_CSV = CARPETA / "asistencia.csv"

MODELO = "Facenet512"
DETECTOR = "opencv"
INTERVALO = 3  # segundos entre cada reconocimiento

VERDE, ROJO, BLANCO = (0, 200, 0), (0, 0, 255), (255, 255, 255)


def personas_registradas():
    """Lista de nombres: cada carpeta dentro de personas/ que tenga al menos una foto."""
    if not CARPETA_PERSONAS.exists():
        return []
    extensiones = {".jpg", ".jpeg", ".png"}
    return sorted(
        carpeta.name
        for carpeta in CARPETA_PERSONAS.iterdir()
        if carpeta.is_dir() and any(f.suffix.lower() in extensiones for f in carpeta.iterdir())
    )


def asistencias_de_hoy():
    """Nombres que ya registraron asistencia hoy."""
    hoy = datetime.now().strftime("%Y-%m-%d")
    if not RUTA_CSV.exists():
        return set()
    with open(RUTA_CSV, newline="", encoding="utf-8") as archivo:
        return {fila["nombre"] for fila in csv.DictReader(archivo) if fila["fecha"] == hoy}


def registrar_asistencia(nombre):
    """Agrega nombre, fecha y hora al CSV."""
    nuevo = not RUTA_CSV.exists()
    ahora = datetime.now()
    with open(RUTA_CSV, "a", newline="", encoding="utf-8") as archivo:
        escritor = csv.writer(archivo)
        if nuevo:
            escritor.writerow(["nombre", "fecha", "hora"])
        escritor.writerow([nombre, ahora.strftime("%Y-%m-%d"), ahora.strftime("%H:%M:%S")])
    print(f"[{ahora:%H:%M:%S}] Asistencia registrada: {nombre}")


def reconocer(cuadro):
    """
    Busca los rostros del cuadro en la carpeta personas/.
    Regresa una lista de (nombre o None, x, y, ancho, alto, distancia).
    """
    from deepface import DeepFace

    resultados = DeepFace.find(
        img_path=cuadro,
        db_path=str(CARPETA_PERSONAS),
        model_name=MODELO,
        detector_backend=DETECTOR,
        enforce_detection=False,
        silent=True,
    )

    rostros = []
    for tabla in resultados:  # una tabla por cada rostro detectado en el cuadro
        if tabla.empty:
            continue
        mejor = tabla.iloc[0]  # las coincidencias vienen ordenadas de la más parecida a la menos
        # El nombre de la persona es el nombre de la carpeta donde está la foto que coincidió
        nombre = Path(mejor["identity"]).parent.name
        columna = "distance" if "distance" in tabla.columns else next(c for c in tabla.columns if c.endswith("_cosine"))
        rostros.append((nombre, int(mejor["source_x"]), int(mejor["source_y"]),
                        int(mejor["source_w"]), int(mejor["source_h"]), float(mejor[columna])))
    return rostros


def dibujar(cuadro, rostros, hubo_intento, ya_registrados):
    """Dibuja el recuadro y el nombre de cada persona reconocida, o 'Desconocido'."""
    if rostros:
        for nombre, x, y, ancho, alto, distancia in rostros:
            cv2.rectangle(cuadro, (x, y), (x + ancho, y + alto), VERDE, 2)
            estado = "asistencia registrada" if nombre in ya_registrados else ""
            cv2.putText(cuadro, f"{nombre} ({distancia:.2f})", (x, max(y - 10, 25)),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, VERDE, 2)
            if estado:
                cv2.putText(cuadro, estado, (x, y + alto + 25), cv2.FONT_HERSHEY_SIMPLEX, 0.6, VERDE, 2)
    elif hubo_intento:
        cv2.putText(cuadro, "Desconocido", (10, 35), cv2.FONT_HERSHEY_SIMPLEX, 1.0, ROJO, 2)

    cv2.putText(cuadro, "Q = salir", (10, cuadro.shape[0] - 15), cv2.FONT_HERSHEY_SIMPLEX, 0.6, BLANCO, 2)


def main():
    parser = argparse.ArgumentParser(description="Asistencia con reconocimiento facial")
    parser.add_argument("--camara", type=int, default=0, help="número de cámara (0 es la principal)")
    argumentos = parser.parse_args()

    personas = personas_registradas()
    if not personas:
        print("No hay personas registradas. Corre primero: python registrar.py")
        return
    print(f"Personas registradas: {', '.join(personas)}")

    backend = cv2.CAP_DSHOW if sys.platform == "win32" else cv2.CAP_ANY
    camara = cv2.VideoCapture(argumentos.camara, backend)
    if not camara.isOpened():
        print("No se pudo abrir la cámara. Revisa que esté conectada y que otro programa no la esté usando.")
        return

    print("Cargando el modelo de reconocimiento (la primera vez descarga los pesos y tarda unos minutos)…")
    ya_registrados = asistencias_de_hoy()
    rostros, hubo_intento, ultimo = [], False, 0.0

    try:
        while True:
            ok, cuadro = camara.read()
            if not ok:
                print("No se pudo leer la cámara.")
                break

            # Cada INTERVALO segundos se manda un cuadro a DeepFace
            if time.time() - ultimo >= INTERVALO:
                try:
                    rostros = reconocer(cuadro)
                except Exception as error:  # un cuadro que falla no debe tirar el programa
                    print(f"No se pudo analizar el cuadro: {error}")
                    rostros = []
                hubo_intento = True
                ultimo = time.time()

                for nombre, *_ in rostros:
                    if nombre not in ya_registrados:  # solo una vez por día por persona
                        registrar_asistencia(nombre)
                        ya_registrados.add(nombre)

            dibujar(cuadro, rostros, hubo_intento, ya_registrados)
            cv2.imshow("Asistencia", cuadro)
            cv2.setWindowProperty("Asistencia", cv2.WND_PROP_TOPMOST, 1)  # siempre al frente

            if cv2.waitKey(1) & 0xFF == ord("q"):
                break
    finally:
        camara.release()
        cv2.destroyAllWindows()

    print(f"\nAsistencias de hoy: {', '.join(sorted(ya_registrados)) or 'ninguna'}")
    print("Para ver el reporte: python reporte.py")


if __name__ == "__main__":
    main()
