# Improvement report: computer use and the growth of occupations (Bessen 2016)

| | |
|---|---|
| Study | How Computer Automation Affects Occupations: Technology, Jobs, and Skills |
| Authors | James Bessen, 2016 |
| Version used | Boston University School of Law, Law and Economics Working Paper 15-49, revised 16 January 2016, https://www.bu.edu/law/files/2016/01/NewTech-012020161.pdf |
| Census score before | 2 of 6: method described in detail; no code or data published |
| Census score after | 3 of 6: code written from the paper, every open choice a named switch, tested on made-up files; mark "our code, never run on the authors' data" |
| Date | 28 December 2026 |
| Done by | Claude Opus 5.5, under the census project's improvement protocol |
| Cost | 4.60 dollars at API list prices: 1.92 for the searches, the code and its checks and 2.68 for the second check and this repository |

## 1. Summary
The paper describes in detail how it measures the link between computer use and the growth of an occupation, but the author published no code and no data. This improvement adds code that goes from person records of the census and of the survey on computer use to the main number of the paper, with every choice the paper leaves open set in one settings file. The code was tested on made-up files with a known answer; it has not been run on the real data, so the main number (1.25 percent a year) is not reproduced.

## 2. What the authors published
The paper only. Searched on 28 December 2026: DataCite (no package), GitHub repositories (no result), Zenodo (two records, neither this paper), OpenAlex (only the working paper; no journal version), Harvard Dataverse (the site refused the script). The census project's earlier search (11 and 12 December 2026) found no code or data on the series page (gone), the law school repository (refused) and the author's column on VoxEU (refused).

## 3. What was improved
`code/`: a Python pipeline. It selects workers as page 18 describes (ages 16 to 64, wage and salary workers, no unpaid family workers, no institutions, the 50 states, civilian occupations), adds up weighted hours worked by occupation for 1980, 1990, 2000 and 2013, keeps occupations present in every year, and computes the annual growth of hours from 1980 to 2013. It computes computer use by occupation from the four October CPS supplements, rebased on 1984 employment as footnote 31 describes. It runs the weighted regressions of Table 2, columns 1 and 2, and the contribution of computer use at the mean (the coefficient times mean use).

`code/settings.py`: every open choice as a named switch with its place in the paper.

`test/`: a generator of made-up files in the layouts the code reads, with a known answer, and the tests.

## 4. How it was checked
On made-up files with 60 occupations and records that the sample rules must drop: hours by occupation, the balanced panel, the growth of hours, computer use and both regressions equal a separate computation on the designed values (to 1e-6 or better). Six planted errors were each caught: ages 65 and over kept, the District of Columbia kept, compound instead of log growth, no 1984 rebasing, weights from 2013 instead of 1980, and weights by persons instead of hours. A missing input stops the run with a message. The printed coefficient times the printed mean (3.05 times .41) rounds to the printed 1.25, and the standard error .31 times .41 to the printed .13. The whole run was repeated from a clean copy with identical outputs. A second check by a new agent wrote its own chain from the paper and the choices fixed before any run, before reading this code, and ran it on the same made-up files: the same 60 occupations, and the same coefficients, means and contributions to four decimals (column 2: 3.4111, standard error 0.3520, contribution 1.4291). Five further planted errors of its own were each caught: the 1993 and 1997 survey codes read with the 1980 crosswalk, blank computer answers counted as non-users, self-employed workers kept, an unweighted mean of computer use, and growth spread over 30 years. On the made-up files the District of Columbia and the other dropped records scale every occupation's hours by the same factor, so those errors are caught by the checks on hours, not by the coefficient.

## 5. What it does not do
It does not reproduce 1.25 or any other number of the paper: it has never run on real data. It does not use the author's occupation list (317 occupations), which is not printed; a public stand-in is used, so the number of occupations will differ. It does not build wages, Table 3 (occupation by industry) or the later tables.

## 6. Choices the paper does not state
Occupation system: David Dorn's occ1990dd codes in place of the Meyer and Osborne codes with the author's further combining. Growth: log difference per year (alternative: compound rate). Regression weight: hours in 1980 (alternatives: 2013, or the mean of both). Computer use: averaged over the four years after rebasing (alternative: the simple mean of the yearly shares). The District of Columbia: excluded, reading "50 US states" literally. Occupations with no workers in the 1984 survey: dropped. Mean use for the contribution: weighted by the regression weight. Standard errors of column 2: ordinary weighted least squares. The 1990 census: the 5 percent sample, since the 1 percent sample the paper names is not offered free; 1990 enters only the rule that an occupation must have hours in every year. The total workforce in footnote 31: weighted employed respondents to the computer question with a civilian occupation code. The full list with places in the paper is in `out/choices.tsv`.

## 7. How to get the data
Census and ACS person records: free from the Census Bureau without a sign-in for every year: 1980 PUMS B (1 percent), 1990 PUMS A (5 percent only; the 1 percent sample is not offered there), 2000 PUMS (1 percent), ACS 2013 one-year PUMS. The author used the IPUMS USA versions, which need a free account; the code reads IPUMS variable names, so the Census Bureau files need recoding first. CPS October computer-use supplements of 1984, 1989, 1993 and 1997: the Census Bureau's CPS files start in 1994; the NBER copies refused the script; IPUMS CPS needs an account. The offshorability index of Jensen and Kletzer (2010): no public file was found. Occupation crosswalks: David Dorn's occ1990dd files, free at ddorn.net. The repository holds no data.

## 8. How to run it
Python 3.11 with pandas 2.2 and numpy 1.26. From the folder `improved/`, after placing David Dorn's four crosswalk files (occ1980, occ1990, occ2000 and occ2010 to occ1990dd, as zip files from ddorn.net) in `inputs/crosswalks/`:

    python3 test/test_all.py                      # builds made-up files and runs every test
    python3 code/run_all.py <inputs folder> [<out folder>]

The second command runs the pipeline on an inputs folder laid out as in `code/settings.py` (census/census_<year>.csv, cps/cps_<year>.csv, offshore/offshorability.csv, crosswalks/).

## 9. Files
`improved/code/`: the pipeline, the settings file with every open choice, and the one command. `improved/test/`: the generator of made-up files, the tests, and their results. `improved/out/`: the choices and the checks of the run on made-up files (`made-up-run/` holds the results of that run). `improved/inputs/SOURCES.tsv`: the address and checksum of each crosswalk file.

## Note of 29 December 2026: the 10 percent match rule

On 29 December 2026 the project lead changed the census project's match rule: a re-run number matches when it is within 10 percent of the printed number and in the same direction. The condition that it also round to the printed digits was dropped, and a printed bound is compared as the printed number. The rules for a match stated in this file are those in force when it was written (within 4 percent, and in some cases rounding to the printed digits). Under the new rule the level of this study, 3 of 6, does not change.
