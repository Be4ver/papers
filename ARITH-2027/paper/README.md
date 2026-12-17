# The Accuracy Limit of Two Low-Precision Products for Matrix Multiplication

[Eight-page manuscript](../ARITH2027_anonymous.pdf) · [Abstract in plain text](abstract.txt) · [Formal results](../formal/README.md) · [Table 1](../results/paper_table.csv)

The draft concerns deterministic, entrywise encoding and an exact weighted sum of two scalar products. Its hardware experiments evaluate the effects of encoding, reduction and range separately. A different fixed set of application inputs or an input-dependent decoder can change the problem.

## Build

Use pdfLaTeX with IEEEtran, the Computer Society conference option, the PSNFSS Times family or compatible URW fonts, amsmath, amssymb, graphicx, booktabs and url. Run in this directory.

~~~sh
pdflatex -no-shell-escape -interaction=nonstopmode -halt-on-error paper.tex
pdflatex -no-shell-escape -interaction=nonstopmode -halt-on-error paper.tex
pdfinfo paper.pdf
pdffonts paper.pdf
~~~

The source uses no external bibliography tool. Both figure PDFs are included.

From the parent directory, run `python check_checkout.py` to compare the ten rows of Table 1 against the device and full-reference summaries. Reconstructing the timing distribution from individual events with `scripts/paper_numbers.py` requires the full local archive. The long-window sensitivity study uses a separate measurement protocol.
