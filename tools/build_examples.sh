#!/bin/sh
# Rebuild example JSON files from Mutopia LilyPond sources (run from repo root).
set -e
cd "$(dirname "$0")/.."
R=music/raw/mutopia/ftp
python3 -I tools/score_to_json.py $R/BachJS/BWV846/wtk1-prelude1/wtk1-prelude1.ly -o music/bach-prelude-c-bwv846.json \
  --id bach-prelude-c-bwv846 --title "Prelude in C major, BWV 846 (Well-Tempered Clavier I)" --composer "Johann Sebastian Bach" --year 1722 \
  --source-url "https://www.mutopiaproject.org/cgibin/piece-info.cgi?id=5" \
  --edition "Mutopia Project LilyPond edition Mutopia-2011/09/12-5 (source edition not stated); file ftp/BachJS/BWV846/wtk1-prelude1/wtk1-prelude1.ly in github.com/MutopiaProject/MutopiaProject" \
  --license "CC0-1.0 (music public domain)" --key "C major" --tempo 66 --keep-midi music/build/bwv846.mid
python3 -I tools/score_to_json.py $R/BeethovenLv/WoO59/fur_Elise_WoO59/fur_Elise_WoO59.ly -o music/beethoven-fur-elise-woo59.json \
  --id beethoven-fur-elise-woo59 --title "Für Elise (Bagatelle in A minor), WoO 59" --composer "Ludwig van Beethoven" --year 1810 \
  --source-url "https://www.mutopiaproject.org/cgibin/piece-info.cgi?id=931" \
  --edition "Mutopia Project LilyPond edition Mutopia-2015/08/18-931, after Breitkopf & Härtel 1888; repeats written out in playing order; file ftp/BeethovenLv/WoO59/fur_Elise_WoO59/fur_Elise_WoO59.ly in github.com/MutopiaProject/MutopiaProject" \
  --license "CC0-1.0 (music public domain)" --key "A minor" --time-sig 3/8 --tempo 60 --pickup 0.5 --unfold-repeats --keep-midi music/build/fur-elise.mid
