"""
translator.py — The Fading Ember
Traduce archivos .md entre español e inglés, uno a la vez.
Uso:
    python translator.py                  # menú interactivo
    python translator.py archivo.md       # traduce un archivo específico
Requiere: pip install deep-translator langdetect
"""

import sys
import os
import re
import math
from pathlib import Path

# Forzar UTF-8 en la consola de Windows
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

try:
    from deep_translator import GoogleTranslator
except ImportError:
    print("Instalando deep-translator...")
    os.system(f"{sys.executable} -m pip install deep-translator")
    from deep_translator import GoogleTranslator

try:
    from langdetect import detect
except ImportError:
    print("Instalando langdetect...")
    os.system(f"{sys.executable} -m pip install langdetect")
    from langdetect import detect

# ─────────────────────────────────────────────
FOLDER = Path(__file__).parent
CHUNK_SIZE = 4500   # Google Translate acepta ~5000 chars por request
# ─────────────────────────────────────────────


def list_files() -> list[Path]:
    """Lista todos los .md y .txt de la carpeta del script."""
    files = sorted(
        [f for f in FOLDER.iterdir() if f.suffix in (".md", ".txt") and f.is_file()]
    )
    return files


def detect_language(text: str) -> str:
    """Detecta el idioma del texto. Devuelve 'es' o 'en'."""
    sample = text[:2000].replace("#", "").replace("*", "").strip()
    try:
        lang = detect(sample)
        return lang if lang in ("es", "en") else "es"
    except Exception:
        return "es"


def split_into_chunks(text: str, size: int) -> list[str]:
    """
    Divide el texto en chunks respetando saltos de línea.
    Evita cortar a mitad de una línea.
    """
    chunks = []
    current = ""
    for line in text.splitlines(keepends=True):
        if len(current) + len(line) > size:
            if current:
                chunks.append(current)
            current = line
        else:
            current += line
    if current:
        chunks.append(current)
    return chunks


def translate_text(text: str, source: str, target: str) -> str:
    """
    Traduce texto en chunks preservando el contenido.
    Las líneas de markdown estructural (---, ``` etc.) se pasan tal cual.
    """
    chunks = split_into_chunks(text, CHUNK_SIZE)
    total = len(chunks)
    translated_chunks = []

    translator = GoogleTranslator(source=source, target=target)

    for i, chunk in enumerate(chunks, 1):
        print(f"  Traduciendo bloque {i}/{total}...", end="\r")

        # Si el chunk es solo separadores o vacío, pasar tal cual
        stripped = chunk.strip()
        if not stripped or stripped in ("---", "```"):
            translated_chunks.append(chunk)
            continue

        try:
            result = translator.translate(chunk)
            translated_chunks.append(result if result else chunk)
        except Exception as e:
            print(f"\n  ⚠ Error en bloque {i}: {e} — se conserva original.")
            translated_chunks.append(chunk)

    print()  # limpia la línea del progreso
    return "".join(translated_chunks)


def build_output_path(source_path: Path, target_lang: str) -> Path:
    """
    Genera el nombre del archivo destino.
    Ejemplo: Campaign_01_Los_Ecos.md → Campaign_01_Los_Ecos_en.md
    """
    stem = source_path.stem
    # Remover sufijos de idioma previos si ya existen
    for suffix in ("_es", "_en"):
        if stem.endswith(suffix):
            stem = stem[: -len(suffix)]
    new_name = f"{stem}_{target_lang}{source_path.suffix}"
    return source_path.parent / new_name


def translate_file(file_path: Path) -> None:
    """Proceso completo de traducción de un archivo."""
    print(f"\n{'-'*50}")
    print(f"  Archivo : {file_path.name}")

    # Leer
    try:
        content = file_path.read_text(encoding="utf-8")
    except Exception as e:
        print(f"  ✗ No se pudo leer el archivo: {e}")
        return

    if not content.strip():
        print("  ✗ El archivo está vacío.")
        return

    # Detectar idioma
    source_lang = detect_language(content)
    target_lang = "en" if source_lang == "es" else "es"
    lang_label = {"es": "Español", "en": "Inglés"}
    print(f"  Idioma detectado : {lang_label[source_lang]}")
    print(f"  Traducir a       : {lang_label[target_lang]}")

    # Confirmar
    ok = input("  ¿Continuar? [S/n] > ").strip().lower()
    if ok == "n":
        print("  Cancelado.")
        return

    # Traducir
    print(f"  Traduciendo {file_path.name}...")
    translated = translate_text(content, source=source_lang, target=target_lang)

    # Guardar
    output_path = build_output_path(file_path, target_lang)
    output_path.write_text(translated, encoding="utf-8")

    print(f"  OK  Guardado como : {output_path.name}")
    print(f"{'-'*50}\n")


def interactive_menu() -> None:
    """Menú principal con lista de archivos disponibles."""
    files = list_files()

    if not files:
        print("No se encontraron archivos .md o .txt en la carpeta.")
        return

    print("\n" + "="*50)
    print("     THE FADING EMBER -- Traductor")
    print("="*50 + "\n")
    print("Archivos disponibles:\n")

    for i, f in enumerate(files, 1):
        size_kb = f.stat().st_size / 1024
        print(f"  [{i:>2}]  {f.name:<45} ({size_kb:.1f} KB)")

    print("\n  [ 0]  Salir")
    print()

    while True:
        choice = input("Seleccioná un número > ").strip()
        if choice == "0":
            print("Hasta luego.")
            break
        if choice.isdigit() and 1 <= int(choice) <= len(files):
            translate_file(files[int(choice) - 1])
            # Después de traducir, preguntar si quiere otro
            again = input("¿Traducir otro archivo? [s/N] > ").strip().lower()
            if again != "s":
                break
            # Refrescar lista (puede haber nuevos archivos traducidos)
            files = list_files()
            print("\nArchivos disponibles:\n")
            for i, f in enumerate(files, 1):
                size_kb = f.stat().st_size / 1024
                print(f"  [{i:>2}]  {f.name:<45} ({size_kb:.1f} KB)")
            print("\n  [ 0]  Salir\n")
        else:
            print("  Número inválido. Intentá de nuevo.")


def main() -> None:
    if len(sys.argv) > 1:
        # Modo argumento directo
        arg = sys.argv[1]
        file_path = Path(arg)
        if not file_path.is_absolute():
            file_path = FOLDER / file_path
        if not file_path.exists():
            print(f"✗ Archivo no encontrado: {file_path}")
            sys.exit(1)
        translate_file(file_path)
    else:
        # Modo interactivo
        interactive_menu()


if __name__ == "__main__":
    main()
