"""Where people work: the municipality of a new workplace, and the workplace of somebody who looks for a job.

Both follow one published table, the home-to-work table of the year (StatBank PEND100, employed people at the end of
November by municipality of residence and municipality of the workplace; sandbox/geography.json, key "commute", fetched
by sandbox/fetch_geography.py with the table's address and date). No number about Denmark is typed in here.

    workplace_kom()     a new workplace goes to the municipality that is furthest below its published share of jobs
                        (the column sums of the table), the way generate.open_workplaces() spreads workplaces over
                        industries, among the municipalities that still lack as many jobs as it has. The workplaces
                        of 100 or more are spread by themselves, by the same shares, so that each municipality has
                        large and small ones. A workplace of 100 or more has no fixed cap (it was 600). The steps
                        for a workplace that fits nowhere are in the function.
    Places              the open workplaces of a year by municipality, with their free places, kept up to date as
                        people leave and take jobs.
    choose_workplace()  somebody who looks for a job first draws the municipality of work from the row of the home
                        municipality in the table of the year, among the municipalities that have a free place, then
                        a workplace in that municipality by its free places (the weight the generator used over the
                        whole country before).
    keeps_job()         somebody who moves home to another municipality keeps the job with the chance the two rows
                        of the table give, and otherwise looks for one from the row of the new home (residual()).

How "times the free places" is read, and why. The row of the table already holds how many jobs each municipality has
for the people of this home (Copenhagen is large in every row near it), so the row is used as it is and the free places
only say whether a municipality can be drawn: its weight is the published count if it has a free place, and 0 if not.
Everybody who leaves a workplace before the end of November frees the place before anybody chooses (generate.jobs()),
so that a small municipality is not full by the accident of who is asked first.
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
    A move home knows the job only through the table: nobody moves because of a job, and whoever keeps a job after a
    move keeps it whatever the distance was before. Until the review of 23 December 2026 everybody kept the job at
    every move, and the share working outside the home municipality drifted far above the table (54.6% against 44.7%
    in 2023 at 100,000 people; a fifth of the employed residents of Bornholm worked off the island).
    Free places still push people out a little: see "commute" in the output of geo_extra.py.
    A job knows no distance beyond the published table, and an industry has no map: the industry of a workplace is
    drawn for the country.
    A second job (kind B in IDAN) is at any workplace in the country, as before.
    The municipality of work "outside Denmark" (code 950 of the table) and Christiansø (411) are left out.
    In a small sandbox the large workplaces do not all fit: with few jobs, few municipalities can hold a workplace
    of 100. Those that do not fit are not opened (workplace_kom(), step 5), and their jobs go to smaller workplaces:
    the share of jobs at workplaces of 100 or more is then below the published one (measured in GEO_RESULTS.md).

STYLISED (set by hand; for the README's list):
    LARGE_CAP = 1/3     a workplace of 100 or more that its own municipality's share of the large workplaces has no
                        room for goes only where it is at most a third of the municipality's published jobs (a
                        smaller workplace too, while a municipality with room for it is left: step a) ...
    LARGE_ALL = 1/2     ... and where the large workplaces together stay within half of them (workplace_kom(), steps
                        3 and 4). A large workplace that fits nowhere within the two is not opened.
    In generate.open_workplaces(): a workplace of 100 or more is opened when half a published average one is missing,
    and is not cut below half a published average one (the "half" is the choice; the average is ERHV3A's,
    calibration.json). In generate.jobs(): the workplaces have 2 places in 100 more than there are people with wages.
The generator's weight of 0.02 for a full workplace (version 0.3) is gone: a full workplace is not drawn. A workplace
gets one place more than it was opened with (add_place(); generate.jobs() counts how often) in two cases: a resident
draws the home municipality and it is full (choose_workplace()), or every place in the country is taken. No workplace has more main jobs at the end of November than places: generate.jobs()
stops the build if one has. All draws come from the random stream handed in (generate.RJ, the stream of jobs).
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


LARGE_CAP, LARGE_ALL = 1 / 3, 1 / 2   # STYLISED: see workplace_kom(), step 3


def workplace_kom(t, least, jobs_needed, by_kom, y, rng, large=None):
    """The municipality of a new workplace of t jobs, and the size it gets there (t, or fewer but at least `least`).

    by_kom: municipality -> jobs at the workplaces open now (their targets). jobs_needed: the jobs the year needs in all.

    A WORKPLACE OF FEWER THAN 100 (large is None). A municipality's room is its published share of the year's jobs less
    the jobs it has, whatever their size. In this order:
    a. Among the municipalities with room for t where t is at most LARGE_CAP of the municipality's published jobs:
       the one furthest below its published share of the jobs placed so far (a random number below one breaks ties,
       as for industries). The workplace keeps its size. (The limit is the one of step 3 below: without it a
       workplace of 50 is all the jobs of a municipality that should have 55.)
    b. Else the same among all municipalities with room for t.
    c. Else it keeps its size and goes to the municipality with the most room among those whose jobs in all cover t.
    d. t is more than all the jobs of the largest municipality (a very small sandbox): there, cut to its jobs.

    A WORKPLACE OF 100 OR MORE (large = (jobs at workplaces of 100 or more by municipality, the jobs the year needs in
    that size class)). The class is spread over the municipalities by itself: every municipality should have its
    published share of ALL jobs also of the jobs at large workplaces (the published table of jobs by size, ERHV3A, has
    no municipalities, so the same share is used for every size). A municipality's class room is that share of the
    class's jobs less the jobs it has at large workplaces. Before this rule one total per municipality was kept, the
    large workplaces were placed first and took all the room of the municipalities they went to: in 20 of 98
    municipalities one workplace then had more than half of the jobs (review of stage 2, 100,000 people).
    1. Among the municipalities with class room for t: the one furthest below its share of the class's jobs placed so
       far. The workplace keeps its size.
    2. Else the municipality with the most class room, and the workplace is cut to that room, if the room is at least
       `least` (the caller passes half the published average size of a workplace of 100 or more).
    3. Else (the class room that is left lies in municipalities too small for a large workplace) it keeps its size and
       goes to the municipality furthest below its share of the class's jobs, among those where it is at most
       LARGE_CAP of the municipality's published jobs and where the large workplaces together stay within LARGE_ALL
       of them. So the large workplaces that the small municipalities cannot hold are shared among the others by size.
       STYLISED: LARGE_CAP = 1/3 and LARGE_ALL = 1/2. No workplace placed here is near half of a municipality's
       jobs, and no municipality has more than half of its jobs at large workplaces because others have none.
    4. Else, among the municipalities where those two limits leave 100 jobs or more: as in 3, cut to what they leave.
    5. Else (None, 0): the workplace is not opened. The caller gives the jobs to the smaller size classes. In a small
       sandbox this is the usual end (at 10,000 people only the two or three largest municipalities can hold a
       workplace of 100 within the limits), and the share of jobs at large workplaces is then below the published one.
    The caller adds the workplace's jobs to by_kom (and to the class's count)."""
    share = job_share(y)
    placed = sum(by_kom.values())
    final = max(jobs_needed, placed + t)
    if large is not None:
        have, quota = large
        cplaced = sum(have.values())
        cfinal = max(quota, cplaced + t)
        croom = {k: share[k] * cfinal - have.get(k, 0) for k in KOMS}
        below = lambda k: share[k] * (cplaced + t) - have.get(k, 0) + rng.random()
        fits = [k for k in KOMS if croom[k] >= t]
        if fits:
            return max(fits, key=below), t
        kom = max(KOMS, key=lambda k: croom[k] + rng.random())
        if croom[kom] >= least:
            return kom, int(croom[kom])
        cap = {k: min(LARGE_CAP * share[k] * final, LARGE_ALL * share[k] * final - have.get(k, 0)) for k in KOMS}
        fits = [k for k in KOMS if cap[k] >= t]
        if fits:
            return max(fits, key=below), t
        fits = [k for k in KOMS if cap[k] >= 100]
        if fits:
            kom = max(fits, key=below)
            return kom, int(cap[kom])
        return None, 0
    room = {k: share[k] * final - by_kom.get(k, 0) for k in KOMS}
    fits = [k for k in KOMS if room[k] >= t]
    fits = [k for k in fits if t <= LARGE_CAP * share[k] * final] or fits
    if fits:
        return max(fits, key=lambda k: share[k] * (placed + t) - by_kom.get(k, 0) + rng.random()), t
    fits = [k for k in KOMS if share[k] * final >= t]
    if fits:
        return max(fits, key=lambda k: room[k] + rng.random()), t
    kom = max(KOMS, key=lambda k: share[k])
    return kom, max(1, int(share[kom] * final))


def free(w):
    """The free places of a workplace."""
    return max(w.target - w.staff, 0)


class Places:
    """The open workplaces of the year by municipality, and the free places of each municipality. staff must be counted
    (the people who may stay) before this is made; leave() and take() keep the count as people go and come."""
    __slots__ = ("by", "room", "open", "added")

    def __init__(s, workplaces):
        s.by, s.room, s.open, s.added = {}, {}, set(), 0   # added: the places add_place() made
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


_PROB = {}


def row_share(y, home):
    """Municipality of work -> its share of the published row of the home municipality in the table of the year."""
    key = (table_year(y), home)
    if key not in _PROB:
        koms, counts = ROW[key[0]][home]
        tot = sum(counts)
        _PROB[key] = {k: n / tot for k, n in zip(koms, counts)}
    return _PROB[key]


def keeps_job(was, now, work, y, rng):
    """Somebody with a job in municipality `work` moves home from municipality `was` to `now`: do they keep the job?

    They keep it with the chance min(1, b / a), where a is the share of the employed residents of the old home who work
    in `work` in the published table of the year and b the same share for the new home. Somebody who does not keep it
    looks for a job from the row of the new home, among the municipalities where that row has a larger share than the
    old one, by the difference (residual()). Taken together the two steps turn a workplace drawn from the row of the old
    home into one drawn from the row of the new home while as many people as possible keep their job: someone who moves
    from Frederiksberg to Copenhagen and works in Copenhagen keeps the job, someone who moves from Bornholm to Aarhus
    and works on Bornholm nearly never does. No number is set by hand."""
    a, b = row_share(y, was).get(work, 0.0), row_share(y, now).get(work, 0.0)
    if a <= 0:
        return b > 0
    return rng.random() < b / a


def residual(was, now, y):
    """The row for a mover who did not keep the job: the municipalities where the row of the new home has a larger
    share than the row of the old home, with the difference as weight. Empty if the two rows are the same."""
    a, b = row_share(y, was), row_share(y, now)
    pairs = [(k, v - a.get(k, 0.0)) for k, v in b.items() if v > a.get(k, 0.0)]
    return [k for k, _ in pairs], [v for _, v in pairs]


def add_place(places, w):
    """Workplace w gets one place more than it was opened with, if it has none free (used only when every place in the
    country is taken: see generate.jobs())."""
    if free(w) == 0:
        w.target = w.staff + 1
        places.room[w.kom] += 1
        places.added += 1


def choose_workplace(places, home, old, y, rng, row=None):
    """A workplace for somebody who lives in municipality home and looks for a job in year y; never the one they left (old).

    First the municipality of work, from the published row of home (or, for somebody who moved home and did not keep
    the job, first from the row handed in: residual()). The draw is made from the row as it is. Then:
      - home is drawn: a workplace there by its free places. HOME IS NEVER FULL FOR A RESIDENT: if every place there
        is taken, a workplace there (drawn by its size) gets one place more;
      - another municipality is drawn and it has a free place: a workplace there by its free places;
      - another municipality is drawn and it is full: the draw is made again among the OTHER municipalities of the row
        that have a free place (never home: somebody whom the table sends out stays out).
    Why home is treated apart: when a full home municipality is left out of the draw, everybody who would have worked
    at home works outside, and stays there for as long as the job lasts; no draw brings them back. Measured at 30,000
    people with the earlier rule (the row among the municipalities with a free place, home like any other): new jobs
    of people who had not moved were 48.5% outside the home municipality in 2023 where their rows give 44.4%, and 12
    of the 85 employed residents of Bornholm worked off the island (the table: 6.4%).
    If no municipality of the row can be drawn (the last job seekers of the first year, when nearly every place is
    taken), the municipality is drawn by free places over the country. A workplace is never given more people than it
    has places: if no workplace but the one just left has a free place, None is returned and the caller decides."""
    if old is not None and id(old) not in places.open:   # a workplace that closed is not among the places
        old = None
    out = old.kom if old is not None else None
    cut = free(old) if old is not None else 0
    room = places.room
    left = lambda k: room.get(k, 0) - (cut if k == out else 0)
    at_home = any(w is not old for w in places.by.get(home, ()))
    k = None
    for koms, counts in ([row] if row is not None and row[0] else []) + [ROW[table_year(y)][home]]:
        k = rng.choices(koms, weights=counts)[0]
        if (k == home and at_home) or left(k) >= 1:
            break
        wts = [n if k2 != home and left(k2) >= 1 else 0 for k2, n in zip(koms, counts)]
        if any(wts):
            k = rng.choices(koms, weights=wts)[0]
            break
        k = None
    if k is None:
        koms = list(room)
        wts = [left(k2) for k2 in koms]
        if not any(wts):
            return None
        k = rng.choices(koms, weights=wts)[0]
    ws = places.by[k]
    if left(k) < 1:   # home, and full: one of its workplaces takes one more
        w = rng.choices(ws, weights=[0 if w is old else w.target for w in ws])[0]
        add_place(places, w)
        return w
    return rng.choices(ws, weights=[0 if w is old else free(w) for w in ws])[0]


def any_workplace(places, home, old, y, rng):
    """A workplace by the published row of home and by size, full or not: for the caller that got None above."""
    koms, counts = ROW[table_year(y)][home]
    wts = [n if any(w is not old for w in places.by.get(k, ())) else 0 for k, n in zip(koms, counts)]
    if not any(wts):
        koms = [k for k in places.by if any(w is not old for w in places.by[k])]
        wts = [1] * len(koms)
    ws = places.by[rng.choices(koms, weights=wts)[0]]
    return rng.choices(ws, weights=[0 if w is old else w.target for w in ws])[0]
