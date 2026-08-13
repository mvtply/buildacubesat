from pathlib import Path

OLD = "bac Library v1 20260429"
NEW = "bac KiCad Library Footprints v1"

for path in Path(".").rglob("*.kicad_sch"):
    text = path.read_text(encoding="utf-8")

    if OLD not in text:
        continue

    count = text.count(OLD)
    path.write_text(text.replace(OLD, NEW), encoding="utf-8")

    print(f"{path}: replaced {count} occurrence(s)")
