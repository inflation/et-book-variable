# ET Book Variable

The upright and italic each have two continuous axes, `wght` from 400 to 700
and `opsz` from 12.375 to 36 points. Each face offers nine named combinations
of weight and optical size. Open `ETBook.designspace` or
`ETBook-Italic.designspace` alongside the UFO packages in a compatible editor
such as [Fontra](https://fontra.xyz/).

## Optical size

| Article role | Default CSS size | Optical size |
| --- | ---: | ---: |
| Sidenotes and captions | 16.5 px | 12.375 pt |
| Body paragraphs | 21 px | 15.75 pt |
| Third-level headings | 25.5 px | 19.125 pt |
| Second-level headings | 33 px | 24.75 pt |
| First-level headings | 48 px | 36 pt |

The default UFO layer is the original body design. Every upright and italic
weight master includes two additional editable layers. **Sidenote** raises
the lowercase x-height, strengthens fine strokes, and opens the spacing.
**Heading** lowers the x-height slightly, refines hairlines, and tightens the
fit. The font interpolates between these layers at any weight. The endpoints
appear as **Note** and **Title** in font menus.

The optical-size axis uses typographic points. To select a size explicitly in CSS, use `font-variation-settings: "opsz" 24`.

## Design sources

The original ET Book drawings are by Dmitry Krasny, Bonnie Scranton, and Edward
Tufte. This adaptation comes from the [upstream Type 1 sources at revision
24d3a3b](https://github.com/edwardtufte/et-book/tree/24d3a3bbfc880095d3df2b9e9d60d05819138e89/source/3-pfb)
and the original ET Book webfonts. Original materials retain their [MIT notice](../licenses/ET-Book-MIT.txt). The adapted variable family is distributed under the [SIL Open Font License 1.1](../OFL.txt).

- The upright body layers use the original 400, 600, and 700 drawings. Corresponding contours
  have matching start points and spline segments. Advances come from the webfonts
  on their 2048-unit grid. Web-only glyphs and the web outlines for `e`, dollar
  and sterling preserve details of the earlier conversion. The currency sign
  U+00A4 uses the Regular outline across the axis because it occurs only in Regular.
- Lining figures (`lnum`) are the default. Semibold lining figures use 52% of the
  original Regular-to-Bold outline difference, chosen against the color of the
  original Semibold letters. Old-style figures (`onum`) use the original
  Regular and Semibold designs. The new Bold figures thicken the Semibold
  strokes more on the sides than at the tops and bottoms of bowls, retaining
  their widths, extenders, and open counters.
- The original Roman old-style family remains a separate web face. It includes
  letter and spacing differences beyond the numerals.
  Small sizes can rasterize differently from the original hinted WOFFs.

### Display Italic

The Italic master preserves the upstream Display Italic drawing, its web
character map, and its advances. Old-style figures are the default as in the
original. The Bold Italic outlines and the alternate lining figures come from
Michael Sharpe’s ETbb 1.057, scaled by 1323/668 to match the original italic
capital H. At 600 the outlines are halfway between the masters, following the
upright family's weight progression. The ETbb font sources carry their own
[MIT notice](../licenses/ETbb-MIT.txt). [ETbb distribution](https://ctan.org/pkg/etbb)

The old webfont maps the `ffi` and `ffl` drawings to two quotation-mark
codepoints as well as the ligature codepoints. The Bold master preserves those
drawings. Web-only spaces and fallback glyphs retain the original forms. A
tiny stray counter inside ETbb Bold Italic’s `ä` was removed. The italic WOFF2
uses the historical web line metrics. The installable TTF shares the upright
family’s default vertical metrics. True Bold Italic follows its designed
advances and can wrap differently from the old browser-synthesized bold.

## Build and verify

Run from the repository root with uv and Python 3.12. The lockfile pins the
compiler, curve converter, and Brotli encoder. The UFOs and Designspace are the
editable source of truth. Building requires no upstream font download.

```sh
uv run --project font-src --locked python font-src/build.py
uv run --project font-src --locked --group proof python font-src/check.py
uv run --project font-src --locked --group proof fonttools varLib.interpolatable font-src/ETBook.designspace
uv run --project font-src --locked --group proof fonttools varLib.interpolatable font-src/ETBook-Italic.designspace
```

The font build writes each installable TTF and WOFF2 into
`et-book/et-book-variable/`. At the body optical setting the outline check measures both directions against
each original WOFF, checks every mapped advance, and allows ten design units
(about 0.1 px at body size) for outline conversion. The old-style Regular
comparison covers its ten figures. To verify the Bold Italic outlines
and lining figures against ETbb, pass `--etbb PATH` to `check.py`, where PATH
contains the upstream [Italic](https://mirrors.ctan.org/fonts/etbb/opentype/ETbb-Italic.otf)
and [Bold Italic](https://mirrors.ctan.org/fonts/etbb/opentype/ETbb-BoldItalic.otf) files.

For visual review, compare the upright 400, 600, and 700 instances to their
respective static faces, using old-style figures for the Semibold reference.
Compare italic 400 against Display Italic and 700 against ETbb Bold Italic.
Examine both faces at 450, 500, 525, 550, and 650. The article uses 15 px note markers, 16.5 px notes,
21 px body text, and 48 px titles. Inspect them in both color schemes.

FontBakery’s universal profile can be run with
`uvx --from fontbakery==1.1.0 fontbakery check-universal et-book/et-book-variable/et-book-variable.ttf et-book/et-book-variable/ETBookVariable-Italic.ttf`.
The originals determine spacing, mathematical symbol widths and soft-hyphen
coverage. The upright weight axis uses a linear coordinate map. These decisions account
for the kerning, math widths, soft hyphen and optional `avar` advisories.
