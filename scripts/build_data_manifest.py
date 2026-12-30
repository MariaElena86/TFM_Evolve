from __future__ import annotations

import argparse
from pathlib import Path

from acciguard.data.pipeline import sha256_file

DATA_EXTENSIONS = {".csv", ".xlsx", ".parquet"}


def collect_data_files(root: Path) -> list[Path]:
    """Devuelve los ficheros de datos de todas las capas, ordenados y sin duplicados."""
    return sorted(
        path
        for path in root.rglob("*")
        if path.is_file()
        and path.suffix.lower() in DATA_EXTENSIONS
        and not path.name.startswith(".")
    )


def build_manifest(root: Path, output: Path) -> Path:
    lines = [
        "# SHA-256 de las capas de datos del proyecto.",
        "# Solo data/gold (y las geometrias de data/geo, en formato no tabular)",
        "# estan versionados en Git; el resto se recupera de la fuente",
        "# (DGT) y su hash permite comprobar que la copia local no se ha alterado.",
        "# Regenerar con: python scripts/build_data_manifest.py",
        "",
    ]
    for path in collect_data_files(root):
        relative = path.relative_to(root.parent).as_posix()
        lines.append(f"{sha256_file(path)}  {relative}")
    # newline="\n" para que el manifiesto en disco sea idéntico al blob de Git
    # (LF) en cualquier plataforma.
    output.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    return output


def read_manifest(manifest_path: Path) -> dict[str, str]:
    """Devuelve `{ruta_relative: sha256}` a partir de un manifiesto."""
    entries: dict[str, str] = {}
    for line in manifest_path.read_text(encoding="utf-8").splitlines():
        if not line or line.startswith("#"):
            continue
        digest, relative = line.split("  ", 1)
        entries[relative] = digest
    return entries


def check_manifest(root: Path, manifest_path: Path) -> int:
    """Comprueba el manifiesto contra los ficheros presentes en el disco.

    Las capas que no están en el entorno (por ejemplo `data/raw` en CI, donde
    no se versionan) se ignoran, pero el Gold versionado debe existir y
    cuadrar. Devuelve 0 si todo coincide y 1 en caso contrario.
    """
    if not manifest_path.is_file():
        print(f"ERROR: no existe el manifiesto {manifest_path}")
        return 1

    entries = read_manifest(manifest_path)
    gold = "data/gold/accidentalidad_burgos_gold.csv"
    if gold not in entries:
        print(f"ERROR: el manifiesto no cataloga {gold}")
        return 1

    problems: list[str] = []
    checked = 0
    for relative, expected in entries.items():
        path = root.parent / relative
        if not path.is_file():
            continue  # Capa no presente en este entorno (se recupera de la fuente)
        checked += 1
        actual = sha256_file(path)
        if actual != expected:
            problems.append(f"hash distinto: {relative}")

    present = {
        path.relative_to(root.parent).as_posix() for path in collect_data_files(root)
    }
    for relative in sorted(present - set(entries)):
        problems.append(f"no catalogado en el manifiesto: {relative}")

    if not (root.parent / gold).is_file():
        problems.append(f"falta el dataset versionado: {gold}")

    if problems:
        print("ERROR: datos alterados respecto al manifiesto:")
        for problem in problems:
            print(f"  - {problem}")
        return 1

    print(f"Manifiesto verificado: {checked} ficheros coinciden ({manifest_path})")
    return 0


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Genera o verifica el catálogo de hashes de integridad de los datos."
    )
    parser.add_argument("--root", default="data")
    parser.add_argument("--output", default="data/manifest.sha256")
    parser.add_argument(
        "--check",
        action="store_true",
        help="Verifica el manifiesto existente en lugar de regenerarlo.",
    )
    args = parser.parse_args()

    root = Path(args.root)
    output = Path(args.output)

    if args.check:
        raise SystemExit(check_manifest(root, output))

    manifest = build_manifest(root, output)
    entries = read_manifest(manifest)
    print(f"Manifiesto escrito en {manifest} con {len(entries)} entradas")


if __name__ == "__main__":
    main()
