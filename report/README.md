# CPU Detective course report

Open [the compiled report](CPU_Detective_Report.pdf), or edit `main.tex` and the source files under `sections/`. The repository's measured figures are linked directly from `results/`.

## Build locally

Install a LaTeX distribution with pdfLaTeX, BibTeX, Latin Modern and the IEEEtran bibliography style. On Ubuntu and Mint, the packages `texlive-latex-base`, `texlive-latex-recommended`, `texlive-publishers` and `lmodern` provide these dependencies. From the repository root, run:

```bash
make -C report
```

The target compiles the cross-references and numbered bibliography into `report/CPU_Detective_Report.pdf`. It uses the existing charts. Appendix A lists the commands to regenerate them from archived measurements.

## Open in Overleaf

From the repository root, run `make -C report overleaf` to generate `build/CPU_Detective_Overleaf.zip`. Upload the ZIP as a project, select `main.tex` as the main document, and use pdfLaTeX. The archive includes the figures and bibliography.
