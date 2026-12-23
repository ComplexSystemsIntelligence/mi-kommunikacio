# Translation guide – English edition of the PE open textbook series

The Hungarian book is the master. `en/` stores only the translation; `python3 en/build.py` assembles the complete English edition from it.
This file is the style sheet for every translator, human or AI.

## Voice

- **British English**, *-ise* spelling (organise, modelling, behaviour, programme/program for software), serial comma only where needed.
- Write a book an educated native speaker would enjoy reading, not a rendering of Hungarian sentences. Break up long sentences, move the verb forward, drop filler. Keep every fact, number, qualification and citation. Never add claims, never summarise, never skip a sentence.
- The Hungarian addresses the reader informally ("te"). In English: direct, warm, professional **"you"**; contractions sparingly (fine in stories and prompts, rare in definitions). "We" for the author and reader working together.
- Story openings should read like good non-fiction. Definitions and standards: precise, using the wording that the field itself uses (IEC, ISO, INCOSE, Keeney–Raiffa …), not a back-translation.
- Avoid AI-sounding phrases: delve, crucial, pivotal, landscape, tapestry, leverage (as a verb), robust as praise, "it's not just X, it's Y", "in today's fast-paced world", "let's dive in", strings of three adjectives. Also avoid: "rubric" (use "Checklist" or "What to check"), "decision gate", and "decision matrix" (say weighted scoring table, payoff table, Pugh matrix … whichever it is). Avoid em-dash chains; Hungarian spaced en dashes often become commas, colons or full stops in English.
- Titles of works and organisations: use the original English title where one exists. Quotations originally in English must be the original wording only if you are certain of it; otherwise turn the quotation into reported speech.
- Hungarian glosses such as "meghibásodás (*failure*)" lose their point in English: write just the English term. Hungarian abbreviation puns or etymologies: adapt so that the sentence still makes sense.
- Hungary-specific content is explained in half a sentence for a foreign reader where needed (e.g. "the Hungarian Qualifications Framework (HuQF), which is aligned with the EQF"). Hungarian amounts keep their number and become "HUF" (e.g. *250 ezer Ft* → *HUF 250,000*, table headers *[ezer Ft]* → *[thousand HUF]*, *12 millió Ft* → *HUF 12 million*).

## Numbers and typography

- Decimal **point** (0,45 → 0.45; in LaTeX `0{,}45` → `0.45`), thousands **comma** in text (12 500 → 12,500; in LaTeX `12\,500` → `12{,}500`). Lists of numbers separated by semicolons because of the decimal comma become comma-separated: (33; 16) → (33, 16). CSV/JSON data and code literals are already in point form: leave them.
- Percent without space (15%), times 14:30, dates 13 April 1970, English quotation marks “ ” and ‘ ’. En dash for ranges (2–5). The Hungarian trick `1970\.` at the start of a paragraph is not needed in English.
- Headings in **sentence case** ("Fault tree analysis", not "Fault Tree Analysis").

## Quarto text files (`T` files → `en/text/<same path>`)

Write the full English file with the same path under `en/text/`. The synchronisation works block by block (blocks = text separated by blank lines), so:

- **Exactly the same number and order of blocks.** Never merge or split blocks, never add or remove a blank line. (A block may have any number of lines inside.)
- Leave untouched: labels `{#sec-…}`, `{#fig-…}`, citations `[@key]`, div classes `::: {.nyito …}` (translate only `title="…"`), attributes, image paths, link targets, file names, code-fence languages, raw HTML/LaTeX apart from its visible text. Hungarian paths such as `../laborok/03-hazop.qmd` stay Hungarian: the build renames them.
- Translate: prose, headings, captions, `title=`, `fig-alt=`, table contents, visible text of links, iframe `title=`, text inside formulas (`\text{…}`, subscripts that are Hungarian words, e.g. `t_{\text{jav}}` → `t_{\text{rep}}`; use the field's usual symbol and stay consistent with the glossary), example prompts, code comments and strings in code blocks.
- Cross-references, Hungarian order → English order: `[-@sec-x]. fejezet` → `Chapter [-@sec-x]`; `… szakasz` → `Section [-@sec-x]`; `… függelék` → `Appendix [-@sec-x]`; `[-@fig-x]. ábra` → `Figure [-@fig-x]`; `[-@tbl-x]. táblázat` → `Table [-@tbl-x]`; `([-@eq-x])` → `Equation ([-@eq-x])` or `([-@eq-x])`. Keep them as `[-@…]`, never bare `@…`. Drop Hungarian case endings after them.
- Python identifiers in code blocks: translate Hungarian variable and function names to English consistently within the file (`kockazat` → `risk`), unless they belong to a package API or a file in the repository.
- Alphabetical lists (glossaries, abbreviations): re-sort by the English term. The Hungarian–English glossary becomes an English–Hungarian one (English column first); keep the Hungarian terms there.
- Question banks (`oktatas/kerdesek/*.txt`): the first character(s) of each line (`@ E: T: I+: I-: S: P: + - = > ~ ::`) are syntax and stay; same line order. `> 42,4 ± 0,5 Ft` → `> 42.4 ± 0.5 HUF`, `± 2 %` → `± 2 %`.

## Figures, apps, programs (`S` files → line translations)

These files keep one common source; only their visible texts are translated. Do **not** write a translated copy of the file. Read the file with line numbers (`cat -n`) and write a line-translation file (any path under `/tmp`), listing **only the lines that change**:

```
### kezikonyv/abrak/tikz/energia-gat.tex
7:     {\textbf{energy source}\\[2pt]\footnotesize pressure, heat, chemical,\\ electrical, kinetic,\\ radiation energy};
12: \node[…] at (6,1.3) {barriers};
### kezikonyv/abrak/tikz/alarp.tex
…
```

then run `python3 en/sync.py lines /tmp/that-file` in the repository root. It stores the differences in `en/strings/…json`, and lists lines that still look Hungarian. (Running it again for the same file merges with what is already there.) Rules:

- The number of lines cannot change: one Hungarian line → one English line. Everything outside the text (coordinates, keys, code) stays the same on the line.
- **Figures:** English is often longer or shorter than Hungarian, so keep labels short, keep manual line breaks `\\` sensible, and where a longer text would not fit its box, choose a shorter wording or change `text width`/font size on that line. Decimal commas in labels → points (coordinates are already points). pgfplots number formatting switches to the decimal point automatically. Hungarian mathematical subscripts → same symbols as in the text.
- **Programs that generate visible material** (notebooks, Excel templates, workbooks, exercise pages, skills): translate everything the reader sees, including markdown cells, printed strings, sheet names, column headers, comments **and Hungarian identifiers in code that the reader sees** (notebook cells). Consistency matters: if you rename an identifier, dictionary key or sheet name, do it on every line where it occurs, also in formulas (`'Lap'!A1`) and in the modules that import it. Internal helper names that the reader never sees stay Hungarian. Number formatting helpers that turn "." into "," must return the point in English (e.g. replace `.replace(".", ",")` by `.replace(".", ".")`); Excel number formats are locale-neutral, leave them.
- **Apps** (`alkalmazasok/src`): translate all UI text, `toLocaleString("hu…")` → `"en-GB"`, comma parsing/formatting helpers → point, `lang="hu"` → `lang="en"`, `title`, aria labels; element ids, CSS classes and JS names stay.
- Pure code comments that the reader never sees may stay Hungarian.
- File names, paths and URLs stay as they are; the build renames them.
- Some files may already have entries from the common dictionary (`en/strings/_common.json`), e.g. chapter maps; those lines do not need translating.

## Check before you finish

`python3 en/sync.py check <files…>` must come back clean, except for genuine names or deliberate Hungarian (say so in your report). Then reread your English once as a reader, without looking at the Hungarian.
