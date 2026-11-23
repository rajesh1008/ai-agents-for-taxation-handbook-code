"""Erlang C staffing for one interval (M/M/N, Gans, Koole and
Mandelbaum 2003). Times in seconds, volumes per interval."""
import math

INTERVAL = 1800  # half an hour


def load(calls, aht, interval=INTERVAL):
    """Offered load in Erlangs."""
    return calls * aht / interval


def erlang_b(a, n):
    """Blocking probability, by the stable recursion."""
    b = 1.0
    for k in range(1, n + 1):
        b = a * b / (k + a * b)
    return b


def erlang_c(a, n):
    """Probability that a caller waits at all."""
    if n <= a:
        return 1.0
    b = erlang_b(a, n)
    return n * b / (n - a * (1 - b))


def asa(calls, aht, n, interval=INTERVAL):
    """Average speed of answer, seconds."""
    a = load(calls, aht, interval)
    if n <= a:
        return math.inf
    return erlang_c(a, n) * aht / (n - a)


def service_level(calls, aht, n, t, interval=INTERVAL):
    """Share of calls answered within t seconds."""
    a = load(calls, aht, interval)
    if n <= a:
        return 0.0
    return 1 - erlang_c(a, n) * math.exp(-(n - a) * t / aht)


def agents_for(calls, aht, target, t, max_occ=1.0,
               interval=INTERVAL):
    """Fewest agents on the phones meeting the target."""
    a = load(calls, aht, interval)
    n = max(1, math.floor(a) + 1)
    while (service_level(calls, aht, n, t, interval) < target
           or a / n > max_occ):
        n += 1
    return n


def occupancy(calls, aht, n, interval=INTERVAL):
    return load(calls, aht, interval) / n


def scheduled(n, shrinkage):
    """Agents to schedule so that n are on the phones."""
    if not 0 <= shrinkage < 1:
        raise ValueError("shrinkage must be in [0, 1)")
    return math.ceil(n / (1 - shrinkage) - 1e-9)
