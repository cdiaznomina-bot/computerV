"""
Reporte de asistencia del día: quién llegó y a qué hora, y quién faltó.
Para los que faltaron simula el aviso al supervisor con un print.

Autor: Cesar X. Diaz

Uso:
    python reporte.py
    python reporte.py --fecha 2026-12-14
"""

import argparse
from datetime import datetime
from pathlib import Path

import pandas as pd

CARPETA = Path(__file__).resolve().parent
CARPETA_PERSONAS = CARPETA / "personas"
RUTA_CSV = CARPETA / "asistencia.csv"


def personas_registradas():
    if not CARPETA_PERSONAS.exists():
        return []
    return sorted(carpeta.name for carpeta in CARPETA_PERSONAS.iterdir() if carpeta.is_dir())


def main():
    parser = argparse.ArgumentParser(description="Reporte de asistencia")
    parser.add_argument("--fecha", default=datetime.now().strftime("%Y-%m-%d"), help="fecha en formato AAAA-MM-DD (por defecto, hoy)")
    fecha = parser.parse_args().fecha

    personas = personas_registradas()
    if not personas:
        print("No hay personas registradas. Corre primero: python registrar.py")
        return

    if RUTA_CSV.exists():
        asistencia = pd.read_csv(RUTA_CSV, dtype=str)
    else:
        asistencia = pd.DataFrame(columns=["nombre", "fecha", "hora"])

    # Primera llegada de cada persona en la fecha consultada
    del_dia = asistencia[asistencia["fecha"] == fecha].sort_values("hora").drop_duplicates("nombre")

    print(f"REPORTE DE ASISTENCIA — {fecha}")
    print("=" * 40)

    print(f"\nLlegaron ({len(del_dia)} de {len(personas)}):")
    if del_dia.empty:
        print("  Nadie ha registrado asistencia.")
    for _, fila in del_dia.iterrows():
        print(f"  {fila['nombre']:<20} {fila['hora']}")

    faltaron = [persona for persona in personas if persona not in set(del_dia["nombre"])]
    print(f"\nFaltaron ({len(faltaron)}):")
    if not faltaron:
        print("  Nadie. Asistencia completa.")
    for persona in faltaron:
        print(f"  {persona}")

    if faltaron:
        print()
        for persona in faltaron:
            # Notificación simulada
            print(f"Enviando aviso al supervisor: {persona} no registró asistencia")


if __name__ == "__main__":
    main()
