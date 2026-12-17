PDF = CPU_Detective_Report
TEX = pdflatex -interaction=nonstopmode -halt-on-error -file-line-error -jobname=$(PDF) main.tex

.PHONY: all overleaf
all:
	$(TEX)
	bibtex $(PDF)
	$(TEX)
	$(TEX)

overleaf:
	python3 package.py
