"""Compare named instances of the distributed WOFF2 with the original webfonts."""

import argparse
from itertools import pairwise
from pathlib import Path

import numpy as np
from fontTools.pens.basePen import BasePen
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from scipy.spatial import cKDTree

ASSETS = Path(__file__).resolve().parent.parent / "et-book"
NOTE, BODY, TITLE = 12.375, 15.75, 36


class SamplePen(BasePen):
    """Sample line and curve segments at roughly two-unit intervals."""

    def __init__(self, glyphs):
        super().__init__(glyphs)
        self.samples = []
        self.start = None

    def _moveTo(self, pt):
        self.start = pt

    def segment(self, *controls):
        curve = np.asarray([self._getCurrentPoint(), *controls], dtype=float)
        length = np.linalg.norm(np.diff(curve, axis=0), axis=1).sum()
        t = np.linspace(0, 1, 2 + int(length / 2))[:, None, None]
        # De Casteljau evaluation for line, quadratic and cubic segments.
        curve = curve[None, :, :]
        while curve.shape[1] > 1:
            curve = (1 - t) * curve[:, :-1] + t * curve[:, 1:]
        self.samples.append(curve[:, 0])

    _lineTo = _qCurveToOne = _curveToOne = segment

    def _closePath(self):
        self.segment(self.start)

    def tree(self):
        return cKDTree(np.concatenate(self.samples)) if self.samples else None


def outline_distance(original, actual, original_name, actual_name, original_scale=1):
    trees = []
    for glyphs, name, scale in [
        (original, original_name, original_scale),
        (actual, actual_name, 1),
    ]:
        pen = SamplePen(glyphs)
        glyphs[name].draw(TransformPen(pen, (scale, 0, 0, scale, 0, 0)))
        trees.append(pen.tree())
    a, b = trees
    if a is None or b is None:
        return 0.0 if a is b else float("inf")
    return max(a.query(b.data)[0].max(), b.query(a.data)[0].max())


def check_reference(
    variable, weight, style, *, old_style_alternates=False, digits_only=False
):
    stem = f"et-book-{style}"
    with TTFont(ASSETS / stem / f"{stem}.woff") as reference:
        instance = instantiateVariableFont(variable, {"wght": weight, "opsz": BODY})
        original, actual = reference.getGlyphSet(), instance.getGlyphSet()
        cmap = instance.getBestCmap()
        distances = {}
        for cp, original_name in reference.getBestCmap().items():
            digit = ord("0") <= cp <= ord("9")
            if digits_only and not digit:
                continue
            name = cmap[cp]
            if digit and old_style_alternates:
                name += ".onum"
            assert original[original_name].width == actual[name].width, (
                style,
                name,
                "advance",
            )
            distances[name] = outline_distance(original, actual, original_name, name)
        worst = max(distances, key=distances.get)
        distance = distances[worst]
        print(
            f"{style}: {len(distances)} advances match; largest sampled outline difference "
            f"{distance:.2f}/2048 em ({worst})"
        )
        # Ten design units are about 0.1 px at the site's 21 px body size.
        assert distance <= 10, (style, worst, distance)


class ContourBoundsPen(BoundsPen):
    def __init__(self, glyphs):
        super().__init__(glyphs)
        self.contours = []

    def _closePath(self):
        super()._closePath()
        self.contours.append(self.bounds)
        self.bounds = None


def check_axes(variable):
    axes = {
        a.axisTag: (a.minValue, a.defaultValue, a.maxValue)
        for a in variable["fvar"].axes
    }
    assert axes == {"wght": (400, 400, 700), "opsz": (NOTE, BODY, TITLE)}
    instances = {
        (i.coordinates["wght"], i.coordinates["opsz"])
        for i in variable["fvar"].instances
    }
    assert instances == {(w, s) for w in (400, 600, 700) for s in (NOTE, BODY, TITLE)}
    # At a fixed weight the small cut opens the lowercase and adds space.
    # Test both intervals, including a weight between the original masters.
    for weight in (400, 525, 600, 700):
        widths, tops, counters, hairlines = [], [], [], []
        for size in (NOTE, 14, BODY, 24.75, TITLE):
            glyphs = variable.getGlyphSet(location={"wght": weight, "opsz": size})
            pen = ContourBoundsPen(glyphs)
            glyphs["o"].draw(pen)
            outer, inner = sorted(pen.contours, key=lambda b: b[3] - b[1], reverse=True)
            widths.append(glyphs["o"].width)
            tops.append(outer[3])
            counters.append(inner[2] - inner[0])
            hairlines.append(outer[3] - inner[3])
        for values in (widths, tops, counters, hairlines):
            assert all(a > b for a, b in pairwise(values)), (weight, values)


def check_etbb(italic, directory):
    # Match the cap H at the original Display Italic's 2048-unit scale.
    scale = 1323 / 668
    aliases = {
        "guilsinglleft": "ffi",
        "guilsinglright": "ffl",
        "uni00AD": "hyphen",
        "uni2010": "hyphen",
        "uni2011": "hyphen",
    }
    for weight, filename in [(400, "ETbb-Italic.otf"), (700, "ETbb-BoldItalic.otf")]:
        with TTFont(directory / filename) as reference:
            instance = instantiateVariableFont(italic, {"wght": weight, "opsz": BODY})
            old, new = reference.getGlyphSet(), instance.getGlyphSet()
            cmap = reference.getBestCmap()
            pairs = []
            for cp, name in instance.getBestCmap().items():
                digit = ord("0") <= cp <= ord("9")
                if digit:
                    pairs.append((name + ".lnum", cmap[cp]))
                ref = aliases.get(name, cmap.get(cp))
                if weight == 700 and ref is not None:
                    pairs.append((name, ref + ".onum" if digit else ref))
            for name, ref in pairs:
                assert new[name].width == round(old[ref].width * scale), (
                    weight,
                    name,
                    "advance",
                )
                delta = outline_distance(old, new, ref, name, original_scale=scale)
                # ETbb Bold Italic's ä has a stray pinhole inside its bowl.
                # The cleaned contour omits it; its center lies 43 units from the edge.
                limit = 45 if weight == 700 and name == "adieresis" else 4
                assert delta <= limit, (weight, name, delta)
            print(f"{filename}: {len(pairs)} advances and outlines verified.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--etbb",
        type=Path,
        help="also compare with the original ETbb 1.057 OTFs in this directory",
    )
    args = parser.parse_args()
    directory = ASSETS / "et-book-variable"
    with TTFont(directory / "et-book-variable.woff2") as variable:
        check_axes(variable)
        check_reference(variable, 400, "roman-line-figures")
        check_reference(
            variable, 600, "semi-bold-old-style-figures", old_style_alternates=True
        )
        check_reference(variable, 700, "bold-line-figures")
        check_reference(
            variable,
            400,
            "roman-old-style-figures",
            digits_only=True,
            old_style_alternates=True,
        )
    with TTFont(directory / "et-book-variable-italic.woff2") as italic:
        check_axes(italic)
        assert italic["OS/2"].fsSelection & 1 and italic["head"].macStyle & 2
        check_reference(italic, 400, "display-italic-old-style-figures")
        if args.etbb:
            check_etbb(italic, args.etbb)


if __name__ == "__main__":
    main()
