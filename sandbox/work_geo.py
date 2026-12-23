"""Where people work: the municipality of a new workplace, and the workplace of somebody who looks for a job.

Both follow one published table, the home-to-work table of the year (StatBank PEND100, employed people at the end of
November by municipality of residence and municipality of the workplace; sandbox/geography.json, key "commute", fetched
by sandbox/fetch_geography.py with the table's address and date). No number about Denmark is typed in here.

    workplace_kom()     a new workplace goes to the municipality that is furthest below its published share of jobs
                        (the column sums of the table), the way generate.open_workplaces() spreads workplaces over
                        industries, among the municipalities that still lack as many jobs as it has. A workplace of
                        100 or more has no fixed cap (it was 600): it is as large as the published average size asks
                        for and is cut only to the jobs its municipality still lacks. The steps for a workplace that
                        fits nowhere are in the function.
    Places              the open workplaces of a year by municipality, with their free places, kept up to date as
                        people leave and take jobs.
    choose_workplace()  somebody who looks for a job first draws the municipality of work from the row of the home
                        municipality in the table of the year, among the municipalities that have a free place, then
                        a workplace in that municipality by its free places (the weight the generator used over the
                        whole country before).

How "times the free places" is read, and why. The row of the table already holds how many jobs each municipality has
for the people of this home (Copenhagen is large in every row near it), so the row is used as it is and the free places
only say whether a municipality can be drawn: its weight is the published count if it has a free place, and 0 if not.
Everybody who leaves a workplace in the year frees the place before anybody chooses (generate.jobs()), so that a small
municipality is not full by the accident of who is asked first.
Other readings were measured at 30,000 people with the old geography of where people live, on the people who had not
moved home since their job began (runs/scratch_scale/g2/quick_*.log; published: 39.1% work outside the home
municipality in 2008, 43.1% in 2016):
    the count times the number of free places: 47.5% in 2008. It counts the size of a municipality twice.
    the count times the share of the places that is free: 39 to 40% in 2008, 46 to 47% in 2016 on four seeds. The few
        free places of a small municipality go up and down from draw to draw, and that pushes people out more often
        than it keeps them.
    the row as it is, full or not: 39.4% and 42.9%, the closest, but 400 to 800 people a year go to a full workplace
        and the correlation of jobs by municipality falls (0.986 in 2016).
    this file: 41.2% in 2008 and 46.0% in 2016. What is above the table is the people who live where the row sends
        more people to work than the municipality has places: 2 to 3 in 100 jobs with the old geography.

The cost is linear: a draw looks at the municipalities of one row (98 at most) and at the workplaces of one
municipality, not at every workplace in the country.

What this does not do, and is said in the README:
    People keep their job when they move home. Only somebody who looks for a job (a first job, a change of workplace,
    a workplace that closed) draws from the table, from the row of where they live then. So the share who work outside
    the home municipality drifts up over the years with the moves.
    A job knows no distance beyond the published table, and an industry has no map: the industry of a workplace is
    drawn for the country.
    A second job (kind B in IDAN) is at any workplace in the country, as before.
    The municipality of work "outside Denmark" (code 950 of the table) and Christiansø (411) are left out.
    In a small sandbox the large workplaces do not all fit: with few jobs, few municipalities have 100 left to place.

STYLISED (set by hand; for the README's list): nothing in this file. One choice sits at the call in
generate.open_workplaces(): a workplace of 100 or more is opened when half a published average one is missing, and is
not cut below half a published average one (the "half" is the choice; the average is ERHV3A's, calibration.json).
The generator's weight of 0.02 for a full workplace (version 0.3) is gone: a full workplace is not drawn, so no
workplace has more people than places. All draws come from the random stream handed in (generate.RJ, the stream of jobs).
"""
import json, os

HERE = os.path.dirname(os.path.abspath(__file__))

_G = json.load(open(os.path.join(HERE, "geography.json"), encoding="utf-8"))
KOMS = [k for k in _G["codes"] if k != _G["christianso"]]          # the 98 municipalities
_YEARS = sorted(int(y) for y in _G["commute"])
ROW = {}     # year -> home municipality -> (municipalities of work with at least one commuter, their published counts)
SHARE = {}   # year -> municipality of work -> its share of the jobs placed in the 98 municipalities
for _y in _YEARS:
    _t = _G["commute"][str(_y)]
    _wi = [(_G["work_codes"].index(k), k) for k in KOMS]
    ROW[_y] = {}
    for _h in KOMS:
        _r = _t[_G["codes"].index(_h)]
        _pairs = [(k, _r[i]) for i, k in _wi if _r[i] > 0]
        ROW[_y][_h] = ([k for k, _ in _pairs], [n for _, n in _pairs])
    _col = {k: sum(_r[i] for _r in _t) for i, k in _wi}             # everyone who works there, wherever they live
    _all = sum(_col.values())
    SHARE[_y] = {k: _col[k] / _all for k in KOMS}
del _G, _t, _wi, _r, _pairs, _col, _all, _y, _h


def table_year(y):
    """The year of the table used for year y: the same year, or the nearest one the table has."""
    return min(max(y, _YEARS[0]), _YEARS[-1])


def job_share(y):
    """Municipality -> its published share of the jobs in the year."""
    return SHARE[table_year(y)]


def workplace_kom(t, least, jobs_needed, by_kom, y, rng):
    """The municipality of a new workplace of t jobs, and the size it gets there (t, or fewer but at least `least`).

    by_kom: municipality -> jobs at the workplaces open now (their targets). jobs_needed: the jobs the year needs in all.
    A municipality's room is its published share of the year's jobs less the jobs it has. In this order:
    1. Among the municipalities with room for t: the one furthest below its published share of the jobs placed so far
       (a random number below one breaks ties, as for industries). The workplace keeps its size.
    2. No municipality has room for t: the one with the most room, and the workplace is cut to that room, if the room
       is at least `least`. (The caller passes half the published average size of a workplace of 100 or more, and t
       itself for the smaller classes, which are never cut.)
    3. Else the workplace keeps its size and goes to the municipality with the most room among those whose jobs in all
       cover t: it is above its share until others have caught up. After the first year this is the usual case for a
       workplace of 100 or more, because the jobs a year lacks are spread over many municipalities.
    4. t is more than all the jobs of the largest municipality (a very small sandbox): there, cut to its jobs.
    The caller adds the workplace's jobs to by_kom."""
    share = job_share(y)
    placed = sum(by_kom.values())
    final = max(jobs_needed, placed + t)
    room = {k: share[k] * final - by_kom.get(k, 0) for k in KOMS}
    fits = [k for k in KOMS if room[k] >= t]
    if fits:
        return max(fits, key=lambda k: share[k] * (placed + t) - by_kom.get(k, 0) + rng.random()), t
    most = lambda ks: max(ks, key=lambda k: room[k] + rng.random())
    kom = most(KOMS)
    if room[kom] >= least:
        return kom, int(room[kom])
    fits = [k for k in KOMS if share[k] * final >= t]
    if fits:
        return most(fits), t
    kom = max(KOMS, key=lambda k: share[k])
    return kom, max(1, int(share[kom] * final))


def free(w):
    """The free places of a workplace."""
    return max(w.target - w.staff, 0)


class Places:
    """The open workplaces of the year by municipality, and the free places of each municipality. staff must be counted
    (the people who may stay) before this is made; leave() and take() keep the count as people go and come."""
    __slots__ = ("by", "room", "open")

    def __init__(s, workplaces):
        s.by, s.room, s.open = {}, {}, set()
        for w in workplaces:
            s.open.add(id(w))
            s.by.setdefault(w.kom, []).append(w)
            s.room[w.kom] = s.room.get(w.kom, 0) + free(w)

    def leave(s, w):
        """Somebody leaves workplace w."""
        before = free(w)
        w.staff -= 1
        s.room[w.kom] += free(w) - before

    def take(s, w):
        """Somebody starts at workplace w."""
        before = free(w)
        w.staff += 1
        s.room[w.kom] += free(w) - before


def choose_workplace(places, home, old, y, rng):
    """A workplace for somebody who lives in municipality home and looks for a job in year y; never the one they left (old).

    First the municipality of work: the published row of home, among the municipalities that have a free place. If none
    of them has one (the last job seekers of the first year, when nearly every place is taken), the municipality is drawn
    by free places over the country. Then a workplace there by its free places. A workplace is never given more people
    than it has places. There are more places than people with wages (generate.jobs() opens 2 in 100 more), so a free
    place exists; if the only one were at the workplace just left, the row is used as it is and the workplace is drawn
    by its size (a guard)."""
    koms, counts = ROW[table_year(y)][home]
    if old is not None and id(old) not in places.open:   # a workplace that closed is not among the places
        old = None
    out = old.kom if old is not None else None
    cut = free(old) if old is not None else 0
    room = places.room
    left = lambda k: room.get(k, 0) - (cut if k == out else 0)
    wts = [n if left(k) >= 1 else 0 for k, n in zip(koms, counts)]
    if not any(wts):
        koms = list(room)
        wts = [left(k) for k in koms]
    if any(wts):
        ws = places.by[rng.choices(koms, weights=wts)[0]]
        return rng.choices(ws, weights=[0 if w is old else free(w) for w in ws])[0]
    koms, counts = ROW[table_year(y)][home]
    wts = [n if any(w is not old for w in places.by.get(k, ())) else 0 for k, n in zip(koms, counts)]
    ws = places.by[rng.choices(koms, weights=wts)[0]]
    return rng.choices(ws, weights=[0 if w is old else w.target for w in ws])[0]
