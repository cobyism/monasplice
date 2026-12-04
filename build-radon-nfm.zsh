#!/usr/bin/env zsh
# Static families with Nerd Fonts icons ("Mono" variant): each upright Monaspace font
# with Monaspace Radon as its italic.
# Downloads the Nerd Fonts release to .cache/ and checks the SHA-256.
#   UPRIGHTS="Ne Kr" ./build-radon-nfm.zsh    build only some families (Ne Ar Xe Kr)
# --reserved: the Monaspace LICENSE file also reserves the subfamily names alone.
set -euo pipefail
root=${0:A:h}
version=v3.5.1
sha=7cdb44b7cd3855a231641b3cc4cf38f434d615d12e1c475eb86232868c667dc0
archive=$root/.cache/nerd-fonts-monaspace-$version.tar.xz
src=$root/.cache/nerd-fonts-monaspace-$version

mkdir -p $root/.cache
[[ -f $archive ]] || curl -fsSL -o $archive https://github.com/ryanoasis/nerd-fonts/releases/download/$version/Monaspace.tar.xz
print "$sha  $archive" | shasum -a 256 -c - >/dev/null
[[ -d $src ]] || { mkdir $src && tar -xJf $archive -C $src }

for code in ${=UPRIGHTS:-Ne Ar Xe Kr}; do
  [[ $code == (Ne|Ar|Xe|Kr) ]] || { print -u2 "unknown upright \"$code\""; exit 2 }
  $root/monasplice.py --family "Monasplice ${code}Rn NFM" --out $root/dist \
    --regular $src/Monaspice${code}NerdFontMono-Regular.otf \
    --bold $src/Monaspice${code}NerdFontMono-Bold.otf \
    --italic $src/MonaspiceRnNerdFontMono-Regular.otf \
    --bold-italic $src/MonaspiceRnNerdFontMono-Bold.otf \
    --reserved Argon Neon Xenon Radon Krypton "$@"
done
