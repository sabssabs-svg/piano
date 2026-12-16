#!/bin/bash
# Convert more Mutopia pieces (Dec 2026). Each source folder is copied and upgraded with convert-ly first.
cd "$(dirname "$0")/.."
R=music/raw/mutopia/ftp; W=music/raw/converted2; B=$(python3 -c "import lilypond;print(lilypond.executable().parent)")
M="https://www.mutopiaproject.org/cgibin/piece-info.cgi?id="
mkdir -p $W
conv(){ # relpath id title composer year mutopiaId license key time tempo pickup
  d=$W/$2; rm -rf $d; mkdir -p $d; cp -r "$R/$(dirname $1)"/. $d/
  f=$d/$(basename $1); for x in $d/*.ly $d/*.ily; do [ -f "$x" ] && $B/convert-ly -e "$x" >/dev/null 2>&1; done
  extra=(); [ -n "${11}" ] && extra=(--pickup "${11}"); [ "${12}" = scheme ] && extra+=(--allow-scheme); [ -n "${13}" ] && extra+=(--quantize "${13}")  # only after reviewing the file: layout-only Scheme
  python3 -I tools/score_to_json.py "$f" -o "music/$2.json" --id "$2" --title "$3" --composer "$4" --year "$5" \
    --source-url "$M$6" --edition "Mutopia Project LilyPond edition (id $6), ftp/$1 in github.com/MutopiaProject/MutopiaProject; syntax updated with convert-ly; repeats written out" \
    --license "$7 (music public domain)" --key "$8" --time-sig "$9" --tempo "${10}" --unfold-repeats --keep-midi "music/build/$2.mid" "${extra[@]}" \
    > "music/build/$2.log" 2>&1 && echo "OK $2" || { echo "FAIL $2: $(tail -1 music/build/$2.log)"; }
}
conv BachJS/BWVAnh114/anna-magdalena-04/anna-magdalena-04.ly bach-minuet-g-anh114 "Minuet in G, BWV Anh. 114" "Johann Sebastian Bach (attr.; by Christian Petzold)" 1725 75 CC0-1.0 "G major" 3/4 120 ""
conv BachJS/BWVAnh115/anna-magdalena-05/anna-magdalena-05.ly bach-minuet-g-minor-anh115 "Minuet in G minor, BWV Anh. 115" "Johann Sebastian Bach (attr.; by Christian Petzold)" 1725 76 CC0-1.0 "G minor" 3/4 120 ""
conv BachJS/BWVAnh116/anna-magdalena-07/anna-magdalena-07.ly bach-minuet-g-anh116 "Minuet in G, BWV Anh. 116" "Johann Sebastian Bach (attr.)" 1725 77 CC0-1.0 "G major" 3/4 120 ""
conv BachJS/BWV999/Bach_Prelude_BWV999/Bach_Prelude_BWV999.ly bach-prelude-bwv999 "Prelude, BWV 999 (this edition in D minor)" "Johann Sebastian Bach" 1720 60 CC0-1.0 "D minor" 3/4 90 ""
conv BachJS/BWV779/bach-invention-08/bach-invention-08.ly bach-invention-8-bwv779 "Invention No. 8 in F major, BWV 779" "Johann Sebastian Bach" 1723 61 CC0-1.0 "F major" 3/4 100 "" scheme
conv BurgmullerJFF/O100/25EF-01/25EF-01.ly burgmuller-candeur-op100-1 "La Candeur, Op. 100 No. 1" "Friedrich Burgmüller" 1851 202 CC0-1.0 "C major" 4/4 120 ""
conv BurgmullerJFF/O100/25EF-02/25EF-02.ly burgmuller-arabesque-op100-2 "Arabesque, Op. 100 No. 2" "Friedrich Burgmüller" 1851 203 CC0-1.0 "A minor" 2/4 120 ""
conv BurgmullerJFF/O100/25EF-03/25EF-03.ly burgmuller-pastorale-op100-3 "La Pastorale, Op. 100 No. 3" "Friedrich Burgmüller" 1851 218 CC0-1.0 "G major" 6/8 100 ""
conv BurgmullerJFF/O100/25EF-05/25EF-05.ly burgmuller-innocence-op100-5 "Innocence, Op. 100 No. 5" "Friedrich Burgmüller" 1851 214 CC0-1.0 "F major" 3/4 110 ""
conv ChopinFF/O28/Chop-28-20/Chop-28-20.ly chopin-prelude-op28-20 "Prelude in C minor, Op. 28 No. 20" "Frédéric Chopin" 1839 472 CC0-1.0 "C minor" 4/4 50 "" scheme
# Not used: 23 notes after the grace note in bar 11 come out a beat late.
# conv ChopinFF/O28/Chop-28-7/Chop-28-7-lys/chopin_prelude_op28_no7.ly chopin-prelude-op28-7 "Prelude in A major, Op. 28 No. 7" "Frédéric Chopin" 1839 470 CC0-1.0 "A major" 3/4 66 1
conv BeethovenLv/O27/moonlight/moonlight-lys/moonlight1-a4.ly beethoven-moonlight-op27-2-1 "Sonata No. 14 'Moonlight', Op. 27 No. 2, I" "Ludwig van Beethoven" 1801 276 "CC BY-SA 2.5" "C# minor" 2/2 54 "" scheme 12  # 1/12 grid keeps dotted rhythms against triplets
