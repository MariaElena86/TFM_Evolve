"""Cuenta las palabras habladas del guion y estima la duracion por bloque (130 ppm)."""

import re
from pathlib import Path

GUION = Path(__file__).resolve().parent / "GUION_video_5min.md"

texto = GUION.read_text(encoding="utf-8")
bloques = re.split(r"\n## ", texto)[1:]  # cada '## ' es un bloque con su tiempo

TOTAL = 0.0
for bloque in bloques:
    titulo = bloque.splitlines()[0]
    hablado = " ".join(re.findall(r"«([^»]*)»", bloque, re.S))
    hablado = re.sub(r"[*_]", "", hablado)
    palabras = len(hablado.split())
    segundos = palabras / 130 * 60
    TOTAL += segundos
    m = re.search(r"(\d:\d\d)\s*[–-]\s*(\d:\d\d)", titulo)
    marca = f"{m.group(1)}-{m.group(2)}" if m else "-"
    print(f"{titulo[:52]:55s} {marca:11s} {palabras:4d} palabras ~{segundos:5.0f} s")

print(f"\nTOTAL hablado: {TOTAL:.0f} s ({TOTAL/60:.1f} min) para un vídeo de 5:00")
