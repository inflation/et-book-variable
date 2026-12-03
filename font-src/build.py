"""Compile both Designspaces into the distributed TrueType and web fonts."""

import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from fontTools.otlLib.builder import buildStatTable
from fontTools.ttLib import TTFont, newTable
from fontTools.ttLib.tables.ttProgram import Program

SOURCE = Path(__file__).resolve().parent
OUTPUT = SOURCE.parent / "fonts"


def build_face(designspace, basename, italic):
    for directory in ("ttf", "woff2"):
        (OUTPUT / directory).mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=OUTPUT) as staging:
        ttf = Path(staging) / f"{basename}.ttf"
        subprocess.run(
            [
                sys.executable,
                "-m",
                "fontmake",
                "-m",
                str(SOURCE / designspace),
                "-o",
                "variable",
                "--output-path",
                str(ttf),
                "--no-production-names",
                "--drop-implied-oncurves",
                "--conversion-error",
                "0.0005",
            ],
            env={**os.environ, "SOURCE_DATE_EPOCH": "1441065600"},
            check=True,
        )
        font = TTFont(ttf, recalcTimestamp=False)
        optical = next(axis for axis in font["fvar"].axes if axis.axisTag == "opsz")
        buildStatTable(
            font,
            [
                {
                    "tag": "opsz",
                    "name": "Optical Size",
                    "values": [
                        {"value": optical.minValue, "name": "Note"},
                        {"value": optical.defaultValue, "name": "Body", "flags": 2},
                        {"value": optical.maxValue, "name": "Title"},
                    ],
                },
                {
                    "tag": "wght",
                    "name": "Weight",
                    "values": [
                        {
                            "value": 400,
                            "name": "Regular",
                            "flags": 2,
                            "linkedValue": 700,
                        },
                        {"value": 600, "name": "Semibold"},
                        {"value": 700, "name": "Bold"},
                    ],
                },
                {
                    "tag": "ital",
                    "name": "Italic",
                    "values": [
                        {"value": 1, "name": "Italic"}
                        if italic
                        else {"value": 0, "name": "Roman", "flags": 2, "linkedValue": 1}
                    ],
                },
            ],
            macNames=False,
        )
        # Enable smart dropout on monochrome rasterizers for the fine hairlines.
        prep = newTable("prep")
        prep.program = Program()
        prep.program.fromAssembly(
            ["PUSHW[] 511", "SCANCTRL[]", "PUSHB[] 4", "SCANTYPE[]"]
        )
        font["prep"] = prep
        font["maxp"].maxStackElements = max(font["maxp"].maxStackElements, 1)
        font.flavor = "woff2"
        woff = Path(staging) / f"{basename}.woff2"
        font.save(woff)
        font.flavor = None
        if italic:
            # The web font preserves Display Italic's line boxes. Desktop apps
            # expect the installed styles to share the family's default metrics.
            with TTFont(OUTPUT / "ttf" / "ETBookVariable.ttf") as roman:
                for table, fields in (
                    ("hhea", ("ascent", "descent")),
                    (
                        "OS/2",
                        (
                            "sTypoAscender",
                            "sTypoDescender",
                            "usWinAscent",
                            "usWinDescent",
                        ),
                    ),
                ):
                    for field in fields:
                        setattr(font[table], field, getattr(roman[table], field))
        font.save(ttf)
        font.close()
        for binary in (ttf, woff):
            binary.replace(OUTPUT / binary.suffix[1:] / binary.name)


if __name__ == "__main__":
    build_face("ETBook.designspace", "ETBookVariable", italic=False)
    build_face("ETBook-Italic.designspace", "ETBookVariable-Italic", italic=True)
