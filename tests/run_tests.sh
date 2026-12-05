#!/bin/sh
# Test runner.
#  1. Smoke tests: usage error and missing file give a non-zero exit code.
#  2. Scenario tests: every tests/cases/NAME.in is given to the program and
#     its output (stdout + stderr) must match tests/cases/NAME.expected.
BIN=build/wset
pass=0
fail=0

check() { # check "description" command...
    desc="$1"; shift
    if "$@" >/dev/null 2>&1; then
        fail=$((fail + 1)); echo "FAIL  $desc"
    else
        pass=$((pass + 1)); echo "PASS  $desc"
    fi
}

check "no arguments is rejected" $BIN
check "missing file is rejected" $BIN data/does_not_exist.txt

for input in tests/cases/*.in; do
    [ -e "$input" ] || continue
    name=${input%.in}
    actual=$($BIN "$input" 2>&1)
    expected=$(cat "$name.expected")
    if [ "$actual" = "$expected" ]; then
        pass=$((pass + 1)); echo "PASS  scenario $(basename "$name")"
    else
        fail=$((fail + 1)); echo "FAIL  scenario $(basename "$name")"
    fi
done

echo "----"
echo "$pass passed, $fail failed"
[ "$fail" -eq 0 ]
