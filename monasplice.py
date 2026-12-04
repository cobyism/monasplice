#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["fonttools>=4.50"]
# ///
"""Build one font family from faces of different families.

Each input file becomes one style (Regular, Bold, Italic, Bold Italic) of a
new family. Glyphs are not changed: only the name table, the style bits and
the CFF names are rewritten, so applications link the files as one family.

    ./monasplice.py --family "Monasplice NeRn NFM" --out dist \\
        --regular Neon-Regular.otf --bold Neon-Bold.otf \\
        --italic Radon-Regular.otf --bold-italic Radon-Bold.otf

Variable fonts: give only --regular and --italic. Each file loses its slnt
axis and keeps the others (wght, wdth), so the result is an upright file and
an italic file of one variable family. --italic-slnt sets the slant of the
italic face (0 keeps the donor font upright).

    ./monasplice.py --family "Monasplice NeRn Var" --out dist \\
        --regular "Monaspace Neon Var.ttf" --italic "Monaspace Radon Var.ttf"

The build stops if the faces do not share metrics (units per em, vertical
metrics, advance width of the space). Use --force to build anyway.

The build also stops if the new family name contains a Reserved Font Name
that a source font declares (SIL Open Font License 1.1, condition 3). Use
--reserved for names that are in the licence file but not in the font.

This tool is MIT licensed. The fonts it writes keep the licence of their
sources.
"""
import argparse
import re
import sys
from pathlib import Path

from fontTools.otlLib.builder import buildStatTable
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

# flag -> (style name, bold, italic)
STYLES = {
    "regular": ("Regular", False, False),
    "bold": ("Bold", True, False),
    "italic": ("Italic", False, True),
    "bold_italic": ("Bold Italic", True, True),
}

# Typographic family/subfamily, WWS names and variations PostScript prefix.
# They override IDs 1 and 2 if they stay, so they are removed.
STALE_NAME_IDS = {16, 17, 21, 22, 25}


def reserved_names(font: TTFont) -> set[str]:
    """Reserved Font Names declared in the copyright, trademark or licence records."""
    found: set[str] = set()
    for name_id in (0, 7, 13):
        text = font["name"].getDebugName(name_id) or ""
        match = re.search(r"Reserved Font Names?(.*)", text, re.IGNORECASE | re.DOTALL)
        if match:
            found.update(q for pair in re.findall(r"'([^']+)'|\"([^\"]+)\"", match.group(1)) for q in pair if q)
    return found


def metrics(font: TTFont) -> dict[str, int]:
    hhea, os2 = font["hhea"], font["OS/2"]
    space = font.getBestCmap()[0x20]
    return {
        "unitsPerEm": font["head"].unitsPerEm,
        "hhea.ascent": hhea.ascent,
        "hhea.descent": hhea.descent,
        "hhea.lineGap": hhea.lineGap,
        "OS/2.sTypoAscender": os2.sTypoAscender,
        "OS/2.sTypoDescender": os2.sTypoDescender,
        "OS/2.sTypoLineGap": os2.sTypoLineGap,
        "OS/2.usWinAscent": os2.usWinAscent,
        "OS/2.usWinDescent": os2.usWinDescent,
        "advance(space)": font["hmtx"][space][0],
    }


def pin_slant(font: TTFont, slnt: float) -> TTFont:
    """Remove the slnt axis at one value. Make 400 the default weight if the axis has it,
    so that applications without variable font support show Regular."""
    axes = {a.axisTag: a for a in font["fvar"].axes}
    limits: dict = {}
    if "slnt" in axes:
        axis = axes["slnt"]
        if not axis.minValue <= slnt <= axis.maxValue:
            raise ValueError(f"slnt={slnt} is outside the axis range {axis.minValue}..{axis.maxValue}")
        limits["slnt"] = slnt
    wght = axes.get("wght")
    if wght and wght.minValue <= 400 <= wght.maxValue and wght.defaultValue != 400:
        limits["wght"] = (wght.minValue, 400, wght.maxValue)
    return instancer.instantiateVariableFont(font, limits) if limits else font


def rename_instances(font: TTFont, ps_family: str, italic: bool) -> None:
    """Give each named instance a style name that agrees with the face it is in."""
    name = font["name"]
    for instance in font["fvar"].instances:
        style = name.getDebugName(instance.subfamilyNameID) or "Regular"
        style = " ".join(w for w in style.split() if w != "Italic") or "Regular"
        if italic:
            style = "Italic" if style == "Regular" else f"{style} Italic"
        instance.subfamilyNameID = name.addMultilingualName({"en": style}, font, mac=False, minNameID=255)
        ps = f"{ps_family}-{style.replace(' ', '')}"
        instance.postscriptNameID = name.addMultilingualName({"en": ps}, font, mac=False, minNameID=255)


def rebuild_stat(font: TTFont, italic: bool) -> None:
    """Build STAT again: keep the values of the axes that remain, and add an ital axis
    that links the upright file to the italic file. Call before relabel(), because
    the old STAT can refer to name IDs that relabel() rewrites."""
    name = font["name"]
    fvar_axes = font["fvar"].axes
    values: dict[str, list[dict]] = {a.axisTag: [] for a in fvar_axes}
    old = font["STAT"].table if "STAT" in font else None
    if old is not None and old.AxisValueArray:
        tags = [a.AxisTag for a in old.DesignAxisRecord.Axis]
        for av in old.AxisValueArray.AxisValue:
            if av.Format == 4 or tags[av.AxisIndex] not in values:
                continue
            value = {"name": name.getDebugName(av.ValueNameID), "flags": av.Flags}
            if av.Format == 2:
                value.update(nominalValue=av.NominalValue, rangeMinValue=av.RangeMinValue,
                             rangeMaxValue=av.RangeMaxValue)
            else:
                value["value"] = av.Value
                if av.Format == 3:
                    value["linkedValue"] = av.LinkedValue
            values[tags[av.AxisIndex]].append(value)
    axes = [
        dict(tag=a.axisTag, name=name.getDebugName(a.axisNameID) or a.axisTag, ordering=i, values=values[a.axisTag])
        for i, a in enumerate(fvar_axes)
    ]
    ital = dict(value=1, name="Italic") if italic else dict(value=0, name="Roman", flags=0x2, linkedValue=1)
    axes.append(dict(tag="ital", name="Italic", ordering=len(axes), values=[ital]))
    buildStatTable(font, axes, elidedFallbackName=2)


def relabel(font: TTFont, family: str, style: str, bold: bool, italic: bool,
            weight: int | None = None, ps_prefix: str | None = None) -> str:
    """Rewrite names and style bits in place. Return the PostScript name.
    Variable fonts: give weight (the default of the wght axis) and ps_prefix (name ID 25)."""
    full = f"{family} {style}"
    ps = f"{family}-{style}".replace(" ", "")
    values = {1: family, 2: style, 3: f"{ps};monasplice", 4: full, 6: ps}
    if ps_prefix:
        values[25] = ps_prefix

    name = font["name"]
    name.names = [n for n in name.names if n.nameID not in STALE_NAME_IDS]
    for record in name.names:
        if record.nameID in values:
            record.string = values[record.nameID]
    for name_id, value in values.items():
        if not any(n.nameID == name_id for n in name.names):
            name.setName(value, name_id, 3, 1, 0x409)

    os2 = font["OS/2"]
    selection = os2.fsSelection & ~0b1100001  # clear ITALIC, BOLD, REGULAR
    selection |= (1 if italic else 0) | (1 << 5 if bold else 0)
    if not (bold or italic):
        selection |= 1 << 6
    os2.fsSelection = selection
    os2.usWeightClass = weight or (700 if bold else 400)
    font["head"].macStyle = (1 if bold else 0) | (2 if italic else 0)

    if "CFF " in font:
        cff = font["CFF "].cff
        cff.fontNames[0] = ps
        top = cff.topDictIndex[0]
        top.FullName = full
        top.FamilyName = family
        top.Weight = "Bold" if bold else "Regular"
    return ps


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--family", required=True, help="name of the new family")
    parser.add_argument("--out", type=Path, default=Path("dist"))
    parser.add_argument("--regular", type=Path, required=True)
    parser.add_argument("--italic", type=Path, required=True)
    parser.add_argument("--bold", type=Path)
    parser.add_argument("--bold-italic", type=Path)
    parser.add_argument("--force", action="store_true", help="build with different metrics")
    parser.add_argument("--italic-slnt", type=float, default=0.0, metavar="DEG",
                        help="variable fonts: slnt value of the italic face (default 0)")
    parser.add_argument("--reserved", nargs="*", default=[], metavar="NAME",
                        help="more Reserved Font Names that the family name must not contain")
    args = parser.parse_args()

    faces = {k: getattr(args, k) for k in STYLES if getattr(args, k)}
    fonts = {k: TTFont(path) for k, path in faces.items()}
    variable = [k for k, f in fonts.items() if "fvar" in f]
    if variable and (len(variable) != len(fonts) or set(fonts) != {"regular", "italic"}):
        print("error: variable fonts need --regular and --italic only, and both must be variable", file=sys.stderr)
        return 2

    reserved = set(args.reserved)
    for font in fonts.values():
        reserved |= reserved_names(font)
    used = sorted(r for r in reserved if r.casefold() in args.family.casefold())
    if used:
        print(f"error: family name {args.family!r} contains Reserved Font Name(s): {', '.join(used)}", file=sys.stderr)
        return 3

    if variable:
        try:
            fonts = {k: pin_slant(f, args.italic_slnt if k == "italic" else 0.0) for k, f in fonts.items()}
        except ValueError as error:
            print(f"error: {error}", file=sys.stderr)
            return 2
        spans = {k: [(a.axisTag, a.minValue, a.defaultValue, a.maxValue) for a in f["fvar"].axes] if "fvar" in f else []
                 for k, f in fonts.items()}
        if not spans["regular"]:
            print("error: no axis remains after slnt is removed; use the static fonts", file=sys.stderr)
            return 2
        if spans["regular"] != spans["italic"] and not args.force:
            print(f"error: axes differ: regular {spans['regular']}, italic {spans['italic']}", file=sys.stderr)
            return 1

    reference = metrics(fonts["regular"])
    mismatch = False
    for key, font in fonts.items():
        for field, value in metrics(font).items():
            if value != reference[field]:
                mismatch = True
                print(f"metrics: {faces[key].name} {field}={value}, regular has {reference[field]}", file=sys.stderr)
    if mismatch and not args.force:
        print("error: metrics differ; the grid will not align. Use --force to build anyway.", file=sys.stderr)
        return 1

    args.out.mkdir(parents=True, exist_ok=True)
    for key, font in fonts.items():
        style, bold, italic = STYLES[key]
        if variable:
            ps_family = args.family.replace(" ", "")
            tags = ",".join(sorted(a.axisTag for a in font["fvar"].axes))
            rename_instances(font, ps_family, italic)
            rebuild_stat(font, italic)
            default_weight = next((round(a.defaultValue) for a in font["fvar"].axes if a.axisTag == "wght"), None)
            relabel(font, args.family, style, bold, italic, weight=default_weight,
                    ps_prefix=ps_family + ("Italic" if italic else ""))
            target = args.out / f"{ps_family}{'-Italic' if italic else ''}[{tags}]{faces[key].suffix}"
        else:
            ps = relabel(font, args.family, style, bold, italic)
            target = args.out / f"{ps}{faces[key].suffix}"
        font.save(target)
        print(f"{target}  <-  {faces[key].name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
