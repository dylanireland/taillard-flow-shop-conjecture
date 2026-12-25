#!/usr/bin/env python3
"""Second program for the paper "How many machines does Taillard's flow shop conjecture allow?"

It shares no code with verify.py. Python 3.8 or later, no packages, about a minute. The last line is CONFIRMED, or
the program stops with an error. The proofs in the paper do not use it.

  A. Lemma 3.1 for all instances of some small sizes and for all orders with makespan LB.
  B. The 120 test instances again, with the two jobs of Lemma 3.1 scheduled step by step.
  C. The probabilities in Table 3, from a formula with binomial coefficients and another way of summing.
  D. Lemmas 2.1 and 5.2: exact distributions of the sums, and each inequality that the proofs use.
  E. The idea behind Lemma 5.3 in the smallest case, times 1 and 2: exact numbers of pairs of jobs.
  F. Lemma 4.1 on random instances with 2 machines and 400,000 jobs: an order with makespan LB is built.
  G. Tables 1 and 2 from other random instances.
"""
import json
import pathlib
import sys
from decimal import Decimal, getcontext
from itertools import permutations, product
from math import comb, sqrt

FILE = json.loads((pathlib.Path(__file__).resolve().parent / "data.json").read_text())
P31 = 2 ** 31 - 1


class Stream:
    """The random numbers of Taillard's report, computed directly modulo 2^31 - 1."""

    def __init__(self, state):
        self.state = state

    def times(self, count, top=99):
        x, out = self.state, []
        for _ in range(count):
            x = x * 16807 % P31
            out.append(x * top // P31 + 1)
        self.state = x
        return out


def columns(stream, n, m):
    """The instance as a list of jobs, each job a tuple of its times. The report fills the matrix machine by machine."""
    return list(zip(*[stream.times(n) for _ in range(m)]))


def bound(jobs):
    """LB and the machines (from 0) at which it is attained."""
    m = len(jobs[0])
    value = [min(sum(j[:i]) for j in jobs) + sum(j[i] for j in jobs) + min(sum(j[i + 1:]) for j in jobs)
             for i in range(m)]
    return max(value), [i for i in range(m) if value[i] == max(value)]


def heaviest_path(jobs, order):
    """The makespan as the largest weight of a path."""
    m = len(jobs[0])
    above = None
    for i in range(m):
        row, left = [], 0
        for c, j in enumerate(order):
            best = left if above is None else above[c] if c == 0 else max(left, above[c])
            left = best + jobs[j][i]
            row.append(left)
        above = row
    return above[-1]


# A. All small instances -----------------------------------------------------------------------------------------

def inequalities(p, q, i, smallest, top):
    """(3.1) and (3.2) for the first job p and the second job q, given as lists of times; top is the largest time."""
    if sum(p[:i]) != smallest or sum(q[:i]) > smallest + top - 1:
        return False
    for k in range(1, i + 1):
        if sum(p[:k]) + sum(q[k - 1:i]) > smallest + p[i]:
            return False
        if sum(p[:k]) - sum(q[:k]) > top - 1:
            return False
    return True


def part_a():
    instances = tight = 0
    for m, n, top in [(2, 2, 7), (2, 3, 4), (3, 2, 4), (3, 3, 3), (4, 2, 3), (2, 4, 3), (3, 4, 2), (4, 3, 2), (5, 3, 2),
                      (6, 2, 2), (2, 5, 2)]:
        orders = list(permutations(range(n)))
        for flat in product(range(1, top + 1), repeat=m * n):
            jobs = [flat[j * m:(j + 1) * m] for j in range(n)]
            instances += 1
            lb, where = bound(jobs)
            for order in orders:
                weight = heaviest_path(jobs, order)
                assert weight >= lb
                if weight > lb:
                    continue
                tight += 1
                back = [job[::-1] for job in jobs]
                for i in where:
                    if i > 0:
                        assert inequalities(jobs[order[0]], jobs[order[1]], i, min(sum(j[:i]) for j in jobs), top)
                    if i < m - 1:
                        r = m - 1 - i
                        assert inequalities(back[order[-1]], back[order[-2]], r, min(sum(j[:r]) for j in back), top)
    print("A. Lemma 3.1 holds for all %d orders with makespan LB, in all %d instances of 11 small sizes"
          % (tight, instances), flush=True)


# B. The test instances ------------------------------------------------------------------------------------------

def arrives_in_time(p, q, i):
    """Job p is processed first and q second. Is q ready for machine i before p has left it?"""
    end_p = end_q = 0
    for k in range(i):
        end_p += p[k]
        end_q = max(end_p, end_q) + q[k]
    return end_q <= end_p + p[i]


def one_side(jobs, i):
    if i == 0:
        return True
    heads = [sum(job[:i]) for job in jobs]
    b = min(heads)
    near = [j for j, x in enumerate(heads) if x < b + 99]
    return any(arrives_in_time(jobs[p], jobs[q], i) for p in near if heads[p] == b for q in near if q != p)


def not_excluded(jobs):
    m = len(jobs[0])
    where = bound(jobs)[1]
    if not all(one_side(jobs, i) for i in where):
        return False
    back = [job[::-1] for job in jobs]
    return all(one_side(back, m - 1 - i) for i in where)


def part_b():
    found = {}
    for n, m, seed, printed, low, high in FILE["instances"]:
        jobs = columns(Stream(seed), n, m)
        assert bound(jobs)[0] == printed < low <= high
        found["%dx%d" % (n, m)] = found.get("%dx%d" % (n, m), 0) + (not not_excluded(jobs))
    assert found == FILE["excluded"]
    print("B. The 120 lower bounds of the test instances are right; %d instances are excluded" % sum(found.values()),
          flush=True)


# C. Table 3 -----------------------------------------------------------------------------------------------------

def part_c():
    getcontext().prec = 60
    table = FILE["table_heads"]
    for row in table["rows"]:
        h = row["h"]
        whole = Decimal(99) ** h
        signs = [(-1) ** k * comb(h, k) for k in range(h + 1)]
        plain, f = [1], []                # plain[s]: vectors (u_1, ..., u_h) with u_k >= 0 and sum at most s
        while not f or (f[-1] < Decimal("0.9999999") and len(f) <= 98 * h):
            s = len(f)
            if s > 0:
                plain.append(plain[-1] * (s + h) // s)
            # inclusion and exclusion: only the vectors with u_k <= 98 for all k
            f.append(Decimal(sum(signs[k] * plain[s - 99 * k] for k in range(min(h, s // 99) + 1))) / whole)
        for n, printed in zip(table["n"], row["values"]):
            # the second smallest head is at h + s, and exactly one head is at most h + s - 99
            alone, before = Decimal(0), Decimal(1)
            for s, value in enumerate(f):
                after = (1 - value) ** (n - 1)
                if s >= 99:
                    alone += n * f[s - 99] * (before - after)
                before = after
            assert abs(float(1 - alone) - printed) < 0.000502, (h, n, float(1 - alone), printed)
    print("C. All %d probabilities in Table 3 are right" % (len(table["rows"]) * len(table["n"])), flush=True)


# D. Sums and walks ----------------------------------------------------------------------------------------------

def walk(widths, ceiling=None):
    """Numbers of ways (not divided by the product of w + 1) in which the sum of steps from -w, -w+2, ..., w reaches
    each value, for walks that never go above `ceiling`."""
    now = {0: 1}
    for w in widths:
        new = {}
        for x, ways in now.items():
            for step in range(-w, w + 1, 2):
                y = x + step
                if ceiling is None or y <= ceiling:
                    new[y] = new.get(y, 0) + ways
        now = new
    return now


def part_d():
    stream = Stream(5052)
    worst = 0
    for trial in range(60):
        h = 2 + trial % 17
        largest = (98, 30, 3)[trial % 3]
        widths = [min(w - 1, 98) for w in stream.times(h, largest + 1)]
        v = sum(w > 0 for w in widths)
        if v < 2:
            continue
        total = 1
        for w in widths:
            total *= w + 1
        free = walk(widths)
        assert sum(free.values()) == total
        values = sorted(free)
        assert max(free.values()) / total <= 4 / sqrt(v)                                    # Lemma 2.1
        assert all(free[x] <= free[y] for x, y in zip(values, values[1:]) if y <= 0)        # one peak, at the middle
        assert all(free[x] == free[-x] for x in values)
        right = sum(c for x, c in free.items() if abs(x) <= 98) / total
        assert right >= 1 / (2 * sqrt(v))
        s, seen = 0, 0
        while seen < v // 2:
            seen += widths[s] > 0
            s += 1
        half, part = walk(widths[:s]), 1
        for w in widths[:s]:
            part *= w + 1
        low = sum(walk(widths[:s], 98).values()) / part
        assert low <= sum(c for x, c in half.items() if abs(x) <= 196) / part + 1e-12       # the reflection argument
        left = sum(c for x, c in walk(widths, 98).items() if -98 <= x <= 0) / total
        worst = max(worst, left / right * sqrt(v))
    print("D. Lemmas 2.1 and 5.2 and the inequalities in their proofs hold; the largest value of C that was needed is"
          " %.2f" % worst, flush=True)


# E. Pairs of jobs with times 1 and 2 ----------------------------------------------------------------------------

def part_e():
    """n = 2^t jobs and h = 3t/2 machines. Among the pairs of jobs with X_p <= x1 and X_p <= X_q <= X_p + 1, how
    many also have all partial sums of the differences at most 1?"""
    shares = []
    for t in (8, 16, 32, 64):
        h = 3 * t // 2
        level, x1 = 0, -1
        while 2 ** t * level < 2 * 2 ** h:                # n F(x1) >= L = 2
            x1 += 1
            level += comb(h, x1)
        state = {(0, 0): 1}                               # (number of twos of p, difference)
        for _ in range(h):
            new = {}
            for (twos, diff), ways in state.items():
                for a in (0, 1):
                    for b in (0, 1):
                        if twos + a <= x1 and diff + a - b <= 1:
                            key = (twos + a, diff + a - b)
                            new[key] = new.get(key, 0) + ways
            state = new
        good = sum(ways for (twos, diff), ways in state.items() if diff in (0, -1))
        both = sum(comb(h, a) * (comb(h, a) + comb(h, a + 1)) for a in range(x1 + 1))
        shares.append(good / both)
    assert all(a > b for a, b in zip(shares, shares[1:]))
    print("E. Times 1 and 2, share of the close pairs in which the second job is not held up: %s for h = 12, 24, 48, 96"
          % ", ".join("%.3f" % s for s in shares), flush=True)


# F. The construction for few machines ---------------------------------------------------------------------------

def balanced(x, y):
    """An order of the jobs in which the partial sums of x and of y stay close to 0. (The numbers x have the sum 0, and
    so have the numbers y.) The jobs are divided into four groups by the signs of x and y. As long as possible the next
    job comes from the group that points back to 0, and it is the best one of the last five jobs in this group. If this
    group is empty, it is the best one of the last hundred jobs in each of the other groups."""
    groups = {(s, t): [] for s in (False, True) for t in (False, True)}
    for j in range(len(x)):
        groups[x[j] > 0, y[j] > 0].append(j)
    order, a, b, far = [], 0, 0, 0
    for _ in range(len(x)):
        group = groups[a <= 0, b <= 0]
        best, width = None, 5 if group else 100
        for g in [group] if group else [g for g in groups.values() if g]:
            for place in range(max(0, len(g) - width), len(g)):
                size = max(abs(a + x[g[place]]), abs(b + y[g[place]]))
                if best is None or size < best:
                    best, source, choice = size, g, place
        j = source[choice]
        source[choice] = source[-1]
        source.pop()
        order.append(j)
        a, b, far = a + x[j], b + y[j], max(far, best)
    return order, far


def part_f():
    stream, n, g = Stream(19891201), 400000, 12           # g = 3 m^2 for m = 2
    built, largest = 0, 0
    for _ in range(4):
        d = [stream.times(n), stream.times(n)]
        load = [sum(d[0]), sum(d[1])]
        i = 0 if load[0] >= load[1] else 1
        k = 1 - i
        full = [j for j in range(n) if d[i][j] == 99]
        special = [j for j in full if d[k][j] == 1]       # one unit on the other machine
        if load[i] - load[k] < 300 * g or len(special) < 2 * g or len(full) < 4 * g:
            continue
        ends = special[:g]                                # these go to the side on which the other machine lies
        rest = [j for j in full if d[k][j] != 1][:g]
        used = set(ends + rest)
        middle = [j for j in range(n) if j not in used]
        size = len(middle)
        total = [sum(d[r][j] for j in middle) for r in (0, 1)]
        order, far = balanced([d[0][j] * size - total[0] for j in middle], [d[1][j] * size - total[1] for j in middle])
        assert far <= 98 * 2 * size                       # the bound of the Steinitz lemma holds for this order
        largest = max(largest, far / size)
        order = [middle[r] for r in order]
        order = rest + order + ends if i == 0 else ends + order + rest
        assert sorted(order) == list(range(n))
        first = second = 0
        for j in order:
            first += d[0][j]
            second = max(first, second) + d[1][j]
        assert second == load[i] + 1 == max(min(d[1]) + load[0], min(d[0]) + load[1])
        built += 1
    assert built >= 2
    print("F. 2 machines, 400,000 jobs: the conditions of Lemma 4.1 hold for %d of 4 random instances, and the order in"
          " the proof has the makespan LB (partial sums at most %.0f away from the mean)" % (built, largest), flush=True)


# G. The shares in Tables 1 and 2 --------------------------------------------------------------------------------

def part_g():
    stream = Stream(20261224)
    tested = 0
    for n, m, count, printed in [r[:3] + r[4:] for r in FILE["table_sizes"]] + FILE["table_ratio"]:
        count = max(20, min(1000, 1500000 // (n * m)))
        good = sum(not_excluded(columns(stream, n, m)) for _ in range(count))
        share = printed / 100
        slack = 5 * sqrt(max(share, 0.01) * (1 - share) / count) + 0.02
        assert abs(good / count - share) <= slack, (n, m, good, count, printed)
        tested += count
    print("G. The shares in Tables 1 and 2 agree with %d other random instances" % tested, flush=True)


if __name__ == "__main__":
    assert sys.version_info >= (3, 8)
    for step in (part_a, part_b, part_c, part_d, part_e, part_f, part_g):
        step()
    print("CONFIRMED")
