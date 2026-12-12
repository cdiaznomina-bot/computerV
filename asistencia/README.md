# Sistema de asistencia con reconocimiento facial

Autor: Cesar X. Diaz

Proyecto de la lección "Visión por computadora" (Proyecto 1: sistema de asistencia automatizada), hecho con la librería [DeepFace](https://github.com/serengil/deepface).

## ¿Qué hace?

Registra la llegada de las personas con solo ponerse frente a la cámara. Está pensado para un caso real: anotar a qué hora llegan las cuadrillas de instalación al almacén, sin lista en papel ni reloj checador.

- `registrar.py`: toma de 1 a 3 fotos de una persona con la webcam y las guarda en `personas/<nombre>/`.
- `asistencia.py`: abre la webcam y cada 3 segundos revisa quién está frente a ella. Si reconoce a la persona, anota su nombre, fecha y hora en `asistencia.csv` (una sola vez por día) y muestra su nombre en pantalla. Si no la reconoce, muestra "Desconocido".
- `reporte.py`: muestra quién llegó hoy y a qué hora, quién faltó, y simula el aviso al supervisor por cada persona que faltó.
- `verificar.py` (extra): compara dos fotos y dice si son de la misma persona y qué distancia hay entre ellas.

## Requisitos

- **Python 3.10, 3.11 o 3.12.** TensorFlow (que DeepFace usa por dentro) todavía da problemas con versiones más nuevas.
- Una webcam.
- Internet la primera vez que se corre: DeepFace descarga los pesos del modelo Facenet512 (unos 90 MB) a la carpeta `.deepface` del usuario.
- Probado en Windows 10.

## Instalación y uso paso a paso

Todos los comandos se corren dentro de la carpeta `asistencia/`.

```bash
# 1. Entrar a la carpeta del proyecto
cd asistencia

# 2. Crear el entorno virtual
python -m venv .venv
# (en Windows, si tienes varias versiones de Python:  py -3.12 -m venv .venv)

# 3. Activarlo
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # Mac / Linux

# 4. Instalar las dependencias
pip install -r requirements.txt

# 5. Reinstalar OpenCV completo, con ventanas y detector de rostros (ver la nota de abajo)
pip install --force-reinstall --no-deps opencv-contrib-python==5.1.0.95

# 6. Registrar a una persona (pide el nombre; ESPACIO toma la foto, Q termina)
python registrar.py

# 7. Correr la asistencia (Q para salir)
python asistencia.py

# 8. Ver el reporte del día
python reporte.py
```

**¿Por qué el paso 5?** Varios paquetes de OpenCV se instalan en la misma carpeta y se enciman entre sí: DeepFace trae por su cuenta una versión "headless" (sin ventanas), y `opencv-python` 5 ya no incluye el detector de rostros (`CascadeClassifier`). El paso 5 deja al final la versión completa (`opencv-contrib-python`), que tiene las dos cosas. Sin este paso pueden salir estos errores:

- `The function is not implemented` al abrir la cámara: falta el soporte de ventanas.
- `opencv detector requires cv2.CascadeClassifier`: falta el detector de rostros.

**Consejo para las fotos:** tómalas de frente y con luz en la cara (no con una ventana detrás). Las fotos de perfil no sirven: el detector solo encuentra caras de frente y `registrar.py` no las guarda.

Si la computadora tiene más de una cámara, agrega `--camara 1` a `registrar.py` o `asistencia.py`.

### Cómo crear tus propias carpetas de personas

La carpeta `personas/` **no viene en el repositorio** porque las fotos de caras son datos biométricos. Se crea sola al correr `python registrar.py`. También se puede armar a mano, con una carpeta por persona y de 1 a 3 fotos de su cara (de frente y con buena luz):

```text
asistencia/
└── personas/
    ├── Cesar/
    │   ├── foto1.jpg
    │   └── foto2.jpg
    └── Ana/
        └── foto1.jpg
```

El nombre de la carpeta es el nombre que aparece en pantalla y en el reporte.

### Ejemplo del reporte

```text
REPORTE DE ASISTENCIA — 2026-12-14
========================================

Llegaron (1 de 2):
  Cesar                07:58:12

Faltaron (1):
  Ana

Enviando aviso al supervisor: Ana no registró asistencia
```

### Extra: verificar dos fotos

```bash
python verificar.py personas/Cesar/foto1.jpg personas/Cesar/foto2.jpg
```

Muestra si es la misma persona, la distancia entre las dos fotos y el umbral del modelo.

## ¿Cómo funciona?

1. **Detectar el rostro.** Se toma un cuadro de la webcam y un detector (el de OpenCV) encuentra dónde está la cara y la recorta.
2. **Convertir la cara en números (embedding).** El modelo Facenet512, una red neuronal ya entrenada, convierte la cara recortada en una lista de 512 números. Caras de la misma persona dan listas parecidas; caras de personas distintas dan listas diferentes.
3. **Comparar distancias contra la base.** `DeepFace.find` calcula el embedding de cada foto de `personas/` (los guarda en un archivo `.pkl` para no repetir el cálculo) y mide la distancia entre la cara de la cámara y cada foto. Si la distancia más chica queda debajo del umbral del modelo, esa es la persona; si ninguna queda debajo, es "Desconocido".

La **verificación** (`DeepFace.verify`) hace lo mismo pero solo con dos fotos: calcula los dos embeddings, mide la distancia y la compara con el umbral. Distancia menor o igual al umbral significa "misma persona".

El número que aparece junto al nombre en pantalla es esa distancia: mientras más cerca de 0, más parecida es la cara a la foto registrada.

## Limitaciones

- **Luz:** con poca luz o a contraluz el detector no encuentra la cara o la distancia sube y sale "Desconocido".
- **Lentes oscuros, cubrebocas o gorra:** tapan parte de la cara y bajan la precisión. Conviene registrar las fotos como la persona llega normalmente.
- **Fotos falsas:** el sistema no distingue una cara real de una foto impresa o en un celular. No tiene detección de persona viva, así que no sirve como control de seguridad, solo como apoyo para pasar lista.
- **Velocidad:** sin tarjeta gráfica cada reconocimiento tarda 1 o 2 segundos, y la imagen se congela un instante.
- **Parecidos:** personas muy parecidas (por ejemplo, hermanos) se pueden confundir. Más fotos por persona ayudan.

## Privacidad

- **Consentimiento:** la cara es un dato biométrico. Solo se debe registrar a personas que hayan aceptado, sabiendo para qué se usa su foto.
- **Datos que no se suben:** el `.gitignore` excluye `personas/` (fotos), los `.pkl` (embeddings) y `asistencia.csv` (registro). Todo se queda en la computadora donde corre el sistema; no se manda nada a internet.
- **Alternativa:** quien no quiera usar su cara debe poder registrar su asistencia de otra forma, por ejemplo con gafete o con un PIN.
- Para dar de baja a alguien basta con borrar su carpeta dentro de `personas/` y los archivos `.pkl`.
