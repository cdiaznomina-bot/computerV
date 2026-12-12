"""
Extra: verificación entre dos fotos con DeepFace.verify.
Dice si las dos fotos son de la misma persona y muestra la distancia entre sus embeddings.

Autor: Cesar X. Diaz

Uso:
    python verificar.py personas/Cesar/foto1.jpg personas/Cesar/foto2.jpg
"""

import argparse
import os

os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")


def main():
    parser = argparse.ArgumentParser(description="Verificar si dos fotos son de la misma persona")
    parser.add_argument("foto1")
    parser.add_argument("foto2")
    argumentos = parser.parse_args()

    for foto in (argumentos.foto1, argumentos.foto2):
        if not os.path.exists(foto):
            print(f"No existe el archivo: {foto}")
            return

    from deepface import DeepFace

    try:
        resultado = DeepFace.verify(
            img1_path=argumentos.foto1,
            img2_path=argumentos.foto2,
            model_name="Facenet512",
            detector_backend="opencv",
        )
    except ValueError as error:
        print(f"No se detectó un rostro en alguna de las fotos: {error}")
        return

    print(f"¿Es la misma persona?  {'SÍ' if resultado['verified'] else 'NO'}")
    print(f"Distancia:             {resultado['distance']:.4f}")
    print(f"Umbral del modelo:     {resultado['threshold']:.4f}")
    print(f"Modelo / métrica:      {resultado['model']} / {resultado['similarity_metric']}")
    print("\nSi la distancia es menor o igual al umbral, se considera la misma persona.")


if __name__ == "__main__":
    main()
