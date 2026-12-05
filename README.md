# Thrashing and the Working-Set Model

CS-330 Operating Systems semester project, Topic 12.

A simulator, written in C, that computes the working set of each process from
its page reference string, adds up the demand D of all processes and reports
**thrashing** when D is larger than the available frames m. A Streamlit
interface runs the C program and shows the results as charts.

## Requirements

- Ubuntu / Kali Linux (or WSL), `gcc` and `make`. No root access needed.
- For the interface only: Python 3 and the packages in `requirements.txt`.

## Build

    make            # builds build/wset (warnings are treated as errors)
    make test       # 14 tests: smoke tests, scenarios and edge cases
    make clean

## Run the simulator (command line)

    ./build/wset data/sample_thrashing.txt
    ./build/wset --csv data/sample_normal.txt     # CSV output

### Input file format

    # comments start with #
    delta 4                       # working-set window size
    frames 5                      # available frames m
    process 1 1 2 3 4 5 1 2 3     # process <id> <page reference string>
    process 2 7 7 7 8 7 7 8 7

Invalid input (non-numeric or negative pages, delta or frames below 1, empty
process, unknown keyword) is rejected with an error message and exit code 1.

### Sample output

    $ ./build/wset data/sample_thrashing.txt
    delta=4 frames=5
    t=0   P1=1 P2=1  D=2  ok
    t=1   P1=2 P2=1  D=3  ok
    t=2   P1=3 P2=1  D=4  ok
    t=3   P1=4 P2=2  D=6  THRASHING
    t=4   P1=4 P2=2  D=6  THRASHING
    ...

## Run the Streamlit interface

    python3 -m venv .venv
    . .venv/bin/activate
    pip install -r requirements.txt
    make
    streamlit run app/streamlit_app.py

Open http://localhost:8501. The app has ready-made scenarios (student laptop,
gaming PC, boundary case), a timeline chart, a window inspector, a delta sweep
and a "how to fix thrashing" box. All calculations are done by the C program;
Streamlit only collects input and draws results (extension beyond the core
requirement).

## Tests

`tests/run_tests.sh` runs every `tests/cases/NAME.in` and compares the output
with `NAME.expected`. Cases: thrashing, normal, D equal to frames, D above
frames, delta larger than the string, delta = 1, non-numeric page, negative
page, delta = 0, missing frames, empty file, unknown keyword.

## Project structure

    include/wset.h        data structures and function interface
    src/wset.c            working-set size, snapshot, thrashing test
    src/main.c            input parsing, table and CSV output
    app/streamlit_app.py  Streamlit interface
    data/                 sample input files
    tests/                test runner and test cases
    Makefile              build, test, package

## Who wrote what

- Member 1 (NAME, REG NO): nano README.md
- Member 2 (NAME, REG NO): nano README.md

## References

- A. Silberschatz, P. B. Galvin, G. Gagne, *Operating System Concepts*,
  Virtual-Memory chapter, sections on Thrashing and the Working-Set Model
  (add the exact section numbers from your edition).
