# monasplice

[Monaspace](https://github.com/githubnext/monaspace) font families with
Monaspace Radon as the italic.

![Four Monasplice families: Neon, Argon, Xenon and Krypton upright text, each with Radon italic](docs/specimen.png)

Some applications let you set a separate font for italic text. Many do not:
they ask the operating system for the italic of the selected family.
Each Monasplice family is one upright Monaspace font with Radon as its Italic
and Bold Italic, so the pairing works in all applications.

monasplice is also a general tool. It can make a family from the faces of
other fonts that share metrics. See [Other fonts](#other-fonts).

## Families

| Upright | Variable (`wght`, `wdth`) | Static, with Nerd Fonts icons |
| --- | --- | --- |
| Neon | Monasplice NeRn Var | Monasplice NeRn NFM |
| Argon | Monasplice ArRn Var | Monasplice ArRn NFM |
| Xenon | Monasplice XeRn Var | Monasplice XeRn NFM |
| Krypton | Monasplice KrRn Var | Monasplice KrRn NFM |

- Variable families: weight 200 to 800, width 100 to 125, in the upright and
  the italic file. They have no Nerd Fonts icons.
- Static families: Regular, Bold, Italic and Bold Italic, from the Nerd Fonts
  "Mono" variant.
- OpenType features (texture healing, ligatures, stylistic sets) work as they
  do in the source fonts.

The names do not contain "Monaspace", "Neon" or "Radon" because those are
Reserved Font Names. See [Licences](#licences).

## Install

Download an archive from the [latest release](../../releases/latest):

- `monasplice-radon-var-<version>.zip`: the four variable families.
- `monasplice-radon-nfm-<version>.zip`: the four static families.

Install the font files the way your operating system installs fonts, then
select a family by its name from the table.

## Build

The recipes need [uv](https://docs.astral.sh/uv/), `zsh`, `curl`, `tar`,
`unzip` and `shasum`. Each recipe downloads a pinned upstream release to
`.cache/`, checks its SHA-256 and writes the families to `dist/`.

```sh
./build-radon-var.zsh    # Monaspace v1.400 variable fonts
./build-radon-nfm.zsh    # Nerd Fonts v3.5.1 Monaspace, Mono variant
```

Options:

```sh
UPRIGHTS="Ne Kr" ./build-radon-var.zsh     # only some families (Ne Ar Xe Kr)
./build-radon-var.zsh --italic-slnt -11    # slanted Radon; the default is upright Radon
```

## Other fonts

`monasplice.py` has no Monaspace-specific code. The script declares its one
dependency, [fontTools](https://github.com/fonttools/fonttools), inline, so
uv is the only requirement.

Static fonts. `--regular` and `--italic` are necessary; `--bold` and
`--bold-italic` are optional.

```sh
./monasplice.py --family "My Family" --out dist \
  --regular A-Regular.otf --bold A-Bold.otf \
  --italic B-Regular.otf --bold-italic B-Bold.otf
```

Variable fonts. Give `--regular` and `--italic` only.

```sh
./monasplice.py --family "My Family Var" --out dist \
  --regular A-Var.ttf --italic B-Var.ttf
```

The source fonts must share metrics. The build stops when:

- The faces do not share units per em, vertical metrics or the advance width
  of the space (exit 1). `--force` builds anyway; text will not align.
- The axes of two variable fonts differ (exit 1).
- Static and variable fonts are mixed (exit 2).
- The new family name contains a Reserved Font Name (exit 3).

## How it works

A family is a set of font files that share a family name and carry style
bits. monasplice does not move or change glyphs. It copies each source file
and rewrites only the data that links the files:

| Table | Change |
| --- | --- |
| `name` | Family, style, full and PostScript names (IDs 1, 2, 3, 4, 6, 25). IDs 16, 17, 21 and 22 are removed. |
| `OS/2` | `fsSelection` italic, bold and regular bits; `usWeightClass`. |
| `head` | `macStyle` bold and italic bits. |
| `CFF ` | Font name, `FullName`, `FamilyName`, `Weight`. |
| `fvar`, `STAT` | Variable fonts only. |

Variable fonts become two files, an upright file and an italic file, which is
the usual structure of a variable family with italics:

- The `slnt` axis is removed from each file. All other axes stay.
- `--italic-slnt DEG` sets the slant of the italic face. The default is 0.
- If the `wght` axis includes 400, 400 becomes the default weight.
- Named instances get style names that agree with their file ("Bold" becomes
  "Bold Italic" in the italic file).
- `STAT` is built again with an `ital` axis that links the two files.

## Limits

- Glyphs are not scaled or re-spaced.
- Static builds make four styles: Regular, Bold, Italic, Bold Italic.
- A font with an `ital` axis in `fvar` is not handled.

## Development

```sh
uv run --with pytest --with fonttools pytest -q    # run the recipes first; tests read .cache/
swift tools/specimen.swift dist docs/specimen.png  # macOS only
./package.zsh v0.1.0                               # release archives in dist/release/
```

A pushed tag (`v0.1.0`) starts `.github/workflows/release.yml`, which builds,
tests and packages the families and attaches the archives to a GitHub release.
Built fonts are not kept in git.

## Licences

The code is MIT licensed. See [LICENSE](LICENSE).

The fonts that monasplice writes are Modified Versions of their sources and
keep the licence of those sources. The release archives contain that licence
(`OFL.txt`) and a `NOTICE.txt` that lists the changes.

[Monaspace](https://github.com/githubnext/monaspace) is copyright GitHub and
licensed under the SIL Open Font License 1.1, with Reserved Font Names
"Monaspace", "Argon", "Neon", "Xenon", "Radon" and "Krypton". The static
families also contain icon glyphs added by
[Nerd Fonts](https://github.com/ryanoasis/nerd-fonts), which have their own
licences. This project is not affiliated with GitHub or with Nerd Fonts.

For other fonts: a Modified Version must not use a Reserved Font Name.
monasplice reads the reserved names that a source font declares in its `name`
table and stops if the new family name contains one. Some licence files
reserve more names than the font file declares; give those with
`--reserved NAME...`.
