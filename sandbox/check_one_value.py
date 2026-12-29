"""Columns that hold one value here and are in the files all the same, because code written on the real registers names them. Committed before the columns were made.

A column is in only if its one value is true for the people and firms of Datamark and documented, by Statistics Denmark, by the health authorities or in law. Four things are checked for each:
its place (the last columns of its register, so nothing before them moved), its value in every row, how it is stored, and that its text says in plain words that there is one value here and nothing can be analysed with it.
Then what makes the value true, read from the files again, and that the columns whose value is not documented are not here.
Reads the CSV files only and shares no code with the modules that make them.
Run: python3 sandbox/check_one_value.py <folder with the CSV files>"""
import csv, os, re, sys
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
FOLDER = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "out")
TIMES = "https://www.dst.dk/da/Statistik/dokumentation/Times/"
BIRTHS = "https://sundhedsdatastyrelsen.dk/Media/638650989728109987/Dokumentation_Foedselsregisteret_2019_og_frem.xlsx"
PENSION = "https://tax.dk/jv/ca/C_A_10_2_4_1.htm"           # The Danish Tax Agency's legal guide, C.A.10.2.4.1: index contracts could be made from 1 April 1957 to 24 November 1971, by people of 18 to 56
# register -> its last columns: (name, the value, or a rule from the row to the value, how it is stored, where the value is documented[, last year of the column])
COLUMNS = {
    "EJER": [("EJERFORHKOD", "10", "number", TIMES + "ejendomsstatistik/ejerforhkod")],
    "EJSA": [("EJERFORH_FOR_SALG", lambda r: "10" if r["OVERTAG_DATO"] >= "2010" else "", "number", TIMES + "ejendomssalg/ejerforh-for-salg"),        # the variable began in 2010
             ("DELSALG", "0", "number", TIMES + "ejendomssalg/delsalg")],
    "FORMAND": [("EJENDOMTYPE", "46", "number", TIMES + "moduldata-for-formue-og-gaeld/ejendomtype")],
    "UHDI": [("STATISTIKKODE", "A", "text", TIMES + "Udenrigshandel-med-varer/Udenrigshandel-i-forskningsservice/STATISTIKKODE")],
    "UH_VARER": [("STATISTIKKODE", "A", "text", TIMES + "Udenrigshandel-med-varer/Udenrigshandel-i-forskningsservice/STATISTIKKODE")],
    "INPI": [("ARBPEN13", "0", "number", PENSION), ("PRIPEN13", "0", "number", PENSION)],
    "DMRB": [("KOERETOEJART", "1", "number", TIMES + "bilregister-dmr/datasaet-til-statistikproduktion/koeretoejart"),
             ("EJERSEKTOR", "CPR", "text", TIMES + "bilregister-dmr/datasaet-til-statistikproduktion/ejersektor")],
    "LPR_ADM": [("V_BEHDAGE", "", "number", "https://cdn1.gopublic.dk/sundhedsdatastyrelsen/media/15750/FI%202016%201%20TEKN.pdf")],
    "KRIN": [("IND_UBSTRFKO", "0", "text", TIMES + "kriminalstatistik/ind-ubstrfko"), ("IND_UBSTRFLG", "0", "number", TIMES + "kriminalstatistik/ind-ubstrflg"),
             ("IND_OVERFKOD", "-", "text", TIMES + "kriminalstatistik/ind-overfkod"), ("IND_INRMARK", "1", "number", TIMES + "kriminalstatistik/ind-inrmark")],
    "KROF": [("OFR_INRMARK", "1", "number", TIMES + "Kriminalstatistik/OFR-INRMARK")],
    "KRSI": [("SIG_INRMARK", "1", "number", TIMES + "Kriminalstatistik/SIG-INRMARK")],
    "MFR_NYFOEDTE": [("FOEDSEL", "1", "number", BIRTHS), ("LEVENDEFOEDTDOEDFOEDT", "1", "number", BIRTHS), ("ANTALBOERNIFOEDSLEN", "1", "number", BIRTHS), ("ANTALLEVENDEFOEDTEIFOEDSLEN", "1", "number", BIRTHS),
                     ("BARNSNUMMERIFOEDSLEN", "1", "number", BIRTHS), ("DOEDFOERSTEAAR_BARN", lambda r: lived(r["PNR_BARN"], r["FOEDSELSDATO_BARN"]), "number", BIRTHS)],
    "FTDB": [("MADOPT", "1", "text", TIMES + "fertilitetsdatabasen--afsluttet-/madopt")],
    "FAIK": [("FAMRESTINDK_13", "0", "number", TIMES + "familieindkomst/famrestindk-13")],
    "LON": [("OPRANDEL", "1", "number", TIMES + "loenstatistik/oprandel")],
    "LONN": [("OPRANDEL", "1", "number", TIMES + "loenstatistik/oprandel")],
    "IND": [("OMFANG", "1", "number", TIMES + "moduldata-for-indkomst--forbrug-og-priser/omfang"),
            ("DSPSUM", "0", "number", "https://www.dst.dk/da/TilSalg/data-til-forskning/generelt-om-data/dokumentation-af-data/hoejkvalitetsvariable/personindkomster/dspsum", 2008)],
}
# not here, because the value is not documented or only inferred, or not true for everybody: register -> names
OUT = {"MFR": ["LEVENDE_ELLER_DOEDFOEDT", "FLERFOLDSFOEDSEL_BEREGNET", "BARNSNUMMER_FLERFOLDSFOEDSEL", "FLERFOLDSGRAVIDITET"], "MFR_NYFOEDTE": ["ANTALDOEDFOEDTEIFOEDSLEN"], "PSYK_ADM": ["C_KONTAARS"],
       "DMRB": ["E_GYLDIGTIL", "STANDARDPRISDKK"], "VARS": ["BRANCHE_HIST_START"], "AKM": ["OMFANG"], "IND": ["REVAL", "KHFLYGT", "ADAGPAGN"]}
INDEX = {"04", "13"}                                         # CPSSKATKOD, "Indeksordning" in the value set: https://www.dst.dk/da/Statistik/dokumentation/Times/moduldata-for-formue-og-gaeld/pensionsformue/cpsskatkod
SAYS = ("one value here", "cannot be analysed")
wrong = {}


def read(name):
    with open(os.path.join(FOLDER, name), encoding="utf-8", newline="") as fh:
        yield from csv.DictReader(fh)


def files(register):
    """[(year, name)] of the yearly files of a register, or its one file."""
    return sorted((int(m[1]), n) for n in os.listdir(FOLDER) if (m := re.fullmatch(register + r"(\d{4})(?:\d\d)?\.csv", n)))


def rule(what, broken):
    wrong[what] = broken


dead = {r["PNR"]: r["DODDATO"] for _, n in files("DOD") for r in read(n)}


def lived(child, born):
    """Days from birth to a death before the first birthday; empty without one."""
    n = (date.fromisoformat(dead[child]) - date.fromisoformat(born)).days if child in dead else 365
    return str(n) if n < 365 else ""


def main():
    text = {(r["register"], r["variable"]): r for r in read("variables.csv")}
    of = {}
    for reg, spec in COLUMNS.items():
        place = rows = 0
        bad = {c[0]: 0 for c in spec}
        there = files(reg)
        for y, name in there:
            want = [c for c in spec if len(c) < 5 or y <= c[4]]
            with open(os.path.join(FOLDER, name), encoding="utf-8", newline="") as fh:
                head = next(csv.reader(fh))
            place += head[-len(want):] != [c[0] for c in want]
            here = [c for c in want if c[0] in head]
            for c in want:
                bad[c[0]] += c not in here                          # a file without the column counts as one broken row
            for r in read(name):
                rows += 1
                for c in here:
                    bad[c[0]] += r[c[0]] != (c[1](r) if callable(c[1]) else c[1])
        rule(f"{reg}: {len(there)} files, the columns with one value are the last ones, in this order", place or int(not there))
        for c in spec:
            t = text.get((reg, c[0]), {"stored_as": "", "in_the_sandbox": ""})
            rule(f"{reg}.{c[0]}: the documented value in every row of {rows:,}", bad[c[0]])
            rule(f"{reg}.{c[0]}: stored as {c[2]}, and the text says that there is one value and nothing to analyse", int(t["stored_as"] != c[2]) + sum(s not in t["in_the_sandbox"] for s in SAYS))
    for reg, names in OUT.items():
        for n in names:
            rule(f"{reg}.{n}: not here", int((reg, n) in text))

    # ---------- why the values are true
    rule("LPR_ADM: a contact that began before 2002, for which days of treatment could be filled in", sum(r["D_INDDTO"] < "2002" for _, n in files("LPR_ADM") for r in read(n)))
    rule("FAIK: income that is neither earnings, transfers, pension nor from wealth, by the formula of FAMRESTINDK_13", sum(
        int(r["FAMINDKOMSTIALT_13"]) != sum(int(r[c]) for c in ("FAMERHVERVSINDK_13", "FAMOFF_OVERFORSEL_13", "FAMPRIVAT_PENSION_13", "FAMFORMUEINDK_BRUTTO")) for _, n in files("FAIK") for r in read(n)))
    bef, away = {}, 0                                               # OMFANG 1: at least 15 years old, and living here at both ends of the year
    for y, n in files("BEF"):
        if n.endswith("12.csv"):
            bef[y] = {r["PNR"]: int(r["ALDER"]) for r in read(n)}
    for y, n in files("IND"):
        away += sum(bef[y].get(r["PNR"], 0) < 15 or r["PNR"] not in bef[y - 1] for r in read(n))
    rule("IND: somebody under 15 or not living in Denmark on 31 December of the year and of the year before", away)
    rule("PENSFORM: somebody with an index-linked scheme (INDEX), who could pay into one", sum(r["CPSSKATKOD"] in INDEX for _, n in files("PENSFORM") for r in read(n)))
    seen, again = set(), 0                                          # IND_OVERFKOD "-": the first or only stay with that code in a case
    for _, n in files("KRIN"):
        for r in read(n):
            again += (r["PNR"], r["JOURNR"], r["IND_FGSLKOD"]) in seen
            seen.add((r["PNR"], r["JOURNR"], r["IND_FGSLKOD"]))
    rule("KRIN: a second stay of a person with the same case and the same code, which would be a transfer", again)
    twins, born = 0, {}
    for _, n in files("MFR_NYFOEDTE"):
        for r in read(n):
            d = date.fromisoformat(r["FOEDSELSDATO_BARN"]).toordinal()
            twins += any(abs(d - x) <= 1 for x in born.get(r["PNR_MOR"], ()))
            born.setdefault(r["PNR_MOR"], []).append(d)
    rule("MFR_NYFOEDTE: two children of a mother on one day or on days side by side", twins)
    print("\n".join(f"{'FAIL' if b else 'ok  '} {w}" + (f": {b:,}" if b else "") for w, b in wrong.items()))
    print(f"{sum(not b for b in wrong.values())} of {len(wrong)} rules hold")
    return int(any(wrong.values()))


if __name__ == "__main__":
    sys.exit(main())
