"""Every open choice of the build, one switch each, with its place in the paper (Bessen 2016, BU Law WP 15-49, revised 16 Jan 2016).
The defaults were fixed before any run (C1 to C15). Change a value here, not in the code."""

YEARS = [1980, 1990, 2000, 2013]          # page 18: Census 1980, 1990, 2000 and ACS 2013
CPS_YEARS = [1984, 1989, 1993, 1997]      # page 19: October CPS computer-use supplements
BASE_CPS_YEAR = 1984                      # footnote 31: rebased on 1984 employment

# C1 occupation system (page 18: Meyer and Osborne codes, "further combine some"; not printed).
# Stand-in: Dorn occ1990dd. The crosswalk of each native coding system, file names inside the inputs folder.
CROSSWALK = {                              # native system of each source year -> Dorn file
    1980: "crosswalks/occ1980_occ1990dd.zip",   # 1980 census codes (also CPS 1984 and 1989)
    1990: "crosswalks/occ1990_occ1990dd.zip",   # 1990 census codes (also CPS 1993 and 1997)
    2000: "crosswalks/occ2000_occ1990dd.zip",
    2010: "crosswalks/occ2010_occ1990dd.zip",   # ACS 2013 uses 2010 census codes
}
CODE_SYSTEM = {1980: 1980, 1990: 1990, 2000: 2000, 2013: 2010, 1984: 1980, 1989: 1980, 1993: 1990, 1997: 1990}
EXTRA_COMBINE_FILE = None                 # C13: optional CSV occ1990dd,panel_occ for the author's unprinted combining

# C2 balanced panel (page 18): keep occupations with positive hours in every year
BALANCED_ALL_YEARS = True

# C3 growth formula (equation (6) is in d ln L; Table 2: "annual growth rate (percent)")
GROWTH = "log"                            # "log": 100*ln(H1/H0)/T ; "compound": 100*((H1/H0)^(1/T)-1)
GROWTH_START, GROWTH_END = 1980, 2013

# C5 weeks for 2013 (footnote 28): mean weeks within each interval, taken from the 2000 sample
WEEKS_2013_FROM_YEAR = 2000
WEEKS_INTERVALS = {1: (1, 13), 2: (14, 26), 3: (27, 39), 4: (40, 47), 5: (48, 49), 6: (50, 52)}  # IPUMS WKSWORK2 codes

# C6 sample (page 18)
AGE_MIN, AGE_MAX = 16, 64
WAGE_SALARY_CLASSWKR = 2                  # IPUMS CLASSWKR 2 = works for wages
UNPAID_FAMILY_CLASSWKRD = 29              # IPUMS CLASSWKRD 29 = unpaid family worker
INSTITUTIONAL_GQ = [3]                    # IPUMS GQ 3 = group quarters, institutions
INCLUDE_DC = False                        # "50 US states", read literally
DC_STATEFIP = 11
MILITARY_OR_NONE_MIN = 900                # occ1990dd codes 900 and above: military and no occupation, dropped

# C7 regression weight ("Weighted by occupation hours worked", Table 2 note)
WEIGHT = "start"                          # "start": hours 1980 ; "end": hours 2013 ; "mean": mean of the two

# C8 computer use for Tables 2 and 3 (footnote 31)
COMPUTER_USE = "rebased"                  # "rebased": footnote 31, averaged over the 4 years ; "simple": mean of the yearly shares

# C10 mean for the contribution
MEAN_WEIGHTED = True                      # mean of U over the regression sample, weighted by the regression weight

# column names of our input layouts (the made-up files in test/ follow them)
CENSUS_FILE = "census/census_{year}.csv"
CPS_FILE = "cps/cps_{year}.csv"
OFFSHORE_FILE = "offshore/offshorability.csv"
