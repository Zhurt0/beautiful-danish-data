"""What the fetch scripts of the new registers do with a figure that StatBank does not publish.

StatBank writes ".." for a figure that is secret (few firms or people, or one of them could be worked out) or too uncertain. It is not 0. Where the total of the row is published, what the published figures leave of it is
shared out over the secret ones; the sum is then right, and only the division among the secret ones is a guess (STYLISED: by the weights given, else in equal parts). Where the total is secret too, the fetch script has a rule of its own, or leaves the figure out and says so.

Tested by check_sources.py."""


def split(whole, weights):
    """Whole numbers in proportion to the weights that add up to the number (largest remainders)."""
    s = sum(weights)
    raw = [whole * w / s for w in weights] if s else [whole / len(weights)] * len(weights)
    out = [int(x) for x in raw]
    for i in sorted(range(len(raw)), key=lambda i: (out[i] - raw[i], i))[:whole - sum(out)]:
        out[i] += 1
    return out


def fill(row, total, weights=None):
    """The row with its secret figures (None) in whole numbers, so that it adds up to the published total. StatBank leaves out or writes 0 where there is nobody, so a secret figure is at least 1, as long as the total allows it."""
    gone = [i for i, x in enumerate(row) if x is None]
    if not gone:
        return row
    assert total is not None, "the total is secret too"
    left = max(0, round(total - sum(x for x in row if x is not None)))
    out, one = list(row), int(left >= len(gone))
    for i, n in zip(gone, split(left - one * len(gone), [weights[i] for i in gone] if weights else [1] * len(gone))):
        out[i] = n + one
    return out


def between(row, people):
    """For each secret figure of a row by age: the rate per person half way between the nearest published ages on both sides, times the people of the age. A weight for fill()."""
    known = [i for i, x in enumerate(row) if x is not None and people[i]]
    out = [0.0] * len(row)
    for i, x in enumerate(row):
        if x is None:
            near = [max((k for k in known if k < i), default=None), min((k for k in known if k > i), default=None)]
            rates = [row[k] / people[k] for k in near if k is not None]
            out[i] = people[i] * (sum(rates) / len(rates) if rates else 1.0)
    return out
