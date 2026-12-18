# ACM report

This is the task 5.1 paper skeleton for the EECS 6415U Big Data Systems project. See [outline and page budget](outline.md). Each section will be drafted and reviewed separately in tasks 5.2–5.7. The paper uses the repository title and the author's name and affiliation from the project presentation.

## Open in Overleaf

Upload the contents of this directory as a LaTeX project, and select `main.tex` as the main document. The project uses ACM's `acmart` document class in `sigconf` format. Use the standard class provided by a current TeX distribution or Overleaf. The `nonacm` option suppresses publication-specific metadata for this course paper.

## Compile locally

From the repository root, run the following with a TeX installation that supports the ACM class.

```sh
cd report
latexmk -pdf -outdir=build main.tex
```

Alternatively, with Tectonic and a bundle containing `acmart` and its dependencies:

```sh
cd report
mkdir -p build
tectonic --outdir build main.tex
```

The current document contains visible placeholders, and the bibliography is intentionally empty. Task 5.7 will populate the bibliography and enable `\bibliographyreadytrue` in `main.tex`. References and appendix follow a page break at the end of the main body. The actual page count will be verified in task 5.8.

## Task 5.1 validation

On 18 December 2026, Tectonic 0.17.0 compiled the skeleton successfully, and both PDF pages were inspected. The first page shows the abstract and three numbered main sections in the ACM two-column layout. The second contains the references and appendix placeholders. The short skeleton currently uses one main-body page. The planned four-page allocation applies to the finished content.
