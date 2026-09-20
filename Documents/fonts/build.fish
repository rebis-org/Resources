#!/usr/bin/env fish

set -l font_dir (path resolve (dirname (status --current-filename)))
source $font_dir/../bin/env.fish
cd $font_dir

for face in docfs dockt docht docst docxbs docfp
    uppltotf shared.jpl "$face.tfm"; or exit 1
end

python3 makevf.py; or exit 1

set -l lm $TLDIST/fonts/opentype/public/lm
for spec in lmroman10-regular.otf:docwestr lmroman10-bold.otf:docwestb lmmono10-regular.otf:docmono
    set -l f (string split -m1 : -- $spec)
    ttf2tfm "$lm/$f[1]" -q -T 8r.enc "$f[2].tfm"; or exit 1
    ptftopl "$f[2].tfm" "$f[2].pl"; or exit 1
    cat shared.lig >> "$f[2].pl"; or exit 1
    ppltotf "$f[2].pl" "$f[2].tfm"; or exit 1
    rm "$f[2].pl"
end

ls -l *.tfm
