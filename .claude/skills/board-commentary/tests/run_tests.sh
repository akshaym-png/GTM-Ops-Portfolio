#!/bin/bash
# Test suite for the board-commentary skill. Works from any folder and from a fresh clone.
#   bash .claude/skills/board-commentary/tests/run_tests.sh
# Needs the repo venv with duckdb (.venv/bin/python), or set PY to another Python that has it.
# The pages under test are fixtures (tests/fixtures/commentary-*.md), because the real pages
# live in board-metrics/output/, which is gitignored. Step 0 regenerates output/ with run.py.
# Scratch files go to a temp folder that is removed on exit; the repo is only written by run.py.
TESTS="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO="$(cd "$TESTS/../../../.." && pwd)"
PY="${PY:-$REPO/.venv/bin/python}"
S="$REPO/.claude/skills/board-commentary/scripts"
OUT="$REPO/board-metrics/output"
T="$(mktemp -d)"
trap 'rm -rf "$T"' EXIT
PAGES="$T/pages"; mkdir -p "$PAGES"
cp "$TESTS"/fixtures/commentary-*.md "$PAGES"/
cd "$REPO" || exit 2
if [ ! -x "$PY" ]; then echo "No Python at $PY. Create the venv (duckdb) or set PY."; exit 2; fi

echo "=== T0 setup: run.py regenerates board-metrics/output, check.py must exit 0"
"$PY" board-metrics/run.py > "$T/run0.txt"; r=$?
"$PY" board-metrics/check.py; c=$?
echo "run.py exit=$r check.py exit=$c"
if [ $r -ne 0 ] || [ $c -ne 0 ]; then echo "Setup failed: the skill would stop here. No tests run."; exit 1; fi
echo

PASSES=0; FAILS=0
result() { if [ "$1" = ok ]; then PASSES=$((PASSES+1)); echo ">>> TEST PASS: $2"; else FAILS=$((FAILS+1)); echo ">>> TEST FAIL: $2"; fi; echo; }
expect_exit() { # want_zero|want_nonzero, actual exit, label
  if { [ "$1" = zero ] && [ "$2" -eq 0 ]; } || { [ "$1" = nonzero ] && [ "$2" -ne 0 ]; }; then result ok "$3"; else result bad "$3 (exit $2)"; fi; }

SHA_BEFORE=$(shasum "$REPO/board-metrics/events.csv")

echo "=== T1 happy path 2026-11: trace, flag coverage, clean copy"
python3 $S/trace_numbers.py $PAGES/commentary-2026-11.md; a=$?
python3 $S/check_page.py $PAGES/commentary-2026-11.md; b=$?
python3 $S/strip_tags.py $PAGES/commentary-2026-11.md; c=$?
grep -c "<!--" $PAGES/commentary-2026-11.clean.md; d=$?   # grep exit 1 = no tags left
echo "trace=$a check_page=$b strip=$c tags_left_grep_exit=$d"
[ $a -eq 0 ] && [ $b -eq 0 ] && [ $c -eq 0 ] && [ $d -eq 1 ] && result ok T1 || result bad T1

echo "=== T2 swap NRR and GRR values on a copy (tags unchanged): trace must fail on both"
sed -e 's/retention.nrr_pct@2026-11-->121.3%/retention.nrr_pct@2026-11-->XX/g' \
    -e 's/retention.grr_pct@2026-11-->68.6%/retention.grr_pct@2026-11-->121.3%/g' \
    -e 's/retention.nrr_pct@2026-11-->XX/retention.nrr_pct@2026-11-->68.6%/g' \
    $PAGES/commentary-2026-11.md > $T/swap.md
python3 $S/trace_numbers.py $T/swap.md | grep -E "FAIL|problems|  - "; e=${PIPESTATUS[0]}
n=$(python3 $S/trace_numbers.py $T/swap.md | grep -cE "^FAIL retention\.(nrr|grr)_pct")
echo "exit=$e, failing NRR/GRR figures=$n"
[ $e -ne 0 ] && [ "$n" -eq 4 ] && result ok T2 || result bad T2

echo "=== T2b one tag's month changed to 2026-10 (value left as is): trace must fail"
sed 's/bridge.end_arr@2026-11-->\$6,733,200 |/bridge.end_arr@2026-10-->$6,733,200 |/' $PAGES/commentary-2026-11.md > $T/month.md
python3 $S/trace_numbers.py $T/month.md | grep -E "FAIL|problems|  - "; expect_exit nonzero ${PIPESTATUS[0]} T2b

echo "=== T3 an untagged number added to a copy: trace must fail"
sed 's/^- No customers came back this month/- Logo count was 37. No customers came back this month/' $PAGES/commentary-2026-11.md > $T/plant.md
python3 $S/trace_numbers.py $T/plant.md | grep -E "FAIL|problems|  - "; expect_exit nonzero ${PIPESTATUS[0]} T3

echo "=== T4 2026-11 headline names the C150 flag and its lines; removing it from the headline must fail"
sed -n '/^## Headline/,/^## ARR/p' $PAGES/commentary-2026-11.md | sed 's/<!--[^>]*-->//g'
python3 $S/check_page.py $PAGES/commentary-2026-11.md > /dev/null; a=$?
sed '/^One open data flag changes/d' $PAGES/commentary-2026-11.md > $T/nohead.md
python3 $S/check_page.py $T/nohead.md; b=$?
[ $a -eq 0 ] && [ $b -ne 0 ] && result ok T4 || result bad T4

echo "=== T5 C004: zero what-if change in 2026-11, page says 'no effect', never 'not adjusted'"
awk -F, '$1=="cancel_new_same_day:C004" && $5=="2026-11"' $OUT/flag_impact.csv
nz=$(awk -F, '$1=="cancel_new_same_day:C004" && $5=="2026-11" && $10!=0' $OUT/flag_impact.csv | wc -l | tr -d ' ')
grep -n "E00276" $PAGES/commentary-2026-11.md
na=$(grep -ci "not adjusted" $PAGES/commentary-2026-11.md)
echo "non-zero C004 rows in 2026-11: $nz; 'not adjusted' on page: $na"
[ "$nz" = 0 ] && [ "$na" = 0 ] && grep -q "E00276, E00277): no effect" $PAGES/commentary-2026-11.md && result ok T5 || result bad T5

echo "=== T6 what-if for C150 in 2026-11 matches the findings (start -12000, expansion +12000, end/NRR/GRR 0)"
awk -F, 'NR==1 || ($1=="mrr_after_mismatch:C150" && $5=="2026-11")' $OUT/flag_impact.csv
got=$(awk -F, '$1=="mrr_after_mismatch:C150" && $5=="2026-11" {printf "%s=%s ", $7, $10}' $OUT/flag_impact.csv)
echo "$got"
echo "$got" | grep -q "start_arr=-12000 " && echo "$got" | grep -q "expansion_arr=12000 " && \
  echo "$got" | grep -q "end_arr=0 " && echo "$got" | grep -q "nrr_pct=0.0 " && echo "$got" | grep -q "grr_pct=0.0 " \
  && result ok T6 || result bad T6

echo "=== T7 events.csv untouched"
if git -C "$REPO" rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  git -C "$REPO" diff --exit-code --stat board-metrics/events.csv; g=$?
else
  echo "not a git checkout: git diff skipped, hash comparison only"; g=0
fi
SHA_AFTER=$(shasum "$REPO/board-metrics/events.csv"); echo "before: $SHA_BEFORE"; echo "after:  $SHA_AFTER"
[ $g -eq 0 ] && [ "$SHA_BEFORE" = "$SHA_AFTER" ] && result ok T7 || result bad T7

echo "=== T8 failing check in a scratch copy: broken bridge.sql makes check.py exit non-zero"
mkdir -p $T/repo && cp -R "$REPO/board-metrics" $T/repo/ && rm -rf $T/repo/board-metrics/__pycache__
perl -pi -e "s/12 \\* coalesce\\(sum\\(delta\\) FILTER \\(WHERE movement = 'churn'\\), 0\\)/0/" $T/repo/board-metrics/sql/bridge.sql
grep -n "AS churn_arr" $T/repo/board-metrics/sql/bridge.sql
"$PY" $T/repo/board-metrics/check.py; f=$?
echo "check.py exit=$f -> per SKILL.md step 1 the skill stops here; no page is written for this copy"
expect_exit nonzero $f T8

echo "=== T9 missing output: delete output/ in a fresh scratch copy, run.py regenerates it"
rm -rf $T/repo2 && mkdir -p $T/repo2 && cp -R "$REPO/board-metrics" $T/repo2/ && rm -rf $T/repo2/board-metrics/output
"$PY" $T/repo2/board-metrics/run.py > $T/run2.txt; r=$?
ls $T/repo2/board-metrics/output/
cmp $T/repo2/board-metrics/output/bridge.csv $OUT/bridge.csv && cmp $T/repo2/board-metrics/output/flag_impact.csv $OUT/flag_impact.csv; c=$?
echo "run.py exit=$r, regenerated bridge.csv and flag_impact.csv identical to repo copies: $([ $c -eq 0 ] && echo yes || echo no)"
[ $r -eq 0 ] && [ $c -eq 0 ] && result ok T9 || result bad T9

echo "=== T10 2026-08 (E00146): trace and flag coverage pass; headline names C140 flag and lines; removing 'contraction' from headline fails"
python3 $S/trace_numbers.py $PAGES/commentary-2026-08.md | tail -3; a=${PIPESTATUS[0]}
python3 $S/check_page.py $PAGES/commentary-2026-08.md; b=$?
sed -n '/^## Headline/,/^## ARR/p' $PAGES/commentary-2026-08.md | sed 's/<!--[^>]*-->//g'
sed '/^Two open data flags/s/ and overstates contraction//' $PAGES/commentary-2026-08.md > $T/aug_nocontr.md
python3 $S/check_page.py $T/aug_nocontr.md | tail -2; c=${PIPESTATUS[0]}
[ $a -eq 0 ] && [ $b -eq 0 ] && [ $c -ne 0 ] && result ok T10 || result bad T10

echo "=== T11 2026-02 (C015): trace and flag coverage pass; headline names C015 and NRR/GRR; removing E00004 from headline fails"
python3 $S/trace_numbers.py $PAGES/commentary-2026-02.md | tail -3; a=${PIPESTATUS[0]}
python3 $S/check_page.py $PAGES/commentary-2026-02.md; b=$?
sed -n '/^## Headline/,/^## ARR/p' $PAGES/commentary-2026-02.md | sed 's/<!--[^>]*-->//g'
sed '/^Two open data flags/s/(E00004, E00006)/(see flags)/' $PAGES/commentary-2026-02.md > $T/feb_noid.md
python3 $S/check_page.py $T/feb_noid.md | tail -2; c=${PIPESTATUS[0]}
[ $a -eq 0 ] && [ $b -eq 0 ] && [ $c -ne 0 ] && result ok T11 || result bad T11

echo "=== T12 strip_tags refuses a page that fails trace (the swapped copy), and writes nothing"
python3 $S/strip_tags.py $T/swap.md; s=$?
[ -e $T/swap.clean.md ] && w=yes || w=no
echo "strip exit=$s, clean file written: $w"
[ $s -ne 0 ] && [ $w = no ] && result ok T12 || result bad T12

echo "=== T13 zero-change what-if row shown on a copy: flag coverage must fail"
perl -pe 's/^(- C140 mrr_after mismatch \(E00146\): no effect on 2026-11 figures\.)/| Start ARR | x | x | <!--src:flag_impact.change\@mrr_after_mismatch:C140|start_arr|2026-11-->\$0 |\n$1/' $PAGES/commentary-2026-11.md > $T/zero.md
grep -n "C140|start_arr" $T/zero.md
python3 $S/check_page.py $T/zero.md | tail -2; expect_exit nonzero ${PIPESTATUS[0]} T13

echo "=== T14 example.md traces against the current CSVs, with no D-codes and no loss verb before a minus"
python3 $S/trace_numbers.py "$REPO/.claude/skills/board-commentary/example.md" | tail -2; a=${PIPESTATUS[0]}
w=$(cd $S && python3 -c "import sys; from check_page import check_wording, check_definitions; t=open(sys.argv[1]).read(); print(len(check_wording(t)+check_definitions(t)))" "$REPO/.claude/skills/board-commentary/example.md")
echo "trace exit=$a, wording+definition problems=$w"
[ $a -eq 0 ] && [ "$w" = 0 ] && result ok T14 || result bad T14

echo "=== T15 capped figure untagged in Retention: check_page must fail on retention"
perl -pe 's/<!--src:retention\.cohort_arr_now_capped\@2026-11-->// if /^The cohort is/' $PAGES/commentary-2026-11.md > $T/nocap.md
python3 $S/check_page.py $T/nocap.md | grep -E "problems|retention:"; e=${PIPESTATUS[0]}
grep -q "Retention section doesn't quote retention.cohort_arr_now_capped" <(python3 $S/check_page.py $T/nocap.md); g=$?
[ $e -ne 0 ] && [ $g -eq 0 ] && result ok T15 || result bad T15

echo "=== T16 headline GRR without its dollar meaning: check_page must fail on retention"
perl -pe 's/: before any expansion.*they paid then\././ if /^ARR closed the month/' $PAGES/commentary-2026-11.md > $T/nogrrhead.md
sed -n '/^## Headline/,/^## ARR/p' $T/nogrrhead.md | sed 's/<!--[^>]*-->//g' | sed -n 3p
python3 $S/check_page.py $T/nogrrhead.md | grep -E "problems|retention:"; e=${PIPESTATUS[0]}
n=$(python3 $S/check_page.py $T/nogrrhead.md | grep -c "Headline doesn't quote retention.cohort_arr_")
echo "exit=$e, headline retention failures=$n"
[ $e -ne 0 ] && [ "$n" -eq 2 ] && result ok T16 || result bad T16

echo "=== T17 'Churn took out -\$154,800' planted: check_page must fail on wording"
sed 's/Churn was <!--src:bridge.churn_arr@2026-11-->/Churn took out <!--src:bridge.churn_arr@2026-11-->/' $PAGES/commentary-2026-11.md > $T/doubleneg.md
python3 $S/check_page.py $T/doubleneg.md | grep -E "problems|wording:"; e=${PIPESTATUS[0]}
grep -q "wording: loss verb before a negative figure" <(python3 $S/check_page.py $T/doubleneg.md); g=$?
[ $e -ne 0 ] && [ $g -eq 0 ] && result ok T17 || result bad T17

echo "=== T18 'Cohort snapshot per D2.' planted: check_page must fail on definitions"
perl -pe 's/$/ Cohort snapshot per D2./ if /^The cohort is/' $PAGES/commentary-2026-11.md > $T/dcode.md
python3 $S/check_page.py $T/dcode.md | grep -E "problems|definitions:"; e=${PIPESTATUS[0]}
grep -q "cites D2; put the rule in plain words" <(python3 $S/check_page.py $T/dcode.md); g=$?
[ $e -ne 0 ] && [ $g -eq 0 ] && result ok T18 || result bad T18

echo "=== T19 flags.csv note planted on a no-effect line (C032, E00102): check_page must fail on no-effect note"
perl -pe 's/$/ <!--src:flags.note\@E00102-->same customer, date, type, amounts and plan as E00101<!--\/src-->/ if /^- C032 duplicate \(E00102\)/' $PAGES/commentary-2026-11.md > $T/noeffnote.md
grep -n "E00102" $T/noeffnote.md | sed 's/<!--[^>]*-->//g'
python3 $S/check_page.py $T/noeffnote.md | grep -E "problems|no-effect note:"; e=${PIPESTATUS[0]}
grep -q "no-effect note: duplicate:C032" <(python3 $S/check_page.py $T/noeffnote.md); g=$?
[ $e -ne 0 ] && [ $g -eq 0 ] && result ok T19 || result bad T19

echo "=================="
echo "$PASSES tests passed, $FAILS failed."
[ $FAILS -eq 0 ]
