"""Bundle the paper and its figures for a standalone pdfLaTeX project."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

root = Path(__file__).resolve().parent
results = root.parent / "results"
out = root.parent / "build" / "CPU_Detective_Overleaf.zip"
out.parent.mkdir(exist_ok=True)
with ZipFile(out, "w", ZIP_DEFLATED) as z:
    for file in [root / "main.tex", root / "figures/penalties.pdf", root / "references.bib", *sorted(root.glob("sections/*.tex"))]:
        z.write(file, file.relative_to(root))
    for file in [results / "platforms.png", *sorted(results.glob("*/report/*.png")),
                 *sorted(results.glob("t480-mint/e2-*/*.png"))]:
        z.write(file, Path("figures") / file.relative_to(results))
print(out)
