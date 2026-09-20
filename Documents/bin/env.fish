set -l tlroot /usr/local/texlive/2026
set -l tldist $tlroot/texmf-dist
set -l documents_dir (path resolve (dirname (status --current-filename))/..)
set -l fonts_dir $documents_dir/fonts
set -l system_fonts (string join : /System/Library/Fonts /Library/Fonts $HOME/Library/Fonts)
set -l local_fonts (string join : . $fonts_dir)

set -gx TLDIST $tldist
set -gx TEXMFCNF $tlroot
set -gx TEXINPUTS ".:$documents_dir:$tldist/tex//:"
set -gx TEXFORMATS ".:$documents_dir/fmt:$tldist/web2c:"
set -gx TFMFONTS ".:$fonts_dir:$tldist/fonts/tfm//:"
set -gx OPENTYPEFONTS "$local_fonts:$tldist/fonts/opentype//:$system_fonts:"
set -gx TRUETYPEFONTS "$local_fonts:$tldist/fonts/truetype//:$system_fonts:"
set -gx T1FONTS ".:$tldist/fonts/type1//:"
set -gx AFMFONTS ".:$tldist/fonts/afm//:"
set -gx ENCFONTS ".:$tldist/fonts/enc//:"
set -gx VFFONTS ".:$fonts_dir:$tldist/fonts/vf//:"
set -gx TEXFONTMAPS ".:$fonts_dir:$tlroot/texmf-var/fonts/map//:$tldist/fonts/map//:"
