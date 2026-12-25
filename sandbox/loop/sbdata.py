"""Read a sandbox town the way a script on the research machine reads the registers: by register name and year.

    sb = SB()                          # the published town in sandbox/out; SB(folder) for a town built with another seed
    bef = sb.load("BEF", 2015)         # one file, columns named as in the register, text, numbers and dates as stored
    ind = sb.panel("IND", range(2010, 2016), ["PNR", "LOENMV_13"])   # several years stacked, with a YEAR column

Asking for a register, a year or a variable the sandbox does not have raises Missing, which is how the harness learns
that a paper's code would stop at that point."""
import csv, os, re

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), "out")
SUFFIX = {"BEF": "12", "UDDA": "09", "IND": "12", "AKM": "12", "LMDB": "12", "RAS": "11", "BFL": "12", "KRAF": "12", "KRSI": "12", "KRKO": "12"}   # month in the file name; the others carry the year only


class Missing(Exception):
    """The sandbox lacks a register, a year of it, or a variable that the code needs."""


class SB:
    def __init__(self, folder=OUT):
        self.folder = folder
        self.kind, self.vars = {}, {}
        for r in csv.DictReader(open(os.path.join(folder, "variables.csv"))):
            self.kind[(r["register"], r["variable"])] = r["stored_as"]
        self.years = {}
        for f in os.listdir(folder):
            m = re.fullmatch(r"([A-Z_]+)(\d{4})(\d{2})?\.csv", f)
            if m:
                self.years.setdefault(m.group(1), []).append(int(m.group(2)))
        for v in self.years.values():
            v.sort()
        self._cache = {}

    def registers(self):
        return sorted(self.years)

    def path(self, reg, year):
        if reg not in self.years:
            raise Missing(f"{reg}: register not in the sandbox")
        if reg == "DOD":
            year = self.years["DOD"][-1]   # one cumulative file
        if reg == "DODSAASG" and year < self.years[reg][-1]:
            year = self.years[reg][-1]     # one cumulative file too, up to 2022. For adapted code only: code
            # that opens DODSAASG2017 finds no such file here, and harness.py counts it as not found
        if reg in ("FTBARN", "IEPE"):
            year = self.years[reg][-1]     # one file each, and nothing in it changes over the years; the same holds for code that opens FTBARN2018
        if year not in self.years[reg]:
            raise Missing(f"{reg}{year}: no file for that year (files run {self.years[reg][0]} to {self.years[reg][-1]})")
        return os.path.join(self.folder, f"{reg}{year}{SUFFIX.get(reg, '')}.csv")

    def columns(self, reg, year):
        with open(self.path(reg, year)) as f:
            return f.readline().strip().split(",")

    def load(self, reg, year, cols=None):
        have = self.columns(reg, year)
        for c in cols or []:
            if c not in have:
                raise Missing(f"{reg}.{c}: variable not in the sandbox file for {year}")
        key = (reg, year, tuple(cols) if cols else None)
        if key not in self._cache:
            use = list(cols) if cols else have
            df = pd.read_csv(self.path(reg, year), usecols=use, dtype=str, keep_default_na=False)[use]
            for c in use:
                k = self.kind[(reg, c)]
                if k == "number":
                    df[c] = pd.to_numeric(df[c].where(df[c] != "", None))
                elif k == "date":
                    df[c] = pd.to_datetime(df[c].where(df[c] != "", None), format="%Y-%m-%d")
            self._cache[key] = df
        return self._cache[key].copy()

    def panel(self, reg, years=None, cols=None):
        if reg not in self.years:
            raise Missing(f"{reg}: register not in the sandbox")
        ys = [y for y in (years if years is not None else self.years[reg]) if y in self.years[reg]]
        if not ys:
            raise Missing(f"{reg}: no file in the years asked for (files run {self.years[reg][0]} to {self.years[reg][-1]})")
        return pd.concat([self.load(reg, y, cols).assign(YEAR=y) for y in ys], ignore_index=True)
