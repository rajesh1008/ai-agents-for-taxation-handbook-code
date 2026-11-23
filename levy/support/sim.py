"""Simulate a queue at one interval's volume, first come first
served, to test Erlang C where its assumptions fail: handle times
that are not exponential, and callers who hang up."""
import heapq
import math
import random


def simulate(calls, aht, n, t, interval=1800, patience=None,
             cv=1.0, intervals=400, warmup=20, seed=7):
    """Return (service level, ASA, abandon rate).

    One long run at a steady volume: warmup intervals are played
    and discarded, then intervals are measured. cv is the
    handle-time coefficient of variation: 1.0 gives exponential
    times, other values a lognormal with mean aht. patience is the
    mean of exponential caller patience in seconds, or None.
    Service level counts calls answered within t over all offered
    calls, abandoned ones included."""
    rng = random.Random(seed)
    s2 = math.log(1 + cv * cv)
    mu = math.log(aht) - s2 / 2
    free = [0.0] * n
    clock = 0.0
    start_measure = warmup * interval
    stop = (warmup + intervals) * interval
    within = waits = answered = abandoned = offered = 0
    while True:
        clock += rng.expovariate(calls / interval)
        if clock > stop:
            break
        counted = clock >= start_measure
        start = max(clock, free[0])
        wait = start - clock
        if patience and wait > rng.expovariate(1 / patience):
            if counted:
                abandoned += 1
                offered += 1
            continue
        if cv == 1.0:
            h = rng.expovariate(1 / aht)
        else:
            h = rng.lognormvariate(mu, math.sqrt(s2))
        heapq.heapreplace(free, start + h)
        if counted:
            offered += 1
            answered += 1
            waits += wait
            within += wait <= t
    return (within / offered, waits / max(answered, 1),
            abandoned / offered)
