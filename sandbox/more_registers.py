"""Registers added in version 0.7, on top of the population that generate.py simulates.

Each register here is read off lives that are already simulated, with random draws of its own, so the files of the
earlier registers stay exactly as they were. generate.py calls year() once per simulated year and passes itself as G.

Variable names, labels and the years each variable exists come from Statistics Denmark's lists of research variables
(dst_variables.json). Code values are used only where a documentation page of Statistics Denmark lists them; the page
is named next to each. Everything else is marked STYLISED, as in generate.py.
"""
import json, os, random
from collections import Counter, defaultdict
from datetime import date, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
_D = json.load(open(os.path.join(HERE, "dst_variables.json")))["registers"]
LAB = {reg: {v[0]: v[1] for v in d["variables"]} for reg, d in _D.items()}
TIMES = "https://www.dst.dk/da/Statistik/dokumentation/Times/"
M = json.load(open(os.path.join(HERE, "calibration_more.json")))   # published tables for these registers (fetch_more.py)
CODES = json.load(open(os.path.join(HERE, "more_codes.json")))["variables"]   # value sets from Statistics Denmark's documentation pages


def lab(reg, v):
    """Statistics Denmark's own label for a variable; 'Ingen label' where its list has none."""
    return LAB[reg][v]


# ---------- what is in the files ----------
# register -> (title, what a row is and how often the file comes, file names, [(variable, label, in the sandbox, (first year, last year))])
SCHEMA = {
    "RAS": ("Registerbaserede arbejdsstyrkestatistik",
            "Labour-market status at the end of November: one row per person for the main status, and one more row for each further job. Not one row per person. One file per year",
            "RAS200811 ... RAS202411", [
        ("PNR", lab("RAS", "PNR"), "Person identifier. A person with more than one job has more than one row. Children born in December are not in the file; people who died in December are missing too, which the real register would have."),
        ("PRIMAER_STATUS_KODE", lab("RAS", "PRIMAER_STATUS_KODE"), "1 the person's main status at the end of November; 0 a further job held at the end of November; 3 a job that did not cover the end of November. Keep 1 to get one row per person."),
        ("SOC_STATUS_KODE", lab("RAS", "SOC_STATUS_KODE"), "Status: 110 self-employed, 111 self-employed next to a main job; 131 to 135 employee by skill level, 136 level unknown; 137 employee in a further job in November; 138 employee in a job not held in November; 200 unemployed; 316 and 317 maternity and sickness absence from unemployment; 318 cash benefits; 411 disability pension; 412 early retirement; 414 old-age pension; 511 in education; 512 children under 16; 513 others outside the labour force. The other codes of the real list are not used. Worked out from the person's jobs, unemployment and AKM status."),
        ("I_BEFOLKNINGEN_KODE", lab("RAS", "I_BEFOLKNINGEN_KODE"), "1 in the population at the end of November. Always 1 here: people who live elsewhere are not in the sandbox."),
        ("KOEN", lab("RAS", "KOEN"), "Sex: 1 man, 2 woman."),
        ("ALDER_AMR", lab("RAS", "ALDER_AMR"), "Age at the end of November."),
        ("IE_TYPE", lab("RAS", "IE_TYPE"), "Origin, as in BEF."),
        ("OPR_LAND", lab("RAS", "OPR_LAND"), "Country of origin, as in BEF."),
        ("BOPAEL_KOM_KODE", lab("RAS", "BOPAEL_KOM_KODE"), "Municipality of residence. The one in BEF on 31 December: moves in December are not simulated apart."),
        ("ARBNR", lab("RAS", "ARBNR"), "Number of the workplace, as in IDAN. Empty for people without a job."),
        ("CVRNR", lab("RAS", "CVRNR"), "Number of the firm, as in IDAN."),
        ("ARB_BEL_KOM_KODE", lab("RAS", "ARB_BEL_KOM_KODE"), "Municipality of the workplace. Empty for the self-employed and for people without a job."),
        ("ARB_HOVED_BRA_DB07", lab("RAS", "ARB_HOVED_BRA_DB07"), "Industry of the workplace, six-digit DB07 code."),
        ("DISCO_KODE", lab("RAS", "DISCO_KODE"), "Occupation in the job, four-digit DISCO-08 code in every year, as in the sandbox's IDAN. The real registers use the older DISCO-88 before 2010."),
        ("SMALT_LOENBELOEB", lab("RAS", "SMALT_LOENBELOEB"), "Wages in the job in the year, whole kroner, equal to SMALT_LOEN_BELOEB in IDAN. Statistics Denmark's pages do not say which period and unit the real variable has."),
        ("LOENTIMER", lab("RAS", "LOENTIMER"), "Paid hours in the job in the year, equal to LOENTIMER in IDAN. Statistics Denmark's pages do not say which period the real variable covers."),
    ]),
    "BFL": ("Detaljeret lønmodtagerdata fra e-Indkomst",
            "Employee jobs month by month: one row per job in a calendar month. One file per year",
            "BFL200812 ... BFL202512", [
        ("PNR", lab("BFL", "PNR"), "Person identifier."),
        ("AJO_ARBNR_SENR", lab("BFL", "AJO_ARBNR_SENR"), "Number of the workplace: ARBNR in IDAN."),
        ("AJO_CVR_NR_FRA_PROD_JOB", lab("BFL", "AJO_CVR_NR_FRA_PROD_JOB"), "Number of the firm: CVRNR in IDAN."),
        ("AJO_ARB_KOMKODE", lab("BFL", "AJO_ARB_KOMKODE"), "Municipality of the workplace."),
        ("AJO_BRANCHE07", lab("BFL", "AJO_BRANCHE07"), "Industry of the workplace, six-digit DB07 code."),
        ("AJO_JOB_START_DATO", lab("BFL", "AJO_JOB_START_DATO"), "First day of the job in the month."),
        ("AJO_JOB_SLUT_DATO", lab("BFL", "AJO_JOB_SLUT_DATO"), "Last day of the job in the month."),
        ("AJO_SMALT_LOENBELOEB", lab("BFL", "AJO_SMALT_LOENBELOEB"), "Wages in the month, whole kroner. In the sandbox a job's months add up to SMALT_LOEN_BELOEB in IDAN exactly; Statistics Denmark does not promise that for the real registers. Whether the real variable is in kroner or øre is not stated on Statistics Denmark's pages."),
        ("AJO_BREDT_LOENBELOEB", lab("BFL", "AJO_BREDT_LOENBELOEB"), "Wages with pension contributions and benefits in kind. STYLISED: the narrow amount plus 0 to 4%, the same share for a person all year."),
        ("AJO_LOENTIMER", lab("BFL", "AJO_LOENTIMER"), "Paid hours in the month. In the sandbox a job's months add up to LOENTIMER in IDAN exactly."),
        ("AJO_INDBERETTEDE_LOENTIMER", lab("BFL", "AJO_INDBERETTEDE_LOENTIMER"), "Paid hours as the employer reported them: equal to AJO_LOENTIMER, and 0 where the hours are imputed."),
        ("AJO_LOENTIME_KODE", lab("BFL", "AJO_LOENTIME_KODE"), "1 hours reported, 0 hours imputed. STYLISED: imputed for 3 in 100 jobs."),
        ("AJO_FULDTID_BESKAEFTIGET", lab("BFL", "AJO_FULDTID_BESKAEFTIGET"), "Full-time equivalents in the month: AJO_LOENTIMER divided by 160.33, as Statistics Denmark defines it."),
        ("VMO_DISCO_KODE", lab("BFL", "VMO_DISCO_KODE"), "Occupation, six-digit DISCO-08 code in every year; its first four digits are DISCO_KODE in the sandbox's IDAN. The real register uses an older classification before 2010 and does not promise this link."),
        ("ARBNR", lab("BFL", "ARBNR"), "In the files from 2018 only, as in the real register. Equal to AJO_ARBNR_SENR here.", (2018, None)),
    ]),
    "FIRM": ("Generel firmastatistik",
             "Firms: one row per firm (CVR number) with a workplace or an owner in the sandbox. One file per year; the real register ends in 2022",
             "FIRM2008 ... FIRM2022", [
        ("CVRNR", lab("FIRM", "CVRNR"), "Number of the firm, as in IDAN and IDAS."),
        ("GF_ANSATTE", lab("FIRM", "GF_ANSATTE"), "Employees with their main job at the firm at the end of November: ANTNOV in IDAS added up over the firm's workplaces. 0 for a firm whose jobs in IDAN did not cover the end of November."),
        ("GF_INKLEJER", lab("FIRM", "GF_INKLEJER"), "GF_ANSATTE plus one for the owner of a sole proprietorship and two for a partnership. The real variable has further adjustments for some other legal forms."),
        ("GF_AARSV", lab("FIRM", "GF_AARSV"), "Full-time employees: the paid hours of the firm's jobs in IDAN divided by 1,924, where a person counts as at most one."),
        ("GF_LGAGMV", lab("FIRM", "GF_LGAGMV"), "Wages, pensions etc. in kroner. STYLISED: the wages the firm pays in IDAN plus 12%."),
        ("GF_OMS", lab("FIRM", "GF_OMS"), "Turnover in kroner. Per full-time employee it follows the published average for the firm's industry and size (GF3); STYLISED: how far a firm lies above or below that, which stays with the firm."),
        ("GF_AT", lab("FIRM", "GF_AT"), "Total assets in kroner, by the published total per full-time employee in the industry (GF2, published to 2013; later years follow turnover). Empty for firms without employees."),
        ("GF_AAT", lab("FIRM", "GF_AAT"), "Fixed assets in kroner: a part of GF_AT, by the published share in the industry."),
        ("GF_EGUL", lab("FIRM", "GF_EGUL"), "Equity in kroner: a part of GF_AT, by the published share in the industry; never negative here."),
        ("GF_RFEP", lab("FIRM", "GF_RFEP"), "Result before financial and extraordinary items in kroner, by the published amount per full-time employee in the industry; can be negative."),
        ("GF_AINV", lab("FIRM", "GF_AINV"), "Net investment in kroner, by the published amount per full-time employee in the industry."),
        ("GF_BRANCHE", lab("FIRM", "GF_BRANCHE"), "Industry of the firm: the six-digit DB07 code of its largest workplace."),
        ("GF_NACE_DB07", lab("FIRM", "GF_NACE_DB07"), "The first four digits of GF_BRANCHE."),
        ("GF_GR019_DB07", lab("FIRM", "GF_GR019_DB07"), "Industry section of GF_BRANCHE in Statistics Denmark's grouping into 19, one letter (A agriculture ... S other services, X not stated)."),
        ("JUR_VIRK_FORM", lab("FIRM", "JUR_VIRK_FORM"), "Legal form: 10 sole proprietorship, 30 partnership, 60 public limited company (A/S), 80 private limited company (ApS), 110 association, 130 co-operative, 250 municipality, 280 other. Drawn by the published numbers for each form and industry group (GF5): firms for those with under 20 employees, full-time employees for larger ones. The sandbox uses one code for each published group."),
        ("JUR_BEL_KOM_KODE", lab("FIRM", "JUR_BEL_KOM_KODE"), "Municipality of the firm: that of its largest workplace, or of the owner."),
        ("JUR_BEL_REGION_KODE", lab("FIRM", "JUR_BEL_REGION_KODE"), "Region of that municipality: 81 to 85."),
    ]),
    "KRAF": ("Kriminalstatistik afgørelser",
             "Decisions in criminal cases: one row per decision; a person can have several in a year. One file per year",
             "KRAF200812 ... KRAF202512", [
        ("PNR", lab("KRAF", "PNR"), "Person identifier."),
        ("JOURNR", lab("KRAF", "JOURNR"), "Case number, 16 characters. Made up: it has the real length (police district, offence, serial number, year), but the first nine characters carry no meaning here."),
        ("AFG_AFGOEDTO", lab("KRAF", "AFG_AFGOEDTO"), "Date of the decision."),
        ("AFG_GER7", lab("KRAF", "AFG_GER7"), "The offence, seven-digit code from Statistics Denmark's list. Its first digit is 1 criminal code, 2 traffic act, 3 other laws. In the files from 2020 only the first four digits are filled in and 000 added, as in the real register. Before 2020 the last three digits are drawn evenly among the codes of the group that the list does not mark as out of use; when a code came into use is not known."),
        ("AFG_AFGTYP3", lab("KRAF", "AFG_AFGTYP3"), "Kind of decision: 111 to 118 unsuspended sentences (118 youth sanction, under 18 only), 121 to 124 suspended sentences, 211 to 225 fines (214 ticket fine), 311 to 346 charges withdrawn, 411 to 421 charges waived, 510 to 518 other, of which 514 acquitted. By the published numbers for the offence (STRAF40); where the table gives several codes together, they are split by hand."),
        ("AFG_AFGTYPKO", lab("KRAF", "AFG_AFGTYPKO"), "The police's code for the kind of decision, filled in where its list has a code with the same wording as AFG_AFGTYP3 (1 unsuspended, 4 suspended, 21 ticket fine, 11 acquitted ...), otherwise empty."),
        ("AFG_AFGALD", lab("KRAF", "AFG_AFGALD"), "Age on the day of the decision."),
        ("AFG_UBSTRFLG", lab("KRAF", "AFG_UBSTRFLG"), "Length of the unsuspended sentence in days; 0 when there is none. STYLISED lengths."),
        ("AFG_UBSTRFKO", lab("KRAF", "AFG_UBSTRFKO"), "Text: 2 imprisonment when AFG_UBSTRFLG is above 0, otherwise 0. The real list also has 3 preventive detention and 6 life, which never occur here."),
        ("AFG_BSTRFLGD", lab("KRAF", "AFG_BSTRFLGD"), "Length of the suspended sentence in days; 0 when there is none. STYLISED lengths."),
        ("AFG_BSTRFKOD", lab("KRAF", "AFG_BSTRFKOD"), "Text: 2 imprisonment when AFG_BSTRFLGD is above 0, otherwise 0."),
        ("AFG_BOEDEBLB", lab("KRAF", "AFG_BOEDEBLB"), "The fine in kroner; 0 when there is none. STYLISED amounts."),
        ("AFG_KONFSANT", lab("KRAF", "AFG_KONFSANT"), "Number of further charges decided together with this one: its rows in KRKO."),
        ("AFG_STATUS", lab("KRAF", "AFG_STATUS"), "1 a decision that counts in the published tables. Always 1 here: appeals are not simulated."),
    ]),
    "KRSI": ("Kriminalstatistik sigtelser",
             "Charges: one row per charge against a person, in the file of the year of the charge. One file per year",
             "KRSI200812 ... KRSI202512", [
        ("PNR", lab("KRSI", "PNR"), "Person identifier."),
        ("JOURNR", lab("KRSI", "JOURNR"), "Case number; the decision in KRAF carries the same number. Charges from before 2008 are in no file, and the last years lack the charges whose decision falls after 2025."),
        ("SIG_SIGTDTO", lab("KRSI", "SIG_SIGTDTO"), "Date of the charge. STYLISED: some weeks to a year before the decision, and never before the person turns 15."),
        ("SIG_GER1DTO", lab("KRSI", "SIG_GER1DTO"), "Date of the offence, on or before the date of the charge."),
        ("SIG_GER2DTO", lab("KRSI", "SIG_GER2DTO"), "Last date of the offence. Equal to SIG_GER1DTO here."),
        ("SIG_GER7", lab("KRSI", "SIG_GER7"), "The offence, as AFG_GER7 in KRAF."),
        ("SIG_SIGTALD", lab("KRSI", "SIG_SIGTALD"), "Age on the day of the charge."),
        ("SIG_KONFANT", lab("KRSI", "SIG_KONFANT"), "Number of further charges decided together with this one."),
        ("SIG_INRMARK", lab("KRSI", "SIG_INRMARK"), "Kind of person number: 1 correct. There is one value here, so it cannot be analysed. The real register also has 0 not stated, 2 unknown or missing, as for many foreigners, 3 a foreigner whose day of birth is not known, 5 a person who is not identified, 7 and 8 firms, 9 others. New in 1.2, so it is the last column."),
    ]),
    "KRAN": ("Kriminalstatistik anmeldelser",
             "Reported offences: one row per police report, with or without a charge, in the file of the year it was registered. No person identifier. One file per year",
             "KRAN200812 ... KRAN202512", [
        ("JOURNR", lab("KRAN", "JOURNR"), "Case number. A charge in KRSI and a decision in KRAF carry the number of their report; the last two digits are the year of the report. Traffic offences are not reported offences, so their charges have no row here; nor have charges whose report was registered before 2008."),
        ("ANM_GER7", lab("KRAN", "ANM_GER7"), "The offence, seven digits, as AFG_GER7 in KRAF; from 2020 the first four digits followed by 000, as in the real register."),
        ("ANM_KOMKOD", lab("KRAN", "ANM_KOMKOD"), "Municipality where the offence took place. STYLISED: the municipality of the person charged, or, without a charge, of a person drawn at random."),
        ("ANM_REGDATO", lab("KRAN", "ANM_REGDATO"), "Date the report was registered. STYLISED: up to two weeks after the offence when somebody is charged; without a charge up to ten days, and much longer for the few offences that began in an earlier year."),
        ("ANM_SIGTDATO", lab("KRAN", "ANM_SIGTDATO"), "Date of the charge; empty when nobody is charged by the end of January after the year of the report, when the real file is drawn, even if a later charge is in KRSI. The real register also marks a charge in ANM_UNGKRIM, which the sandbox does not have. How many reports of each kind of offence there are follows the published numbers, scaled to the sandbox; how many of them have a charge follows from the decisions the sandbox already has, not from the published share."),
        ("ANM_STARTDTO", lab("KRAN", "ANM_STARTDTO"), "First date of the offence, on or before the registration. For reports without a charge in the year of the report in about 95 of 100 and in the year before in 4, as documented; STYLISED within the year."),
        ("ANM_SLUTDATO", lab("KRAN", "ANM_SLUTDATO"), "Last date of the offence. As in the real register, 1599-12-31 stands for no end date: about 48 in 100 reports have it, 21 the first date and 31 a later one, close to the documented shares. STYLISED: which reports; one with a charge never has a later date, because KRSI has the same first and last date."),
    ]),
    "KRKO": ("Kriminalstatistik konfererede sager",
             "Further charges decided together with a main case: one row per further charge. One file per year",
             "KRKO200812 ... KRKO202512", [
        ("PNR", lab("KRKO", "PNR"), "Person identifier."),
        ("JOURNR", lab("KRKO", "JOURNR"), "Case number of the main case, as in KRAF."),
        ("KON_KONFJOUR", lab("KRKO", "KON_KONFJOUR"), "The further charge's own case number; its charge is in KRSI under this number."),
        ("KON_GER7", lab("KRKO", "KON_GER7"), "The offence of the further charge. STYLISED: the same kind of offence as the main case."),
        ("KON_AFGTYPKO", lab("KRKO", "KON_AFGTYPKO"), "The police's code for the kind of decision, as AFG_AFGTYPKO in KRAF (1 unsuspended, 4 suspended, 21 ticket fine, 11 acquitted ...), empty where that is empty. STYLISED: a further charge gets the decision of its main case; in the real register it has its own."),
    ]),
    "REAL": ("Boligfinansiering",
             "Mortgage-credit loans: one row per borrower and loan, with the whole loan's amounts on each row. One file per year, from 2012. Statistics Denmark's list names the variables without describing them; what each means here is read from the code of six papers and is NOT verified",
             "REAL2012 ... REAL2025", [
        ("PNR", lab("REAL", "PNR"), "Person identifier. Two people who live together and both have mortgage debt share one loan and have a row each."),
        ("LAANNR", lab("REAL", "LAANNR"), "Loan number, text. Made up. In the sandbox a new number is a new loan: the old one was refinanced, the borrowers changed, or they moved. The real register also changed its source and its loan numbers between 2018 and 2019, which the sandbox does not have."),
        ("LAANDATO", lab("REAL", "LAANDATO"), "Date the loan was taken out."),
        ("EJENDOM", lab("REAL", "EJENDOM"), "Kind of property, text. Always Ejer (owner-occupied home) here; the other values of the real variable are not known."),
        ("EJDKOM", lab("REAL", "EJDKOM"), "Municipality of the property: where the borrower lives."),
        ("EJDNR", lab("REAL", "EJDNR"), "Number of the property. Made up."),
        ("HOVEDKNT", lab("REAL", "HOVEDKNT"), "The amount borrowed, kroner."),
        ("RESTOBL", lab("REAL", "RESTOBL"), "Outstanding debt at the end of the year, kroner. In the year a loan is taken out it is OBLGAELD in IND, added up over the borrowers; afterwards it falls by 3% a year, or stays while there are no instalments, and no longer equals OBLGAELD."),
        ("RENTE", lab("REAL", "RENTE"), "Interest rate in per cent. STYLISED by the year the loan was taken out or last reset; no published table is used."),
        ("BIDRAG", lab("REAL", "BIDRAG"), "Yearly fee to the mortgage bank, kroner. STYLISED: 0.5 to 1.2% of the outstanding debt."),
        ("RNTBIND", lab("REAL", "RNTBIND"), "Years the interest rate is fixed: 30 or 20 for a fixed-rate loan, 1, 2, 3, 5 or 10 for a variable-rate loan. Shares by the published amounts of each kind (DNRUDDKS, from 2013)."),
        ("RLOFT", lab("REAL", "RLOFT"), "Interest-rate cap in per cent; 0 when there is none."),
        ("RLOFTUDL", lab("REAL", "RLOFTUDL"), "Date the cap ends, as a number of the form DDMMYYYY (31122030 is 31 December 2030); 0 when there is none."),
        ("AFMULIG", lab("REAL", "AFMULIG"), "Ja when the loan has a period without instalments, otherwise Nej. Shares by the published amounts."),
        ("AFSTART", lab("REAL", "AFSTART"), "First day of the period without instalments, as a number of the form DDMMYYYY; 0 when there is none. Some papers' code reads these three dates as numbers and some as text."),
        ("AFSLUT", lab("REAL", "AFSLUT"), "Last day of that period, ten years later, in the same form."),
        ("LOBETID", lab("REAL", "LOBETID"), "Term of the loan in years: 30 or 20."),
        ("LTIDREST", lab("REAL", "LTIDREST"), "Years left."),
        ("TERMINER", lab("REAL", "TERMINER"), "Payments per year: 4 for most loans, 12, 2 or 1 for some. STYLISED shares."),
        ("LTV", lab("REAL", "LTV"), "Outstanding debt in per cent of the property's value (KOEJD in IND), at most 150. Empty when the borrowers own no property in IND."),
    ]),
}
# Text, number or date as the papers' code treats each variable (conformance.json): AFG_UBSTRFKO is compared with "6",
# and AFSTART, AFSLUT and RLOFTUDL are numbers of the form DDMMYYYY that the code turns into text before date() reads them.
TEXT = {"AJO_ARBNR_SENR", "AJO_CVR_NR_FRA_PROD_JOB", "VMO_DISCO_KODE", "JOURNR", "KON_KONFJOUR", "LAANNR", "EJENDOM", "AFMULIG", "GF_GR019_DB07", "EJDNR",
        "AFG_UBSTRFKO", "AFG_BSTRFKOD"}
DATES = {"ANM_REGDATO", "ANM_SIGTDATO", "ANM_STARTDTO", "ANM_SLUTDATO", "AJO_JOB_START_DATO", "AJO_JOB_SLUT_DATO", "AFG_AFGOEDTO", "SIG_SIGTDTO", "SIG_GER1DTO", "SIG_GER2DTO", "LAANDATO"}
MANY_ROWS = ("RAS", "BFL", "KRAF", "KRSI", "KRKO", "REAL")   # registers where a person has several rows in a file
LAST = {"RAS": 2024, "BFL": 2025, "FIRM": 2022}                # the last file of each, where it is before the last simulated year
FIRST = {"REAL": 2012}


def in_range(reg, y):
    return FIRST.get(reg, 0) <= y <= LAST.get(reg, 9999)


# ---------- RAS: status at the end of November ----------
# Code list: TIMES, Moduldata for Arbejdsmarked, SOC_STATUS_KODE and PRIMAER_STATUS_KODE.
RAS_EMPLOYEE = {"1": 131, "2": 132, "3": 133, "4": 134, "5": 134, "6": 134, "7": 134, "8": 134, "9": 135}
RAS_OUTSIDE = {310: 511, 321: 411, 322: 414, 323: 412, 330: 318, 210: 200, 410: 513, 420: 512}


def ras(G, y, living, idan, akm, rnd):
    """One row per person for the main status at the end of November, and a row for every further job.

    The main status is the job held at the end of November if there is one (IDAN type H, or S for the self-employed);
    the files call the same people employed as the page's employment line does. Among the others, STYLISED: a person is
    unemployed at the end of November with a chance equal to the share of the year they were unemployed (ARLEDGR_BRUTTO),
    and otherwise gets the status that goes with their AKM status for the year; AKM status 210 (unemployed for more than
    half the year) always counts as unemployed. People are those in BEF on 31 December, without children born in December."""
    jobs_of = defaultdict(list)
    for r in idan:
        jobs_of[r[0]].append(r)
    socio = {r[0]: r[1] for r in akm}
    rows = []
    for p in living:
        if p.born.year == y and p.born.month == 12:
            continue                       # not born yet at the end of November
        a = p.age(y) - (1 if p.born.month == 12 else 0)
        base = [p.sex, a, p.ie, p.land, p.kom]
        js = jobs_of.get(p.pnr, [])
        main = next((r for r in js if r[4] == "H"), None)
        own = next((r for r in js if r[4] == "S"), None)
        s = socio.get(p.pnr)
        first = None                       # the job that is the main status, if any
        if own is not None and (main is None or s == 114):
            first, code = own, 110
        elif main is not None:
            first, code = main, RAS_EMPLOYEE.get(str(main[6])[:1], 136)
        elif a < 16:
            code = 512
        elif s not in (310, 321, 322, 323) and 16 <= a <= 66 and rnd.random() < p.led[0] / 1000:
            code = 200
        elif s == 220:
            code = 316 if p.sex == 2 and any(k.born.year == y for k in p.kids) else 317
        else:
            code = RAS_OUTSIDE.get(s, 513)
        job = lambda r, self_=False: [r[1], r[2], "" if self_ else G.WPKOM.get(r[3], ""), r[5], r[6], r[7], r[8]]
        rows.append([p.pnr, 1, code, 1] + base + (job(first, first is own) if first is not None else ["", "", "", "", "", "", ""]))
        for r in js:
            if r is first:
                continue
            if r[4] == "S":
                rows.append([p.pnr, 0, 111, 1] + base + job(r, True))
            elif r[4] in ("H", "B"):
                rows.append([p.pnr, 0, 137, 1] + base + job(r))
            else:
                rows.append([p.pnr, 3, 138, 1] + base + job(r))
    rows.sort(key=lambda r: (r[0], -(r[1] == 1), r[9]))
    return rows


# ---------- BFL: jobs month by month ----------
D6 = defaultdict(list)   # four-digit occupation -> its six-digit codes


def bfl(G, y, living, idan, rnd, path):
    """Every employee job in IDAN cut into calendar months. Wages and hours follow the days in each month and add up to
    the job's year in IDAN exactly. STYLISED: a job runs without breaks from its first day to its last, a person's share
    of pension and benefits on top of the narrow wage is the same all year, and hours are imputed for 3 in 100 jobs.
    The file is written to `path` at once; the number of rows is returned."""
    if not D6:
        for c, lvl, _ in G.K["disco08"]:
            if len(c) == 6:
                D6[c[:4]].append(c)
    person = {p.pnr: p for p in living}
    cols = [v[0] for v in SCHEMA["BFL"][3] if G.in_file(v, y)]
    arbnr_too = "ARBNR" in cols
    jan1, last_day, nov30 = date(y, 1, 1), date(y, 12, 31), date(y, 11, 30)
    lines = []
    for r in idan:
        if r[4] == "S" or r[7] <= 0:
            continue
        p = person[r[0]]
        if p.bfl is None:
            p.bfl = (rnd.uniform(0, 0.04), {})
        extra, six = p.bfl
        if r[6] not in six:
            six[r[6]] = rnd.choice(D6[r[6]]) if D6.get(r[6]) else r[6] + "00"
        start = G.START.get(id(r), 0)
        d0 = jan1 + timedelta(days=start)
        d1 = last_day if start + r[10] >= 365 else d0 + timedelta(days=r[10] - 1)
        if r[4] == "E" and d0 <= nov30 <= d1:     # IDAN says the job did not cover the end of November
            if d0 < nov30:
                d1 = nov30 - timedelta(days=1)
                d0 = max(jan1, min(d0, d1 - timedelta(days=r[10] - 1)))
            else:
                d0 = nov30 + timedelta(days=1)
        elif r[4] in ("H", "B") and not d0 <= nov30 <= d1:   # and these did
            d0, d1 = min(d0, nov30), max(d1, nov30)
        months = []
        for m in range(d0.month, d1.month + 1):
            a = max(d0, date(y, m, 1))
            b = min(d1, date(y, m + 1, 1) - timedelta(days=1) if m < 12 else last_day)
            months.append((a, b, (b - a).days + 1))
        total = sum(n for *_, n in months)
        imputed = rnd.random() < 0.03
        pay_left, hours_left = r[7], r[8] * 100          # hours in hundredths
        G.BROAD[id(r)] = 0
        for i, (a, b, n) in enumerate(months):
            lastm = i == len(months) - 1
            pay = pay_left if lastm else min(pay_left, round(r[7] * n / total))
            hrs = hours_left if lastm else min(hours_left, round(r[8] * 100 * n / total))
            pay_left -= pay
            hours_left -= hrs
            h = hrs / 100
            G.BROAD[id(r)] += round(pay * (1 + extra))
            line = [r[0], r[1], r[2], G.WPKOM.get(r[3], ""), r[5], a.isoformat(), b.isoformat(), pay, round(pay * (1 + extra)), f"{h:.2f}",
                    "0.00" if imputed else f"{h:.2f}", 0 if imputed else 1, f"{h / 160.33:.4f}", six[r[6]]]
            lines.append(line + ([r[1]] if arbnr_too else []))
    lines.sort(key=lambda l: (l[0], l[1], l[5]))
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(",".join(cols) + "\n")
        fh.writelines(",".join(map(str, l)) + "\n" for l in lines)
    return len(lines)


# ---------- FIRM: one row per firm ----------
# DB07's sections, in Statistics Denmark's standard grouping into 19 (classifications.json): by code, and by the first two
# digits for the industry groups of the published tables. 97 to 99 (households, international bodies) belong to S there.
_K07 = json.load(open(os.path.join(HERE, "classifications.json")))["db07"]
SEC = {c: s_ for c, _, s_ in _K07}
DIV = {}
for _c, _, _s in _K07:
    if _s != "X":
        DIV.setdefault(_c[:2], _s)


def section(db07):
    """The section of a six-digit DB07 code, given as text or as a number without its leading zero."""
    c = str(db07)
    return SEC.get(c.zfill(6)) or DIV.get(c.zfill(6)[:2], "X")


def group_section(g):
    """The section of one of the published tables' five-digit industry groups (10001, 62000 ...): by its first two digits."""
    return None if not g[:2].isdigit() or g == "99999" else DIV.get(g[:2])


SIZE = lambda f: "00" if f <= 0 else "1-9" if f < 10 else "10-19" if f < 20 else "20-49" if f < 50 else "50-99" if f < 100 else "100OV"
GROUP10 = {"A": "1", "B": "2", "C": "2", "D": "2", "E": "2", "F": "3", "G": "4", "H": "4", "I": "4", "J": "5", "K": "6", "L": "7", "M": "8", "N": "8",
           "O": "9", "P": "9", "Q": "9", "R": "10", "S": "10"}                      # Statistics Denmark's 10 industry groups
FORM = {"1": 10, "2": 30, "3": 80, "4": 60, "5": 130, "6": 110, "7": 250, "9": 280}   # GF5's groups of legal forms -> one code of JUR_VIRK_FORM each
ACCOUNTS = {"GF_AT": "BAL", "GF_AAT": "ANL", "GF_EGUL": "EGN", "GF_RFEP": "ORD", "GF_AINV": "INV"}
_firm = {}   # CVR number -> [how far the firm lies from its industry's average (stays with the firm), legal form]


def firm(G, y, living, idan, idas, rnd):
    """Firms seen from the workplaces and jobs already simulated. A firm's employees, hours and wages are those of its
    workplaces; its turnover and accounts are the published amount per full-time employee in its industry, times a factor
    that stays with the firm (STYLISED: log-normal, wider for firms without employees)."""
    gy3 = M["gf3"][str(min(y, max(map(int, M["gf3"]))))]
    acc_year = str(min(y, max(int(t) for t, d in M["gf2"].items() if d["TOT"].get("BAL") is not None)))
    gy2 = M["gf2"][acc_year]
    gy5 = M["gf5"][str(min(y, max(map(int, M["gf5"]))))]
    per_fte = defaultdict(dict)   # section -> accounts item -> million kroner per full-time employee, where published
    for item in ACCOUNTS.values():
        num, den = Counter(), Counter()
        for g, d in gy2.items():
            s_ = group_section(g)
            if s_ and d.get(item) is not None and d.get("AFU"):
                num[s_] += d[item]
                den[s_] += d["AFU"]
        for s_ in num:
            per_fte[s_][item] = num[s_] / den[s_]
    def turnover_level(sec, t):   # million kroner per full-time employee, all sizes
        d = M["gf3"][t].get(sec, {}).get("TOT", {})
        return d["OMS"] / d["AFU"] if d.get("OMS") and d.get("AFU") else None
    wages, per_person = Counter(), Counter()
    units = defaultdict(dict)     # CVR -> workplace -> [employees in November, DB07, municipality]
    for r in idan:
        if r[4] != "S":
            per_person[(r[2], r[0])] += r[8]
            wages[r[2]] += r[7]
            units[r[2]].setdefault(r[3], [0, f"{r[5]:06d}", G.WPKOM[r[3]]])
            units[r[2]][r[3]][0] += r[4] == "H"
    hours = Counter()
    for (cvr, _), h in per_person.items():
        hours[cvr] += min(h, 1924)   # a person counts as at most one full-time employee
    units = {cvr: [tuple(u) for u in d.values()] for cvr, d in units.items()}
    own = {}
    person = {p.pnr: p for p in living}
    for r in idan:
        if r[4] == "S" and r[2] not in units:
            own[r[2]] = (f"{r[5]:06d}", person[r[0]].kom)
    nov = Counter()
    for r in idas:
        nov[r[2]] += r[5]
    rows = []
    for cvr in sorted(set(units) | set(own)):
        if cvr in units:
            big = max(units[cvr])
            n_nov, db07, kom = nov[cvr], big[1], big[2]
        else:
            n_nov, (db07, kom) = 0, own[cvr]
        sec = section(db07)
        if cvr not in _firm:
            form = 10
            if cvr in units:
                few = nov[cvr] < 20   # small firms by the number of firms of each form, large ones by their employees
                w = {k: v.get("AFI" if few else "AFU") or 0 for k, v in gy5.get(GROUP10.get(sec, "10"), {}).items() if k in FORM and (k != "1" or few)}
                form = FORM[rnd.choices(list(w), weights=list(w.values()))[0]] if sum(w.values()) > 0 else 80
            _firm[cvr] = [rnd.gauss(0, 1), form]
        z, form = _firm[cvr]
        fte = round(hours[cvr] / 1924, 2)
        size = SIZE(fte)
        cell = gy3.get(sec, {}).get(size) or gy3["TOT"][size]
        if fte > 0:
            base = cell["OMS"] / cell["AFU"] if cell.get("OMS") and cell.get("AFU") else gy3["TOT"][size]["OMS"] / gy3["TOT"][size]["AFU"]
            oms = round(1e6 * base * fte * G.math.exp(0.5 * z - 0.125))
        else:
            c0 = cell if cell.get("OMS") and cell.get("AFI") else gy3["TOT"]["00"]
            oms = round(1e6 * c0["OMS"] / c0["AFI"] * G.math.exp(0.9 * z - 0.405))
        grow = 1.0
        if str(y) != acc_year:   # accounts are published to 2013: later years follow turnover per full-time employee in the industry
            a_, b_ = turnover_level(sec, str(min(y, max(map(int, M["gf3"]))))), turnover_level(sec, acc_year)
            grow = a_ / b_ if a_ and b_ else 1.0
        pf = per_fte.get(sec, {})
        acc = ["", "", "", "", ""]
        if fte > 0 and all(pf.get(k) is not None for k in ACCOUNTS.values()) and pf["BAL"] > 0:
            noise = lambda sd: G.math.exp(sd * rnd.gauss(0, 1) - sd * sd / 2)
            at = round(1e6 * pf["BAL"] * fte * grow * G.math.exp(0.5 * z - 0.125) * noise(0.3))
            share = lambda k: min(0.98, max(0.0, pf[k] / pf["BAL"]) * noise(0.25))      # fixed assets and equity are parts of the assets
            acc = [at, round(at * share("ANL")), round(at * share("EGN")),
                   round(1e6 * pf["ORD"] * fte * grow * G.math.exp(0.5 * z - 0.125) * (1 + 0.6 * rnd.gauss(0, 1))),
                   round(1e6 * pf["INV"] * fte * grow * G.math.exp(0.5 * z - 0.125) * noise(0.5))]
        rows.append([cvr, n_nov, n_nov + {10: 1, 30: 2}.get(form, 0), f"{fte:.2f}", round(1.12 * wages[cvr]), oms] + acc +
                    [int(db07), int(db07[:4]), sec, form, kom, G.C["kom"][kom][2]])
    return rows


# ---------- KRAF, KRSI, KRKO: charges and decisions ----------
CRIME_AGE = lambda a: str(a) if a <= 24 else "25-29" if a < 30 else f"{a // 10 * 10}-{a // 10 * 10 + 9}" if a < 80 else "80-"
UNSUSP, SUSP, FINED = {"111", "112", "113", "114", "115", "116", "117", "118"}, {"112", "113", "121", "122", "123", "124"}, {"114", "123", "124"}
_ger7 = defaultdict(list)
for _r in CODES["AFG_GER7"]["codes"]:
    if len(_r[2]) == 7 and not any(w in _r[3] for w in ("udgået", "Udgået", "kke aktiv")):   # codes the list marks as no longer in use are left out
        _ger7[_r[2][:4]].append(int(_r[2]))
_typ3 = {r[2]: r[3] for r in CODES["AFG_AFGTYP3"]["codes"]}
_typko = {}
for _r in CODES["AFG_AFGTYPKO"]["codes"]:
    _typko.setdefault(_r[3], int(_r[2]))
TYPKO = {k: _typko[t] for k, t in _typ3.items() if t in _typko}   # same wording in both lists
DEC_CODE = {k: v[:3] for k, v in M["straf_labels"]["decision"].items()}   # a published kind of decision -> its code; the first where the table groups several
YOUTH = {"118", "311", "345", "510"}                              # youth sanctions, conditions and contracts: under 18 only


def crime(G, files, rnd):
    """Decisions, the charges behind them and further charges decided with them, for every year, made after the lives
    are simulated. The number of decisions of each kind of offence follows the published number for the person's sex
    and age (STRAF40), scaled to the sandbox; the kind of decision follows the published mix for the offence.
    STYLISED: who they are. A person has a leaning that stays for life and counts for more outside traffic offences,
    and a decision in the last two years makes the next one twice as likely. Sentence lengths, fines, the time
    from offence to charge to decision, and the further charges (one in five criminal-code decisions has one to three)
    are stylised too."""
    lean, last, serial, full = {}, {}, Counter(), {}      # full: case number -> (kind of offence, seven-digit code), for the reports
    kraf, krsi, krko = defaultdict(list), defaultdict(list), defaultdict(list)
    born = {p.pnr: p.born for p in G.ALL}

    def journr(yy):
        serial[yy] += 1
        return f"9900XXXXX{serial[yy]:05d}{yy % 100:02d}"

    def age_on(pnr, dd):
        b = born[pnr]
        return dd.year - b.year - ((dd.month, dd.day) < (b.month, b.day))

    def code(off, d7, yy):      # from 2020 the files carry only the first four digits, with 000
        return int(off + "000") if yy >= 2020 else d7

    for y in range(G.Y0, G.Y1 + 1):
        cells = defaultdict(list)
        for r in files[f"BEF{y}12"]:
            if r[2] >= 15:
                cells[("M" if r[3] == 1 else "K", CRIME_AGE(r[2]))].append(r[0])
        dk = Counter()
        for sex in (1, 2):
            for a in range(15, 100):
                dk[("M" if sex == 1 else "K", CRIME_AGE(a))] += G.pop(y, sex, a)
        kinds = M["decisions_kind"][str(y)]
        for (s_, g), ps in sorted(cells.items()):
            t = M["decisions_age"][str(y)].get(s_, {}).get(g, {})
            for p_ in ps:
                if p_ not in lean:
                    lean[p_] = rnd.gauss(0, 1)
            for off in sorted(t):
                mean = t[off] * len(ps) / max(dk[(s_, g)], 1)
                n = int(mean) + (rnd.random() < mean - int(mean))
                if not n or off not in kinds or not _ger7.get(off):
                    continue
                pull = 0.4 if off[0] == "2" else 1.0
                wts = [G.math.exp(pull * lean[p_]) * (2 if y - last.get(p_, -9) <= 2 else 1) for p_ in ps]
                for pnr in rnd.choices(ps, weights=wts, k=n):
                    b = born[pnr]
                    fifteen = date(b.year + 15, 3, 1) if (b.month, b.day) == (2, 29) else date(b.year + 15, b.month, b.day)
                    d = date(y, 1, 1) + timedelta(days=rnd.randrange(365))
                    if d <= fifteen:                       # nobody under 15 is charged
                        d = date(y, 12, 31)
                    grown = age_on(pnr, d) >= 18
                    pick = {k: v for k, v in kinds[off].items() if not (grown and DEC_CODE[k] in YOUTH)}
                    if not pick:
                        continue
                    typ = DEC_CODE[rnd.choices(list(pick), weights=list(pick.values()))[0]]
                    if typ in ("211", "411") and rnd.random() < 0.5:   # the table gives 211 and 212, and 411 to 414, together
                        typ = "212" if typ == "211" else rnd.choice(("412", "413", "414"))
                    d7 = rnd.choice(_ger7[off])
                    ub = max(7, round(G.math.exp(rnd.gauss(4.2, 1.1)))) if typ in UNSUSP else 0
                    be = max(7, round(G.math.exp(rnd.gauss(3.7, 0.7)))) if typ in SUSP else 0
                    fine = round(G.math.exp(rnd.gauss(7.6 if off[0] == "2" else 8.0, 0.7)), -2) if typ[0] == "2" or typ in FINED else 0
                    extra = rnd.choice((1, 1, 2, 3)) if off[0] == "1" and rnd.random() < 0.2 else 0
                    j = journr(y)
                    full[j] = (off, d7)
                    kraf[y].append([pnr, j, d.isoformat(), code(off, d7, y), int(typ), TYPKO.get(typ, ""), age_on(pnr, d), ub, "2" if ub else "0", be, "2" if be else "0", int(fine), extra, 1])
                    sig = max(fifteen, d - timedelta(days=rnd.randint(20, 400)))
                    done = max(fifteen, sig - timedelta(days=rnd.randint(0, 120)))
                    krsi[sig.year].append([pnr, j, sig.isoformat(), done.isoformat(), done.isoformat(), code(off, d7, sig.year), age_on(pnr, sig), extra, 1])
                    for _ in range(extra):
                        kj = journr(y)
                        k7 = rnd.choice(_ger7[off])
                        full[kj] = (off, k7)
                        krko[y].append([pnr, j, kj, code(off, k7, y), TYPKO.get(typ, "")])
                        ksig = max(fifteen, sig - timedelta(days=rnd.randint(0, 60)))
                        kdone = max(fifteen, ksig - timedelta(days=rnd.randint(0, 120)))
                        krsi[ksig.year].append([pnr, kj, ksig.isoformat(), kdone.isoformat(), kdone.isoformat(), code(off, k7, ksig.year), age_on(pnr, ksig), 0, 1])
                    last[pnr] = y
    new = reports(G, files, krsi, full, code, rng(G, "kran", 17))   # case numbers with the year of the report, for all four files
    for y in range(G.Y0, G.Y1 + 1):
        for r in kraf[y]:
            r[1] = new[r[1]]
        for r in krsi[y]:
            r[1] = new[r[1]]
        for r in krko[y]:
            r[1], r[2] = new[r[1]], new[r[2]]
        files[f"KRAF{y}12"] = sorted(kraf[y], key=lambda r: (r[0], r[2], r[1]))
        files[f"KRSI{y}12"] = sorted(krsi[y], key=lambda r: (r[0], r[2], r[1]))
        files[f"KRKO{y}12"] = sorted(krko[y], key=lambda r: (r[0], r[1], r[2]))


NO_END = "1599-12-31"      # the real register's value for an offence without an end date


def reports(G, files, krsi, full, code, rnd):
    """KRAN: one row per reported offence. Every charge for an offence that is not a traffic offence gets the report it
    came from, with the same case number. Reports without a charge are added until each kind of offence has the published
    number of reports of the year (STRAF20), scaled by the sandbox's people against Denmark's; where the charges alone
    are more than that, no report is added and none is taken away.
    Returns the case number of every charge: its last two digits are the year the case was made, which is the year of
    the report, or of the charge for a traffic offence.
    STYLISED: the dates around the offence, the municipality, and which reports have no end date."""
    serial, new = Counter(), {}

    def number(yy):
        serial[yy] += 1
        return f"9900XXXXX{serial[yy]:05d}{yy % 100:02d}"

    there = {y: {r[0]: r[4] for r in files[f"BEF{y}12"]} for y in range(G.Y0 - 1, G.Y1 + 1)}
    kran, have = defaultdict(list), Counter()
    for y in sorted(krsi):
        for r in krsi[y]:                                   # [person, case, date of charge, first and last date of offence, ...]
            off, d7 = full[r[1]]
            start, sig = date.fromisoformat(r[3]), date.fromisoformat(r[2])
            reg = sig if off[0] == "2" else start + timedelta(days=rnd.randint(0, min(14, (sig - start).days)))
            new[r[1]] = number(reg.year)
            if off[0] == "2" or reg.year < G.Y0:
                continue
            kom = next(there[t][r[0]] for t in (reg.year, reg.year - 1, sig.year, sig.year - 1, G.Y1) + tuple(range(G.Y0 - 1, G.Y1)) if r[0] in there.get(t, ()))
            kran[reg.year].append([new[r[1]], code(off, d7, reg.year), kom, reg.isoformat(), r[2] if sig <= date(reg.year + 1, 1, 31) else "",
                                   r[3], NO_END if rnd.random() < 0.48 else r[4]])
            have[(reg.year, off)] += 1
    for y in range(G.Y0, G.Y1 + 1):
        people = sorted(there[y])
        for off, want in sorted(expected(G, files, y).items()):
            if not _ger7.get(off) and y < 2020:             # no seven-digit code in the list; from 2020 four digits are enough
                continue
            mean = max(0.0, want - have[(y, off)])
            for _ in range(int(mean) + (rnd.random() < mean - int(mean))):
                reg = date(y, 1, 1) + timedelta(days=rnd.randrange(365))
                u, v = rnd.random(), rnd.random()
                later = v >= 0.61                           # with the charged reports, 31 in 100 have a later end
                start = (reg - timedelta(days=min(rnd.randint(int(later), 10), (reg - date(y, 1, 1)).days)) if u < 0.95
                         else date(y - 1, 12, 31) - timedelta(days=rnd.randrange(120)) if u < 0.99 else date(y - 2, 12, 31) - timedelta(days=rnd.randrange(365)))
                end = NO_END if v < 0.48 else (start + timedelta(days=rnd.randint(1, min(30, (reg - start).days))) if later and reg > start else start).isoformat()
                kran[y].append([number(y), code(off, rnd.choice(_ger7[off]) if _ger7.get(off) else 0, y), there[y][rnd.choice(people)], reg.isoformat(), "", start.isoformat(), end])
        files[f"KRAN{y}12"] = sorted(kran[y], key=lambda r: (r[3], r[0]))
    return new


def expected(G, files, y):
    """Reported offences of a year by kind of offence: the published number (STRAF20), scaled to the sandbox's people."""
    scale = len(files[f"BEF{y}12"]) / sum(G.pop(y, s, a) for s in (1, 2) for a in range(126))
    return {off: n["ANM"] * scale for off, n in M["reports"][str(y)].items() if n.get("ANM")}


# ---------- REAL: mortgage loans ----------
_loan = {}   # person -> the loan they hold
_ejd = set()   # the property numbers given out so far, in any year
FIXED_RATE = lambda t: 5.0 if t <= 2008 else 4.0 if t <= 2011 else 3.5 if t <= 2013 else 2.5 if t <= 2016 else 2.0 if t <= 2018 else 1.0 if t <= 2021 else 4.0 if t == 2022 else 5.0 if t == 2023 else 4.0
VAR_RATE = lambda t: 4.5 if t <= 2008 else 2.0 if t <= 2011 else 0.5 if t <= 2014 else 0.0 if t <= 2021 else 2.5 if t == 2022 else 3.5
FIXBUCKET = {"M6M": 1, "1A": 1, "2A": 2, "3A": 3, "5A": 5, "S5A": 10}


def real(G, y, living, rnd):
    """Mortgage loans for the people with mortgage-bond debt in IND. Two people who live together and both have such debt
    share one loan. A loan starts at the debt IND shows that year and then follows its own course: it keeps its number,
    and the outstanding debt falls by 3% a year, or stays while there are no instalments. It is replaced by a new loan
    with a chance of 8% a year (a refinancing), when its term runs out, when the borrowers are no longer the same people
    or have moved to another municipality, and when IND's debt has moved to more than three times or less than a third
    of the loan. In the first file (2012) loans are up to twelve years old; later a new loan is dated in its year. So RESTOBL equals OBLGAELD in the year a loan is taken out and drifts from
    it afterwards: debt in IND moves more from year to year than a loan can. The mix of fixed and variable rates and of
    loans with and without instalments follows the published amounts (DNRUDDKS, households, owner-occupied homes,
    December). STYLISED: the 8%, the 3%, interest rates by the year the loan was taken out or last reset, and fees."""
    mt = M["mortgage"][str(min(max(y, min(map(int, M["mortgage"]))), max(map(int, M["mortgage"]))))]
    kinds, wts = [], []
    for io in ("J", "N"):   # with instalments, without
        if mt.get(f"JALLE|ALLE|{io}"):
            kinds.append(("fixed", None, io)); wts.append(mt[f"JALLE|ALLE|{io}"])
        if mt.get(f"NJN|ALLE|{io}"):
            kinds.append(("cap", None, io)); wts.append(mt[f"NJN|ALLE|{io}"])
        for b in FIXBUCKET:
            if mt.get(f"NUL|{b}|{io}"):
                kinds.append(("var", b, io)); wts.append(mt[f"NUL|{b}|{io}"])
    again = rng(G, "ejdnr", 20)   # its own stream: a number drawn again changes that number and nothing else
    seen, rows, now = set(), [], {}
    for p in living:
        if p.pnr in seen or p.inc is None or p.inc.get("OBLGAELD", 0) <= 0:
            continue
        q = p.partner if p.partner is not None and p.partner.inc is not None and p.partner.inc.get("OBLGAELD", 0) > 0 else None
        who = sorted([p] + ([q] if q is not None else []), key=lambda x: x.pnr)
        seen.update(x.pnr for x in who)
        debt = sum(x.inc["OBLGAELD"] for x in who)
        key, home_kom = tuple(x.pnr for x in who), who[0].kom
        L = next((_loan[x.pnr] for x in who if x.pnr in _loan), None)
        if L is not None and (L["who"] != key or L["kom"] != home_kom):
            L = None                               # other borrowers than last year, or another home: a new loan
        if L is not None:
            rest = L["rest"] if L["io"] and y < L["date"].year + 10 else round(0.97 * L["rest"])
            if not (rest / 3 <= debt <= rest * 3) or y - L["date"].year >= L["term"] or rnd.random() < 0.08:
                L = None
            else:
                L["rest"] = rest
                if L["kind"] != "fixed" and (y - L["date"].year) % L["fix"] == 0:
                    L["rate"] = VAR_RATE(y) + rnd.choice((-0.5, 0, 0, 0.5))   # the rate is reset
        if L is None:
            adult = max(x.born.year for x in who) + 18
            back = min(rnd.randint(1, 12), max(0, y - adult)) if y == FIRST["REAL"] else 0   # in the first file most loans are older than the file
            d = date(y - back, rnd.randint(1, 12), rnd.randint(1, 28))
            kind, bucket, io = rnd.choices(kinds, weights=wts)[0]
            term = 30 if rnd.random() < 0.8 else 20
            L = {"nr": f"{rnd.randrange(10 ** 13, 10 ** 14)}", "date": d, "kind": kind, "fix": term if kind == "fixed" else 1 if kind == "cap" else FIXBUCKET[bucket],
                 "io": io == "N", "term": term, "rest": debt, "who": key, "kom": home_kom, "orig": debt if io == "N" else round(debt / 0.97 ** (y - d.year)),
                 "ejd": f"{rnd.randrange(10 ** 6, 10 ** 7)}", "cap": 5.0 if kind == "cap" else 0, "pay": rnd.choices((4, 12, 2, 1), weights=(80, 15, 3, 2))[0]}
            while L["ejd"] in _ejd:                # the number belongs to another property
                L["ejd"] = f"{again.randrange(10 ** 6, 10 ** 7)}"
            _ejd.add(L["ejd"])
            L["rate"] = (FIXED_RATE(d.year) if kind == "fixed" else VAR_RATE(d.year)) + rnd.choice((-0.5, 0, 0, 0.5))
        home = sum(x.inc.get("KOEJD", 0) for x in who)
        ltv = "" if home <= 0 else min(150, round(100 * L["rest"] / home))
        io_end = L["date"].replace(year=L["date"].year + 10)
        fee = round(L["rest"] * (0.005 + 0.004 * L["io"] + 0.003 * (ltv != "" and ltv > 60)))
        for x in who:
            now[x.pnr] = L
            dmy = lambda d_: int(f"{d_.day:02d}{d_.month:02d}{d_.year}")
            rows.append([x.pnr, L["nr"], L["date"].isoformat(), "Ejer", x.kom, L["ejd"], L["orig"], L["rest"], f'{L["rate"]:.2f}', fee, L["fix"],
                         L["cap"], dmy(io_end) if L["cap"] else 0, "Ja" if L["io"] else "Nej", dmy(L["date"]) if L["io"] else 0, dmy(io_end) if L["io"] else 0,
                         L["term"], max(0, L["term"] - (y - L["date"].year)), L["pay"], ltv])
    _loan.clear()
    _loan.update(now)   # a loan ends when its borrowers have no mortgage-bond debt in IND
    rows.sort(key=lambda r: (r[0], r[1]))
    return rows


# ---------- called by generate.py ----------
_R = {}


def rng(G, name, k):
    if name not in _R:
        _R[name] = random.Random(G.SEED + k)
    return _R[name]


def year(G, y, living, idan, idas, akm, files, big):
    if in_range("RAS", y):
        files[f"RAS{y}11"] = ras(G, y, living, idan, akm, rng(G, "ras", 10))
    if in_range("BFL", y):
        big[f"BFL{y}12"] = bfl(G, y, living, idan, rng(G, "bfl", 11), os.path.join(G.OUT, f"BFL{y}12.csv"))
    if in_range("FIRM", y):
        files[f"FIRM{y}"] = firm(G, y, living, idan, idas, rng(G, "firm", 12))
    if in_range("REAL", y):
        files[f"REAL{y}"] = real(G, y, living, rng(G, "real", 13))


def after(G, files, big):
    """Registers that are made once all years are simulated."""
    crime(G, files, rng(G, "crime", 14))


def checks(G, files, big):
    """What must hold between the new files and the old ones; the run stops if one fails."""
    seen, charged, loan_of = set(), {}, {}
    for name, rows in files.items():
        if name.startswith("KRSI"):
            charged.update({r[1]: r for r in rows})
    for name, rows in files.items():
        if name.startswith("KRAN"):
            y, n, c = int(name[4:8]), Counter(), Counter()
            for r in rows:
                k = charged.get(r[0])
                assert r[0] not in seen and len(r[0]) == 16 and r[0][-2:] == f"{y % 100:02d}", f"{name}: a case number twice, not 16 characters or of another year"
                seen.add(r[0])
                assert r[3][:4] == str(y) and r[5] <= r[3] and (r[6] == NO_END or r[5] <= r[6] <= r[3]), f"{name}: dates out of order"
                assert r[4] == (k[2] if k and k[2] <= f"{y + 1}-01-31" else "") and (not k or r[3] <= k[2]), f"{name}: the date of the charge is not the one in KRSI"
                assert not k or (r[5] == k[3] and r[6] in (NO_END, k[4])), f"{name}: the dates of the offence are not those in KRSI"
                assert str(r[1])[0] in "13" and len(str(r[1])) == 7 and (y < 2020 or r[1] % 1000 == 0), f"{name}: an offence code that is not a reported offence, or not cut to four digits from 2020"
                n[str(r[1])[:4]] += 1
                c[str(r[1])[:4]] += k is not None
            for off, want in expected(G, files, y).items():
                assert not (_ger7.get(off) or y >= 2020) or max(c[off], int(want)) <= n[off] <= max(c[off], int(want) + 1), f"{name}: {n[off]} reports of offence {off} where about {want:.1f} are expected"
    for name, rows in files.items():
        if name.startswith("RAS"):
            y = name[3:7]
            first = [r for r in rows if r[1] == 1]
            assert [r[0] for r in first] == [r[0] for r in files[f"BEF{y}12"] if r[1][:7] != f"{y}-12"], f"{name}: the main rows are not the people in BEF born before December"
            assert all(r[5] >= 0 for r in rows), f"{name}: a negative age"
            jobs = Counter(r[0] for r in files[f"IDAN{y}"])
            mine = Counter(r[0] for r in rows if r[9] != "")
            assert jobs == mine, f"{name}: not the same jobs as IDAN"
            working = {r[0] for r in first if 110 <= r[2] <= 136}
            assert working == {r[0] for r in files[f"IDAN{y}"] if r[4] in ("H", "S")}, f"{name}: employed at the end of November differs from IDAN"
        if name.startswith("FIRM") and f"IDAS{name[4:]}" in files:
            nov = Counter()
            for r in files[f"IDAS{name[4:]}"]:
                nov[r[2]] += r[5]
            assert all(r[1] == nov.get(r[0], 0) for r in rows), f"{name}: employees differ from the workplaces in IDAS"
            assert len({r[0] for r in rows}) == len(rows), f"{name}: a firm appears twice"
        if name.startswith("KRAF"):
            y = name[4:8]
            ok = {r[0] for r in files[f"BEF{y}12"]}
            assert all(r[0] in ok and r[6] >= 15 for r in rows), f"{name}: a decision for someone not in BEF or under 15"
            assert all(r[6] < 18 for r in rows if str(r[4]) in YOUTH), f"{name}: a youth decision for an adult"
            assert all(r[6] >= 15 for r in files[f"KRSI{y}12"]), f"{name}: a charge before the age of 15"
            assert all((r[7] > 0) == (str(r[4]) in UNSUSP) and (r[9] > 0) == (str(r[4]) in SUSP) for r in rows), f"{name}: sentence lengths do not go with the kind of decision"
            joined = Counter(r[1] for r in files[f"KRKO{y}12"])
            assert all(joined.get(r[1], 0) == r[12] for r in rows), f"{name}: further charges do not match KRKO"
        if name.startswith("REAL"):
            y = name[4:]
            age = {r[0]: r[2] for r in files[f"BEF{y}12"]}
            assert all(age[r[0]] - (int(y) - int(r[2][:4])) >= 17 for r in rows), f"{name}: a borrower who was a child when the loan was taken out"
            assert all(r[2][:4] <= y for r in rows), f"{name}: a loan dated after the file"
            per = defaultdict(set)
            for r in rows:
                per[r[1]].add(r[0])
            assert all(1 <= len(v) <= 2 for v in per.values()), f"{name}: a loan with no or more than two borrowers"
            assert all(loan_of.setdefault(r[5], r[1]) == r[1] for r in rows), f"{name}: a property number with two loans, in this file or an earlier one"
    for name, n in big.items():                                   # the file is read back from disk, a row at a time
        if name.startswith("BFL") and f"IDAN{name[3:7]}" in files:
            y = name[3:7]
            pay, hours = defaultdict(int), defaultdict(int)
            with open(os.path.join(G.OUT, name + ".csv"), encoding="utf-8") as fh:
                next(fh)                                          # the line of variable names
                for l in fh:
                    n -= 1
                    c = l.rstrip("\n").split(",")
                    pay[(c[0], c[1])] += int(c[7])
                    hours[(c[0], c[1])] += round(float(c[9]) * 100)
                    assert c[5][:7] == c[6][:7] and c[5] <= c[6] and c[5][:4] == y, f"{name}: a row runs over more than one month, or outside the year"
            assert n == 0, f"{name}: the file does not have the rows that were made"
            want_pay, want_hours = defaultdict(int), defaultdict(int)
            for r in files[f"IDAN{y}"]:
                if r[4] != "S" and r[7] > 0:
                    want_pay[(r[0], r[1])] += r[7]
                    want_hours[(r[0], r[1])] += r[8] * 100
            assert pay == want_pay and hours == want_hours, f"{name}: months do not add up to the year in IDAN"
