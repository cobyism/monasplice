#!/usr/bin/env zsh
# Make the release archives in dist/release/ from the fonts in dist/.
# Run both build-radon-*.zsh recipes first.
#   ./package.zsh v0.1.0
# Each archive holds the fonts, the licence of the source fonts (OFL.txt) and NOTICE.txt.
set -euo pipefail
root=${0:A:h}
version=${1:?usage: package.zsh VERSION}
out=$root/dist/release
monaspace=v1.400
nerdfonts=v3.5.1

rm -rf $out
mkdir -p $out/var $out/nfm
cp $root/dist/Monasplice*RnVar*.ttf $root/.cache/monaspace-variable-$monaspace/LICENSE $out/var/
cp $root/dist/Monasplice*RnNFM-*.otf $root/.cache/nerd-fonts-monaspace-$nerdfonts/LICENSE $out/nfm/

notice() {  # $1 = description of the source fonts, $2 = list of changes
  cat <<TXT
Monasplice fonts, release $version

These fonts are Modified Versions of $1.
Copyright (c) 2023, GitHub https://github.com/githubnext/monaspace
They are licensed under the SIL Open Font License, Version 1.1. See OFL.txt.

Changes from the source fonts:
$2

The upright faces come from one Monaspace font. The italic faces come from
Monaspace Radon. Glyphs, features and metrics are not changed.

Built with monasplice. This project is not affiliated with GitHub or Nerd Fonts.
TXT
}

mv $out/var/LICENSE $out/var/OFL.txt
notice "the Monaspace $monaspace variable fonts" \
"- Family, style and PostScript names; style bits.
- The slnt axis is removed. The default weight is 400.
- Named instances are renamed. STAT is built again with an ital axis." > $out/var/NOTICE.txt

mv $out/nfm/LICENSE $out/nfm/OFL.txt
notice "Monaspace, as patched by Nerd Fonts $nerdfonts (Mono variant)" \
"- Family, style and PostScript names; style bits.
The icon glyphs that Nerd Fonts adds have their own licences:
https://github.com/ryanoasis/nerd-fonts/blob/$nerdfonts/LICENSE" > $out/nfm/NOTICE.txt

(cd $out/var && zip -q ../monasplice-radon-var-$version.zip *)
(cd $out/nfm && zip -q ../monasplice-radon-nfm-$version.zip *)
rm -r $out/var $out/nfm
ls -l $out
