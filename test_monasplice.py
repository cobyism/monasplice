"""Build from the pinned sources in .cache/ and read the output back.

Run the recipes one time to fill .cache/, then:
    uv run --with pytest --with fonttools pytest -q
"""
import subprocess
import sys
from pathlib import Path

import pytest
from fontTools.ttLib import TTFont

ROOT = Path(__file__).parent
VAR = ROOT / ".cache/monaspace-variable-v1.400/Variable Fonts"
NFM = ROOT / ".cache/nerd-fonts-monaspace-v3.5.1"
RESERVED = ["--reserved", "Argon", "Neon", "Xenon", "Radon", "Krypton"]

pytestmark = pytest.mark.skipif(
    not (VAR.is_dir() and NFM.is_dir()), reason="no sources in .cache/; run the build-radon-*.zsh recipes first"
)


def run(*args) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, ROOT / "monasplice.py", *map(str, args)], capture_output=True, text=True)


def static_args(out: Path, family: str = "Test Splice") -> list:
    return ["--family", family, "--out", out,
            "--regular", NFM / "MonaspiceNeNerdFontMono-Regular.otf",
            "--bold", NFM / "MonaspiceNeNerdFontMono-Bold.otf",
            "--italic", NFM / "MonaspiceRnNerdFontMono-Regular.otf",
            "--bold-italic", NFM / "MonaspiceRnNerdFontMono-Bold.otf"]


def variable_args(out: Path, family: str = "Test Splice Var") -> list:
    return ["--family", family, "--out", out,
            "--regular", VAR / "Monaspace Neon/Monaspace Neon Var.ttf",
            "--italic", VAR / "Monaspace Radon/Monaspace Radon Var.ttf"]


@pytest.fixture(scope="module")
def static_out(tmp_path_factory) -> Path:
    out = tmp_path_factory.mktemp("static")
    result = run(*static_args(out), *RESERVED)
    assert result.returncode == 0, result.stderr
    return out


@pytest.fixture(scope="module")
def variable_out(tmp_path_factory) -> Path:
    out = tmp_path_factory.mktemp("variable")
    result = run(*variable_args(out), *RESERVED)
    assert result.returncode == 0, result.stderr
    return out


def names(font: TTFont, *ids: int) -> list:
    return [font["name"].getDebugName(i) for i in ids]


@pytest.mark.parametrize("style, bold, italic", [
    ("Regular", False, False), ("Bold", True, False), ("Italic", False, True), ("Bold Italic", True, True),
])
def test_static_faces(static_out, style, bold, italic):
    ps = "TestSplice-" + style.replace(" ", "")
    font = TTFont(static_out / f"{ps}.otf")
    assert names(font, 1, 2, 4, 6, 16, 17) == ["Test Splice", style, f"Test Splice {style}", ps, None, None]
    selection = font["OS/2"].fsSelection
    assert bool(selection & 1) == italic
    assert bool(selection & 1 << 5) == bold
    assert bool(selection & 1 << 6) == (not bold and not italic)
    assert font["head"].macStyle == (1 if bold else 0) | (2 if italic else 0)
    assert font["OS/2"].usWeightClass == (700 if bold else 400)
    cff = font["CFF "].cff
    assert cff.fontNames == [ps]
    assert cff.topDictIndex[0].FamilyName == "Test Splice"


def test_static_italic_has_donor_glyphs(static_out):
    built = TTFont(static_out / "TestSplice-Italic.otf")
    donor = TTFont(NFM / "MonaspiceRnNerdFontMono-Regular.otf")
    assert built.getGlyphOrder() == donor.getGlyphOrder()


@pytest.mark.parametrize("italic", [False, True])
def test_variable_faces(variable_out, italic):
    font = TTFont(variable_out / ("TestSpliceVar-Italic[wdth,wght].ttf" if italic else "TestSpliceVar[wdth,wght].ttf"))
    style = "Italic" if italic else "Regular"

    assert [(a.axisTag, a.minValue, a.defaultValue, a.maxValue) for a in font["fvar"].axes] == [
        ("wght", 200, 400, 800), ("wdth", 100, 100, 125)]
    assert names(font, 1, 2, 6, 16, 17, 25) == [
        "Test Splice Var", style, f"TestSpliceVar-{style}", None, None, "TestSpliceVar" + ("Italic" if italic else "")]
    assert bool(font["OS/2"].fsSelection & 1) == italic
    assert font["head"].macStyle == (2 if italic else 0)
    assert font["OS/2"].usWeightClass == 400

    instances = font["fvar"].instances
    assert len(instances) == 21
    for instance in instances:
        sub, ps = names(font, instance.subfamilyNameID, instance.postscriptNameID)
        assert ("Italic" in sub) == italic
        assert ps == "TestSpliceVar-" + sub.replace(" ", "")
    assert ("Bold Italic" if italic else "Bold") in [names(font, i.subfamilyNameID)[0] for i in instances]

    stat = font["STAT"].table
    tags = [a.AxisTag for a in stat.DesignAxisRecord.Axis]
    assert tags == ["wght", "wdth", "ital"]
    ital = [v for v in stat.AxisValueArray.AxisValue if tags[v.AxisIndex] == "ital"]
    assert [(v.Value, names(font, v.ValueNameID)[0]) for v in ital] == [(1.0, "Italic") if italic else (0.0, "Roman")]
    if not italic:
        assert ital[0].LinkedValue == 1.0


def test_italic_slnt(tmp_path):
    assert run(*variable_args(tmp_path), "--italic-slnt", "-11", *RESERVED).returncode == 0
    assert TTFont(tmp_path / "TestSpliceVar-Italic[wdth,wght].ttf")["post"].italicAngle == -11
    assert TTFont(tmp_path / "TestSpliceVar[wdth,wght].ttf")["post"].italicAngle == 0
    assert run(*variable_args(tmp_path), "--italic-slnt", "-30").returncode == 2


@pytest.mark.parametrize("family, extra", [
    ("Monaspace Splice", []),            # declared in the font
    ("Neon Radon Mono", RESERVED),       # given with --reserved
])
def test_reserved_name_stops_build(tmp_path, family, extra):
    result = run(*static_args(tmp_path, family), *extra)
    assert result.returncode == 3
    assert not list(tmp_path.iterdir())


def test_metrics_mismatch_stops_build(tmp_path):
    odd = tmp_path / "odd.otf"
    font = TTFont(NFM / "MonaspiceRnNerdFontMono-Regular.otf")
    font["hhea"].ascent += 10
    font.save(odd)
    args = ["--family", "Test Splice", "--out", tmp_path / "out",
            "--regular", NFM / "MonaspiceNeNerdFontMono-Regular.otf", "--italic", odd]
    result = run(*args)
    assert result.returncode == 1 and "hhea.ascent" in result.stderr
    assert run(*args, "--force").returncode == 0


def test_static_and_variable_mixed(tmp_path):
    result = run("--family", "Test Splice", "--out", tmp_path,
                 "--regular", VAR / "Monaspace Neon/Monaspace Neon Var.ttf",
                 "--italic", NFM / "MonaspiceRnNerdFontMono-Regular.otf")
    assert result.returncode == 2
