"""The dot map of Denmark on the Datamark page (datamark/index.html): data/denmark-map.json.

A picture, not data. The outline of Denmark is filled with small dots that keep an even distance from each other, and
each dot gets one of four shades of blue and one of three sizes. The page draws the dots and puts five red markers on
top (Aalborg, Aarhus, Esbjerg, Odense, Copenhagen).

THE OUTLINE is the only thing here that comes from a source: the feature with ADMIN == "Denmark" of Natural Earth's
1:10m "Admin 0 - Countries" (ne_10m_admin_0_countries.geojson, 15 polygons, 2,180 points), which is in the public
domain (naturalearthdata.com/about/terms-of-use). The file is not kept in this repository; it was fetched on
24 December 2026 from
https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_10m_admin_0_countries.geojson
The file carries no version number, so none is written to the JSON. The five city positions are the cities' ordinary
coordinates (latitude, longitude), typed in below and laid flat like the outline.

EVERYTHING ABOUT THE DOTS IS STYLISED (set by hand): where they are, how far apart, how many, their shade and their
size. A dot is not a person, a household, a town or any other place, and the darker and paler patches follow no
statistic: the shade is a sum of a few long waves with random directions and phases plus noise per dot, the recipe
one would use for a pattern on wrapping paper. Nothing of generate.py or of any register is read.

How the picture is made:
  1. Longitude and latitude are laid flat with x = (lon - lon0) * cos(56.2 degrees), y = lat1 - lat, and scaled so that
     the frame is WIDTH units wide with MARGIN units free on every side; the height follows.
  2. Every polygon first gets one dot at its centre, so that no island disappears. From these the land is filled by
     Poisson-disc sampling (Bridson's algorithm): a new dot is tried at one to two times SPACING from an existing one
     and kept if it is on land, at least INSET from the coast (which keeps the sounds, belts and fjords open) and at
     least SPACING from every other dot. Positions are rounded to whole frame units.
  3. Shade 0 (darkest) to 3 (palest) is the rank of the dot in the wave pattern plus its own noise, cut at the shares
     in SHADE_SHARE. Size 0 (smallest) to 2 is chance, cut at the shares in SIZE_SHARE, with a pull of SIZE_PULL
     towards larger for darker dots, so that the pale patches fade.

The JSON: {"about", "source", "width", "height", "dots": [[x, y, shade, size], ...], "cities": {name: [x, y]}}, x to the
right and y downwards from the top left corner of the frame. One seed, random.Random(20261224), and the dots are written
sorted from top to bottom and left to right, so two runs give the same bytes. Standard library only.

Run: python3 sandbox/denmark_map.py <ne_10m_admin_0_countries.geojson> [<output json>]     (default: data/denmark-map.json)
"""
import json, math, os, random, sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), "data", "denmark-map.json")

SOURCE = {"name": "Natural Earth 1:10m Admin 0 \u2013 Countries", "licence": "public domain",
          "address": "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_10m_admin_0_countries.geojson",
          "retrieved": "2026-12-24"}
ABOUT = ("Decoration: the outline of Denmark filled with evenly spaced dots; the positions, shades and sizes of the "
         "dots are a random pattern set by hand and stand for no people, places or statistics.")

# latitude N, longitude E. Copenhagen's point is in the harbour between Zealand and Amager: in this outline it lies less
# than one frame unit off the coast of Zealand, which is where the marker belongs.
CITIES = (("Aalborg", 57.048, 9.919), ("Aarhus", 56.157, 10.211), ("Esbjerg", 55.476, 8.459),
          ("Odense", 55.396, 10.388), ("Copenhagen", 55.676, 12.568))

# STYLISED, all of it
SEED = 20261224
WIDTH = 2000                # frame units
MARGIN = 60                 # 3% of the width, free on every side
MID_LATITUDE = 56.2         # degrees; the cosine of it squeezes the longitudes
SPACING = 10.6              # least distance between two dots, frame units
INSET = 2.0                 # least distance of a dot from the coast, frame units (the centre dots of step 2 are exempt)
TRIES = 30                  # Bridson's k: tries around a dot before it is given up
CENTRE_TRIES = 400          # the same around a centre dot, so that a small island gets the few dots it has room for
WAVES = (900, 700, 520, 400, 300, 240)       # wavelengths of the shade pattern, frame units
WAVE_POWER = 0.75           # a wave's weight is its wavelength to this power: long waves make the patches
WARP = 70                   # the waves are bent by this many frame units, so that no patch is a straight band
DOT_NOISE = 0.8             # per-dot noise, in standard deviations of the pattern
SHADE_SHARE = (0.10, 0.40, 0.33, 0.17)       # darkest .. palest
SIZE_SHARE = (0.25, 0.50, 0.25)              # small, medium, large
SIZE_PULL = 0.25            # how much darker dots tend to be larger (0: not at all); the rest of a dot's size is chance


def outline(path):
    """The polygons of Denmark, each a list of rings of (lon, lat); the first ring is the coast, the others are holes."""
    with open(path, encoding="utf-8") as f:
        world = json.load(f)
    found = [ft for ft in world["features"] if ft["properties"].get("ADMIN") == "Denmark"]
    if len(found) != 1:
        sys.exit("expected one feature with ADMIN == 'Denmark', found %d" % len(found))
    g = found[0]["geometry"]
    polygons = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
    return [[[(float(c[0]), float(c[1])) for c in ring] for ring in poly] for poly in polygons]


class Frame:
    """The flat frame: WIDTH wide, MARGIN free around the outline."""

    def __init__(self, polygons):
        lons = [c[0] for poly in polygons for ring in poly for c in ring]
        lats = [c[1] for poly in polygons for ring in poly for c in ring]
        self.lon0, self.lat1 = min(lons), max(lats)
        self.k = math.cos(math.radians(MID_LATITUDE))
        self.scale = (WIDTH - 2 * MARGIN) / ((max(lons) - self.lon0) * self.k)
        self.height = int(round(2 * MARGIN + (self.lat1 - min(lats)) * self.scale))

    def xy(self, lon, lat):
        return MARGIN + (lon - self.lon0) * self.k * self.scale, MARGIN + (self.lat1 - lat) * self.scale


class Land:
    """Is a point on land, and how far is it from the coast? Rings in frame units; even-odd rule, so holes are water."""
    BAND = 6.0      # height of the horizontal bands the edges are filed under (point in polygon)
    CELL = 16.0     # side of the squares the edges are filed under (distance to the coast)

    def __init__(self, rings):
        self.bands, self.cells = {}, {}
        for ring in rings:
            n = len(ring)
            for i in range(n):
                (x1, y1), (x2, y2) = ring[i], ring[(i + 1) % n]
                if (x1, y1) == (x2, y2):
                    continue
                e = (x1, y1, x2, y2)
                for b in range(int(min(y1, y2) // self.BAND), int(max(y1, y2) // self.BAND) + 1):
                    self.bands.setdefault(b, []).append(e)
                for cx in range(int(min(x1, x2) // self.CELL), int(max(x1, x2) // self.CELL) + 1):
                    for cy in range(int(min(y1, y2) // self.CELL), int(max(y1, y2) // self.CELL) + 1):
                        self.cells.setdefault((cx, cy), []).append(e)

    def inside(self, x, y):
        odd = False
        for x1, y1, x2, y2 in self.bands.get(int(y // self.BAND), ()):
            if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
                odd = not odd
        return odd

    def near_coast(self, x, y, d):
        """True if the coast is closer than d (d must not be larger than CELL)."""
        cx, cy, dd = int(x // self.CELL), int(y // self.CELL), d * d
        for i in (cx - 1, cx, cx + 1):
            for j in (cy - 1, cy, cy + 1):
                for x1, y1, x2, y2 in self.cells.get((i, j), ()):
                    ex, ey = x2 - x1, y2 - y1
                    t = ((x - x1) * ex + (y - y1) * ey) / (ex * ex + ey * ey)
                    t = 0.0 if t < 0 else 1.0 if t > 1 else t
                    px, py = x1 + t * ex - x, y1 + t * ey - y
                    if px * px + py * py < dd:
                        return True
        return False


def area_and_centre(ring):
    """Area and centroid of a ring (shoelace)."""
    a = cx = cy = 0.0
    n = len(ring)
    for i in range(n):
        (x1, y1), (x2, y2) = ring[i], ring[(i + 1) % n]
        w = x1 * y2 - x2 * y1
        a += w
        cx += (x1 + x2) * w
        cy += (y1 + y2) * w
    if a == 0:
        return 0.0, (sum(p[0] for p in ring) / n, sum(p[1] for p in ring) / n)
    return abs(a) / 2, (cx / (3 * a), cy / (3 * a))


def centre_dot(poly):
    """A point inside a polygon: its centroid, or, if that is in the water (a bent island, a hole), the middle of the
    longest stretch of land on the centroid's latitude."""
    one = Land(poly)
    a, (cx, cy) = area_and_centre(poly[0])
    if one.inside(cx, cy):
        return a, (cx, cy)
    xs = []
    for ring in poly:
        n = len(ring)
        for i in range(n):
            (x1, y1), (x2, y2) = ring[i], ring[(i + 1) % n]
            if (y1 > cy) != (y2 > cy):
                xs.append(x1 + (cy - y1) * (x2 - x1) / (y2 - y1))
    xs.sort()
    spans = [(xs[i + 1] - xs[i], xs[i]) for i in range(0, len(xs) - 1, 2)]
    w, x0 = max(spans)
    return a, (x0 + w / 2, cy)


def fill(polygons, land, width, height, rng):
    """Poisson-disc dots on the land (Bridson). Returns a list of (x, y), not rounded."""
    cell = SPACING / math.sqrt(2)
    grid = {}
    dots = []

    def put(x, y):
        grid.setdefault((int(x // cell), int(y // cell)), []).append((x, y))
        dots.append((x, y))

    def free(x, y):
        gx, gy, dd = int(x // cell), int(y // cell), SPACING * SPACING
        for i in range(gx - 2, gx + 3):
            for j in range(gy - 2, gy + 3):
                for px, py in grid.get((i, j), ()):
                    if (px - x) ** 2 + (py - y) ** 2 < dd:
                        return False
        return True

    for _, (x, y) in sorted(centre_dot(p) for p in polygons):       # smallest island first
        put(x, y)
    centres = set(dots)
    active = list(dots)
    while active:
        i = rng.randrange(len(active))
        ax, ay = active[i]
        for _ in range(CENTRE_TRIES if (ax, ay) in centres else TRIES):
            angle, reach = rng.random() * 2 * math.pi, SPACING * (1 + rng.random())
            x, y = ax + reach * math.cos(angle), ay + reach * math.sin(angle)
            if 0 <= x < width and 0 <= y < height and land.inside(x, y) and not land.near_coast(x, y, INSET) and free(x, y):
                put(x, y)
                active.append((x, y))
                break
        else:
            active[i] = active[-1]
            active.pop()
    return dots


def pattern(rng):
    """The shade pattern: a function of (x, y), a sum of long waves in random directions, bent a little."""
    waves = []
    for length in WAVES:
        angle, phase = rng.random() * 2 * math.pi, rng.random() * 2 * math.pi
        k = 2 * math.pi / length
        waves.append((length ** WAVE_POWER, k * math.cos(angle), k * math.sin(angle), phase))
    bend = [(2 * math.pi / rng.uniform(500, 900), rng.random() * 2 * math.pi) for _ in range(2)]

    def value(x, y):
        u = x + WARP * math.sin(bend[0][0] * y + bend[0][1])
        v = y + WARP * math.sin(bend[1][0] * x + bend[1][1])
        return sum(a * math.sin(kx * u + ky * v + ph) for a, kx, ky, ph in waves)
    return value


def classes(values, shares):
    """Class 0, 1, ... for every value by its rank: the lowest values get class 0, in the given shares."""
    order = sorted(range(len(values)), key=lambda i: (values[i], i))
    out = [0] * len(values)
    cuts, total = [], 0.0
    for s in shares[:-1]:
        total += s
        cuts.append(int(round(total * len(values))))
    for rank, i in enumerate(order):
        out[i] = sum(rank >= c for c in cuts)
    return out


def build(path):
    polygons = outline(path)
    frame = Frame(polygons)
    flat = [[[frame.xy(lon, lat) for lon, lat in ring] for ring in poly] for poly in polygons]
    land = Land([ring for poly in flat for ring in poly])
    rng = random.Random(SEED)

    value = pattern(rng)        # drawn before the dots, so that the patches stay where they are when SPACING is changed
    raw = fill(flat, land, WIDTH, frame.height, rng)
    places = sorted({(int(round(x)), int(round(y))) for x, y in raw}, key=lambda p: (p[1], p[0]))

    field = [value(x, y) for x, y in places]
    mean = sum(field) / len(field)
    sd = math.sqrt(sum((f - mean) ** 2 for f in field) / len(field))
    dark = [(f - mean) / sd + rng.gauss(0, DOT_NOISE) for f in field]       # low is dark
    shade = classes(dark, SHADE_SHARE)
    size = classes([rng.random() - SIZE_PULL * d for d in dark], SIZE_SHARE)

    cities = {}
    for name, lat, lon in CITIES:
        x, y = frame.xy(lon, lat)
        cities[name] = [int(round(x)), int(round(y))]
    return {"about": ABOUT, "source": SOURCE, "width": WIDTH, "height": frame.height,
            "dots": [[x, y, s, r] for (x, y), s, r in zip(places, shade, size)], "cities": cities}, land, len(polygons)


def main():
    if len(sys.argv) not in (2, 3):
        sys.exit(__doc__.strip().splitlines()[-1])
    out = sys.argv[2] if len(sys.argv) == 3 else OUT
    doc, land, n_polygons = build(sys.argv[1])
    text = json.dumps(doc, ensure_ascii=True, separators=(",", ":")) + "\n"
    with open(out, "w", encoding="ascii", newline="\n") as f:
        f.write(text)
    dots = doc["dots"]
    print("%s: %d dots on %d polygons, frame %d x %d, %.1f KB" % (out, len(dots), n_polygons, doc["width"], doc["height"], len(text) / 1024))
    print("shades", [sum(d[2] == s for d in dots) for s in range(4)], "sizes", [sum(d[3] == r for d in dots) for r in range(3)])
    for name, (x, y) in doc["cities"].items():
        nearest = min(math.hypot(d[0] - x, d[1] - y) for d in dots)
        print("  %-10s %4d %4d  %s, nearest dot %.1f units away" % (name, x, y, "on land" if land.inside(x, y) else "in the water", nearest))


if __name__ == "__main__":
    main()
