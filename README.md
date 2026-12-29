# Improvement of "How Computer Automation Affects Occupations: Technology, Jobs, and Skills" (Bessen, 2016)

Boston University School of Law, Law and Economics Working Paper 15-49, revised 16 January 2016.

**What was improved, and how it was checked: see the report, [IMPROVEMENT-REPORT.md](IMPROVEMENT-REPORT.md).**

This repository holds one improvement made by the census of quantitative analyses of AI and the US economy: Python code, written from the paper
by the census project, from census and survey person records to Table 2, columns 1 and 2 (computer use and the annual growth of hours worked
by occupation, 1980 to 2013). It has been tested on made-up files only and never run on the author's data. Everything is in `improved/`. It
holds none of the author's materials and no input data.

## Where to get the original materials

- **The paper**: https://www.bu.edu/law/files/2016/01/NewTech-012020161.pdf. The author published no code and no data. Section 2 of the report
  lists the places searched.
- **Census 1980, 1990, 2000 and ACS 2013 person records**: the author used the IPUMS USA extracts (https://usa.ipums.org, free account). The
  Census Bureau offers the public use samples without an account (www2.census.gov: 1980 PUMS B, 1990 PUMS A at 5 percent, 2000 1 percent PUMS,
  ACS 2013 one-year PUMS); the code reads IPUMS variable names, so those files need recoding first.
- **CPS October computer-use supplements of 1984, 1989, 1993 and 1997**: NBER (https://data.nber.org/cps/, free in a browser; it refuses
  scripts) or IPUMS CPS (free account). The Census Bureau's own CPS files start in 1994.
- **Offshorability index of Jensen and Kletzer (2010)**: no public file was found.
- **Occupation crosswalks**: David Dorn's occ1990dd files, free at ddorn.net (file addresses in `improved/inputs/SOURCES.tsv`). They stand in for the Meyer and Osborne
  (2005) codes that the author used with further combining.

## Running

Python 3 with pandas and numpy. Place the four Dorn crosswalk zip files in `improved/inputs/crosswalks/`, then from `improved/`:

    python3 test/test_all.py                      # made-up files, every test, a few seconds
    python3 code/run_all.py <inputs folder> [<out folder>]

The input layout and every switch are in `improved/code/settings.py`.
