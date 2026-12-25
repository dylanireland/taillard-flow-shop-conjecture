#!/usr/bin/env python3
"""Checks for the paper "How many machines does Taillard's flow shop conjecture allow?"

Python 3.8 or later, no packages, about a minute or two. The last line is CONFIRMED, or the program stops with
an error. The proofs in the paper do not use it.

  1. The 120 test instances: made from their seeds, lower bounds compared with the printed ones, and the condition
     of Lemma 3.1 tested at the bottleneck machine.
  2. Lemma 3.1 on random small instances, by trying all orders of the jobs.
  3. The probabilities in Table 3, in whole numbers with control of all rounding errors.
  4. Lemma 4.1 on instances that satisfy its conditions.
  5. The shares in Tables 1 and 2, from random instances.

An instance is a list d of rows: d[i][j] is the time of job j on machine i. Machines and jobs are counted from 0 here.
"""
import itertools
import json
import os
import random
import time
from operator import add

HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(HERE, "data.json")) as f:
    DATA = json.load(f)
START = time.time()


def say(text):
    print("[%4.0f s] %s" % (time.time() - START, text), flush=True)


def lower_bounds(d):
    """The list of all LB_i = b_i + T_i + a_i."""
    m, n = len(d), len(d[0])
    head = [0] * n
    b, load = [], []
    for row in d:
        b.append(min(head))
        load.append(sum(row))
        head = list(map(add, head, row))
    tail = [0] * n
    a = []
    for row in reversed(d):
        a.append(min(tail))
        tail = list(map(add, tail, row))
    a.reverse()
    return [b[i] + load[i] + a[i] for i in range(m)]


def can_follow(d, i, others):
    """Lemma 3.1 for machine i. `others` lists the machines on one side of i, in the order in which a job reaches
    them. True if there are two jobs p, q such that p has the smallest total time on these machines and q, held up
    only by p, reaches machine i before p has left it."""
    if not others:
        return True
    n = len(d[0])
    x = [0] * n
    for k in others:
        x = list(map(add, x, d[k]))
    b = min(x)
    first = [p for p in range(n) if x[p] == b]
    second = [q for q in range(n) if x[q] <= b + 98]
    for p in first:
        limit = b + d[i][p]
        for q in second:
            if q == p:
                continue
            done_p, done_q = 0, 0
            for k in others:
                done_p += d[k][p]
                if done_p + x[q] - done_q > limit:
                    break
                done_q += d[k][q]
            else:
                return True
    return False


def bound_possible(d, lbs=None):
    """False if Lemma 3.1 shows that the smallest makespan is larger than LB."""
    m = len(d)
    lbs = lbs or lower_bounds(d)
    top = max(lbs)
    return all(can_follow(d, i, range(i)) and can_follow(d, i, range(m - 1, i, -1))
               for i in range(m) if lbs[i] == top)


def makespan(d, order):
    c = [0] * len(d)
    for j in order:
        t = 0
        for i, row in enumerate(d):
            if c[i] > t:
                t = c[i]
            t += row[j]
            c[i] = t
    return c[-1]


# 1. The test instances ------------------------------------------------------------------------------------------

def test_instance(n, m, seed):
    """The generator of the report: x -> 16807 x mod 2^31 - 1, without numbers of more than 32 bits."""
    x, d = seed, []
    for _ in range(m):
        row = []
        for _ in range(n):
            k = x // 127773
            x = 16807 * (x % 127773) - k * 2836
            if x < 0:
                x += 2147483647
            row.append(1 + 99 * x // 2147483647)
        d.append(row)
    return d


def check_test_instances():
    excluded = {}
    for n, m, seed, lb, known_low, known_high in DATA["instances"]:
        d = test_instance(n, m, seed)
        lbs = lower_bounds(d)
        assert max(lbs) == lb, ("lower bound differs from the printed one", n, m, seed)
        assert lb < known_low <= known_high
        size = "%dx%d" % (n, m)
        excluded.setdefault(size, 0)
        if not bound_possible(d, lbs):
            excluded[size] += 1
    total = sum(excluded.values())
    say("120 test instances: all printed lower bounds LB found again. Lemma 3.1 shows C* > LB for %d of them: %s"
        % (total, ", ".join("%s: %d" % kv for kv in excluded.items())))
    assert excluded == DATA["excluded"], excluded


# 2. Lemma 3.1 on small instances --------------------------------------------------------------------------------

def check_lemma_31(count):
    rnd = random.Random(1993)
    attained = impossible = 0
    for _ in range(count):
        m, n, q = rnd.randint(2, 5), rnd.randint(2, 6), rnd.choice([2, 3, 5, 9, 30, 99])
        d = [[rnd.randint(1, q) for _ in range(n)] for _ in range(m)]
        lbs = lower_bounds(d)
        best = min(makespan(d, order) for order in itertools.permutations(range(n)))
        assert best >= max(lbs)
        possible = bound_possible(d, lbs)
        if best == max(lbs):
            attained += 1
            assert possible, ("Lemma 3.1 is violated", d)
        elif not possible:
            impossible += 1
    assert attained > count // 10 and impossible > count // 10
    say("Lemma 3.1: %d small instances with all orders, C* = LB in %d; the condition fails in %d others"
        % (count, attained, impossible))


# 3. Table 3 -----------------------------------------------------------------------------------------------------

BITS = 192
ONE = 1 << BITS


def add_machine(p):
    """p[u] is a lower bound for ONE * Prob(S = h + u); the same for h + 1. The error grows by at most 1."""
    new, window = [], 0
    for u in range(len(p) + 98):
        if u < len(p):
            window += p[u]
        if u >= 99:
            window -= p[u - 99]
        new.append(window // 99)
    return new


def power(x, e, up):
    """x^e for a number x in [0, 1] given as x * ONE, rounded up or down."""
    r = ONE
    extra = ONE - 1 if up else 0
    while e:
        if e & 1:
            r = (r * x + extra) >> BITS
        x = (x * x + extra) >> BITS
        e >>= 1
    return r


def second_close(p, h, n):
    """Bounds for the probability that at least two of n jobs have a head of at most (smallest head) + 98."""
    total, sums = 0, []
    for v in p:
        total += v
        sums.append(total)
    size = len(p)
    error = size * h                      # sums[u] <= ONE * F <= sums[u] + error
    low = high = 0                        # bounds for the probability that only one job is that close
    for u, v in enumerate(p):
        s = sums[min(u + 98, size - 1)]
        low += v * power(max(0, ONE - s - error), n - 1, False)
        high += (v + h) * power(ONE - s, n - 1, True)
    return 1 - n * high / ONE / ONE, 1 - n * low / ONE / ONE


def check_table_3():
    table = DATA["table_heads"]
    p, h, largest = [ONE], 0, max(row["h"] for row in table["rows"])
    rows = {row["h"]: row["values"] for row in table["rows"]}
    while h < largest:
        p = add_machine(p)
        h += 1
        if h in rows:
            out = []
            for n, printed in zip(table["n"], rows[h]):
                low, high = second_close(p, h, n)
                assert high - low < 1e-12
                assert abs((low + high) / 2 - printed) < 0.0005001, (h, n, low, printed)
                out.append("%.4f" % ((low + high) / 2))
            say("Table 3, h = %3d: %s" % (h, "  ".join(out)))


# 4. Lemma 4.1 ---------------------------------------------------------------------------------------------------

def check_lemma_41(count):
    rnd = random.Random(41)
    worst = 0
    for m in (2, 3, 4):
        g = 3 * m * m
        for _ in range(count):
            i = rnd.randrange(m)
            jobs = []
            for _ in range(2 * g):        # one unit on every machine before i, and 99 on i
                jobs.append([1 if k < i else 99 if k == i else rnd.randint(1, 99) for k in range(m)])
            for _ in range(2 * g):        # 99 on i, and one unit on every machine after it
                jobs.append([1 if k > i else 99 if k == i else rnd.randint(1, 99) for k in range(m)])
            front, back = list(range(g)), list(range(2 * g, 3 * g))
            load = [sum(job[k] for job in jobs) for k in range(m)]
            while any(load[i] - load[k] < 300 * g for k in range(m) if k != i):
                job = [rnd.randint(30, 99) if k == i else rnd.randint(1, 80) for k in range(m)]
                jobs.append(job)
                load = list(map(add, load, job))
            middle = list(range(g, 2 * g)) + list(range(3 * g, len(jobs)))
            rnd.shuffle(middle)
            # an order with partial sums at most 98 m away from the mean, but otherwise as wild as possible
            size = len(middle)
            total = [sum(jobs[j][k] for j in middle) for k in range(m)]
            dev, order = [0] * m, []      # dev = size * (partial sum) - (number of jobs) * total
            limit = 98 * m * size
            while middle:
                for pos, j in enumerate(middle):
                    new = [dev[k] + size * jobs[j][k] - total[k] for k in range(m)]
                    if max(map(abs, new)) <= limit:
                        break
                else:
                    raise AssertionError("no admissible next job")
                middle.pop(pos)
                order.append(j)
                dev = new
                worst = max(worst, max(map(abs, new)) / size / m)
            d = [[job[k] for job in jobs] for k in range(m)]
            lbs = lower_bounds(d)
            assert max(lbs) == lbs[i] == load[i] + m - 1
            assert makespan(d, front + order + back) == lbs[i]
    say("Lemma 4.1: makespan equal to LB in %d of %d instances with 2, 3 and 4 machines (partial sums up to %.0f m"
        " away from the mean)" % (3 * count, 3 * count, worst))


# 5. Tables 1 and 2 ----------------------------------------------------------------------------------------------

TABLE = bytes((v % 99) + 1 for v in range(256))
DROP = bytes(range(198, 256))             # so that all 99 values are equally likely


def random_instance(n, m, rnd):
    need, data = n * m, b""
    while len(data) < need:
        size = (need - len(data)) * 4 // 3 + 64
        data += rnd.getrandbits(8 * size).to_bytes(size, "little").translate(TABLE, DROP)
    return [data[i * n:(i + 1) * n] for i in range(m)]


def number_possible(n, m, count):
    """Among `count` random instances, the number of those for which Lemma 3.1 does not exclude C* = LB."""
    rnd = random.Random(1000 * n + m)
    return sum(bound_possible(random_instance(n, m, rnd)) for _ in range(count))


def check_tables_1_and_2():
    for name, rows in (("Table 1", DATA["table_sizes"]), ("Table 2", DATA["table_ratio"])):
        for row in rows:
            n, m, count, printed = row[0], row[1], row[2], row[-1]
            good = number_possible(n, m, count)
            say("%s, %4d jobs, %3d machines: condition satisfied by %4d of %5d random instances, %.1f percent"
                " (printed: %d)" % (name, n, m, good, count, 100 * good / count, printed))
            assert abs(100 * good / count - printed) <= 0.5


if __name__ == "__main__":
    check_test_instances()
    check_lemma_31(3000)
    check_table_3()
    check_lemma_41(12)
    check_tables_1_and_2()
    print("CONFIRMED")
