#!/usr/bin/env zsh
# Variable families (wght, wdth): each upright Monaspace font with Monaspace Radon as its italic.
# Downloads the upstream variable fonts to .cache/ and checks the SHA-256.
#   UPRIGHTS="Ne Kr" ./build-radon-var.zsh    build only some families (Ne Ar Xe Kr)
#   ./build-radon-var.zsh --italic-slnt -11   more arguments go to monasplice.py
# --reserved: the Monaspace LICENSE file also reserves the subfamily names alone.
set -euo pipefail
root=${0:A:h}
version=v1.400
sha=b69a7f2a3c455c89dcb6cc23b61bb3fb8beecba728ccdebeccd80577e58de0c8
license_sha=0e84e5f7dd6f05e74a00f2fb828ca43e489d954f5509ff0fa439ea18c0d35fe9
zip=$root/.cache/monaspace-variable-$version.zip
src=$root/.cache/monaspace-variable-$version
typeset -A names=(Ne Neon Ar Argon Xe Xenon Kr Krypton)

mkdir -p $root/.cache
[[ -f $zip ]] || curl -fsSL -o $zip https://github.com/githubnext/monaspace/releases/download/$version/monaspace-variable-$version.zip
print "$sha  $zip" | shasum -a 256 -c - >/dev/null
[[ -d $src ]] || unzip -q $zip -d $src
# The upstream zip has no licence file; package.zsh puts this one in the release archive.
[[ -f $src/LICENSE ]] || curl -fsSL -o $src/LICENSE https://raw.githubusercontent.com/githubnext/monaspace/$version/LICENSE
print "$license_sha  $src/LICENSE" | shasum -a 256 -c - >/dev/null

for code in ${=UPRIGHTS:-Ne Ar Xe Kr}; do
  name=${names[$code]:?unknown upright "$code"}
  $root/monasplice.py --family "Monasplice ${code}Rn Var" --out $root/dist \
    --regular "$src/Variable Fonts/Monaspace $name/Monaspace $name Var.ttf" \
    --italic "$src/Variable Fonts/Monaspace Radon/Monaspace Radon Var.ttf" \
    --reserved Argon Neon Xenon Radon Krypton "$@"
done
