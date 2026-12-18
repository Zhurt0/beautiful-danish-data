"""Download Statistics Denmark's public lists of research registers and their variables.

Source: https://www.dst.dk/extranet/forskningvariabellister/Oversigt%20over%20registre.html (the overview) and one page
per register. The pages list, for every variable, its label and the datasets it is in. Nothing here is microdata.
The result is sandbox/dst_variables.json: register -> title, kind, first and last year, variables [name, label, first, last].
Run: python3 sandbox/fetch_dst_variables.py"""
import datetime, html, json, os, re, ssl, sys, time, urllib.parse, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = "https://www.dst.dk/extranet/forskningvariabellister/Oversigt%20over%20registre.html"
CA = os.environ.get("SSL_CERT_FILE") or ("/root/.ccr/ca-bundle.crt" if os.path.exists("/root/.ccr/ca-bundle.crt") else None)
CTX = ssl.create_default_context(cafile=CA)


def get(url):
    url = urllib.parse.quote(url.encode("latin-1"), safe=":/%()")
    for wait in (0, 3, 10):
        time.sleep(wait)
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=60, context=CTX).read().decode("latin-1")
        except Exception as ex:
            err = ex
    raise err


def cells(row):
    return [re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", c))).strip() for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", row, re.S)]


def main():
    out_path = os.path.join(HERE, "dst_variables.json")
    done = json.load(open(out_path))["registers"] if os.path.exists(out_path) and "--fresh" not in sys.argv else {}
    regs = []
    for row in re.findall(r"<tr>(.*?)</tr>", get(BASE), re.S):
        m = re.search(r'<a[^>]+href="(https://www\.dst\.dk/extranet/ForskningVariabellister/[^"/]+\.html)"[^>]*>([^<]+)</a>', row)
        if m:
            c = cells(row)
            regs.append((m.group(2).strip(), html.unescape(m.group(1)), c[3], c[4], c[6], c[8]))
    for k, (reg, url, title, kind, first, last) in enumerate(regs):
        if reg in done:
            continue
        try:
            page = get(url)
        except Exception as ex:
            print("failed", reg, ex, flush=True)
            continue
        vs = []
        for row in re.findall(r"<tr[^>]*>(.*?)</tr>", page, re.S):
            c = cells(row)
            if len(c) >= 4 and c[0] and c[0] != "Variabel" and re.fullmatch(r"[A-Za-z0-9_ÆØÅæøå]+", c[0]):
                per = [x for x in c[4:] if re.fullmatch(r"\d{4,6}", x)]
                vs.append([c[0], c[3], per[0] if per else "", per[-1] if per else ""])
        done[reg] = {"title": title, "kind": kind, "first": first, "last": last, "variables": vs}
        if k % 25 == 0:
            print(k, reg, len(vs), flush=True)
            json.dump({"retrieved": datetime.date.today().isoformat(), "source": BASE, "registers": done}, open(out_path, "w"), ensure_ascii=False, separators=(",", ":"))
        time.sleep(0.15)
    json.dump({"retrieved": datetime.date.today().isoformat(), "source": BASE, "registers": done}, open(out_path, "w"), ensure_ascii=False, separators=(",", ":"))
    print("registers:", len(done), "| variables:", sum(len(r["variables"]) for r in done.values()), "| size", os.path.getsize(out_path) // 1024, "KB")


if __name__ == "__main__":
    main()
