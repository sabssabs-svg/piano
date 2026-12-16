#!/bin/bash
# Convert Stage 2 shortlist pieces from Mutopia LilyPond sources.
cd "$(dirname "$0")/.."
R=music/raw/mutopia/ftp
M="https://www.mutopiaproject.org/cgibin/piece-info.cgi?id="
conv(){ # src id title composer year mutopiaId license key time tempo pickup
  extra=(); [ -n "${11}" ] && extra=(--pickup "${11}")
  python3 -I tools/score_to_json.py "$R/$1" -o "music/$2.json" --id "$2" --title "$3" --composer "$4" --year "$5" \
    --source-url "$M$6" --edition "Mutopia Project LilyPond edition (id $6), file ftp/$1 in github.com/MutopiaProject/MutopiaProject; repeats written out" \
    --license "$7 (music public domain)" --key "$8" --time-sig "$9" --tempo "${10}" --unfold-repeats --keep-midi "music/build/$2.mid" "${extra[@]}" \
    > "music/build/$2.log" 2>&1 && echo "OK $2" || echo "FAIL $2"
}
conv BachJS/BWV772/bach-invention-01/bach-invention-01.ly bach-invention-1-bwv772 "Invention No. 1 in C major, BWV 772" "Johann Sebastian Bach" 1723 40 "CC BY-SA 4.0" "C major" 4/4 72 "" &
conv MozartWA/KV545/K545-1/K545-1.ly mozart-sonata-k545-1 "Piano Sonata in C major, K. 545, I. Allegro" "Wolfgang Amadeus Mozart" 1788 998 "CC BY-SA 4.0" "C major" 4/4 120 "" &
wait
conv ChopinFF/O28/Chop-28-4/Chop-28-4.ly chopin-prelude-op28-4 "Prelude in E minor, Op. 28 No. 4" "Frédéric Chopin" 1839 468 "CC0-1.0" "E minor" 2/2 50 1 &
conv SchumannR/O15/SchumannOp15No07/SchumannOp15No07.ly schumann-traumerei-op15-7 "Träumerei, Op. 15 No. 7" "Robert Schumann" 1838 504 "CC0-1.0" "F major" 4/4 60 1 &
wait
conv SatieE/gymnopedie_1/gymnopedie_1.ly satie-gymnopedie-1 "Gymnopédie No. 1" "Erik Satie" 1888 37 "CC0-1.0" "D major" 3/4 66 "" &
conv ScarlattiD/K11/sonatensatz/sonatensatz.ly scarlatti-sonata-k11 "Sonata in C minor, K. 11" "Domenico Scarlatti" 1738 141 "CC0-1.0" "C minor" 4/4 80 "" &
wait
conv HaydnFJ/HOB-XVI-27/hob-xvi-27-i-allegro-con-brio/hob-xvi-27-i-allegro-con-brio.ly haydn-sonata-hob16-27-1 "Sonata in G major, Hob. XVI:27, I. Allegro con brio" "Joseph Haydn" 1776 185 "CC0-1.0" "G major" 2/4 100 0.5 &
conv GriegE/O12/No03_Albumblatt/No03_Albumblatt.ly grieg-albumblatt-op12-7 "Albumblatt, Op. 12 No. 7" "Edvard Grieg" 1867 2194 "CC BY-SA 4.0" "E minor" 2/4 72 0.5 &
wait
conv TchaikovskyPI/O39/05MarchOfTheWoodenSoldiers/05MarchOfTheWoodenSoldiers.ly tchaikovsky-wooden-soldiers-op39-5 "March of the Wooden Soldiers, Op. 39 No. 5" "Pyotr Ilyich Tchaikovsky" 1878 1806 "CC0-1.0" "D major" 2/4 100 "" &
wait
