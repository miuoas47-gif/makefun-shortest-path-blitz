#!/usr/bin/env python3
"""Shortest Path Blitz: fast single-source shortest-path solver.

Reads one case and answers every query with the exact minimum total
weight from s to t on a directed graph with non-negative integer edge
weights, or -1 when t is unreachable.

Input (stdin):
    N M Q
    M lines: u v w   (directed edge u -> v of weight w)
    Q lines: s t     (one query each)

Output: one line per query, in input order.

Batch mode: when MAKEFUN_INPUT_DIR (default /input) holds *.in files,
each /input/<id>.in is solved into MAKEFUN_OUTPUT_DIR (default
/output)/<id>.out instead of using stdin/stdout.

Speed: the whole input is parsed in one bulk pass; queries are grouped
by source and each distinct source gets a single Dijkstra run with a
binary heap, stopping as soon as every target of that source is
settled. A source with just one target instead gets a bidirectional
Dijkstra, growing frontiers from both ends until they provably meet at
the optimum. Distances use stamp arrays so a new source costs no O(N)
reset. Output is fully deterministic: same input, byte-identical
output, every run.
"""

import os
import sys
from heapq import heappop, heappush

INF = 1 << 62


def solve(data):
    """Solve one case given as raw input bytes; return output bytes."""
    vals = list(map(int, data.split()))
    if not vals:
        return b""
    n, m, q = vals[0], vals[1], vals[2]

    # Adjacency lists, forward and reverse; node ids are used as given,
    # so both 0-based (0..N-1) and 1-based (1..N) inputs work with an
    # N+1 sized table.
    adj = [[] for _ in range(n + 1)]
    radj = [[] for _ in range(n + 1)]
    idx = 3
    for _ in range(m):
        u = vals[idx]
        v = vals[idx + 1]
        w = vals[idx + 2]
        idx += 3
        if 0 <= u <= n and 0 <= v <= n:
            adj[u].append((v, w))
            radj[v].append((u, w))

    # Group queries by source; remember each query's output slot.
    by_source = {}
    for qi in range(q):
        s = vals[idx]
        t = vals[idx + 1]
        idx += 2
        by_source.setdefault(s, []).append((t, qi))

    answers = [-1] * q
    dist = [0] * (n + 1)
    seen = [0] * (n + 1)
    dist_b = [0] * (n + 1)
    seen_b = [0] * (n + 1)
    stamp = 0
    stamp_b = 0

    for src, queries in by_source.items():
        if src < 0 or src > n:
            continue
        stamp += 1
        # Distinct targets for this source, and which slots ask for them.
        slots = {}
        for t, qi in queries:
            if t == src:
                answers[qi] = 0
            elif 0 <= t <= n:
                slots.setdefault(t, []).append(qi)
        if not slots:
            continue
        if len(slots) == 1:
            # Single target: bidirectional Dijkstra. Two frontiers grow
            # from s and from t; mu is the best s-t path seen where the
            # frontiers meet, and the search stops once the two heap
            # tops sum to at least mu, which proves mu optimal.
            tgt = next(iter(slots))
            stamp_b += 1
            dist[src] = 0
            seen[src] = stamp
            dist_b[tgt] = 0
            seen_b[tgt] = stamp_b
            hf = [(0, src)]
            hb = [(0, tgt)]
            mu = INF
            while hf and hb:
                if hf[0][0] + hb[0][0] >= mu:
                    break
                if hf[0][0] <= hb[0][0]:
                    d, u = heappop(hf)
                    if seen[u] != stamp or d != dist[u]:
                        continue
                    if seen_b[u] == stamp_b and d + dist_b[u] < mu:
                        mu = d + dist_b[u]
                    for v, w in adj[u]:
                        nd = d + w
                        if seen[v] != stamp or nd < dist[v]:
                            seen[v] = stamp
                            dist[v] = nd
                            heappush(hf, (nd, v))
                            if seen_b[v] == stamp_b and nd + dist_b[v] < mu:
                                mu = nd + dist_b[v]
                else:
                    d, u = heappop(hb)
                    if seen_b[u] != stamp_b or d != dist_b[u]:
                        continue
                    if seen[u] == stamp and d + dist[u] < mu:
                        mu = d + dist[u]
                    for v, w in radj[u]:
                        nd = d + w
                        if seen_b[v] != stamp_b or nd < dist_b[v]:
                            seen_b[v] = stamp_b
                            dist_b[v] = nd
                            heappush(hb, (nd, v))
                            if seen[v] == stamp and nd + dist[v] < mu:
                                mu = nd + dist[v]
            ans = -1 if mu == INF else mu
            for qi in slots[tgt]:
                answers[qi] = ans
            continue
        pending = set(slots)
        dist[src] = 0
        seen[src] = stamp
        heap = [(0, src)]
        push = heappush
        pop = heappop
        while heap and pending:
            d, u = pop(heap)
            if seen[u] != stamp or d != dist[u]:
                continue
            if u in pending:
                for qi in slots[u]:
                    answers[qi] = d
                pending.discard(u)
                if not pending:
                    break
            du = d
            for v, w in adj[u]:
                nd = du + w
                if seen[v] != stamp or nd < dist[v]:
                    seen[v] = stamp
                    dist[v] = nd
                    push(heap, (nd, v))

    return ("\n".join(str(a) for a in answers) + ("\n" if q else "")).encode()


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    try:
        names = sorted(os.listdir(in_dir)) if os.path.isdir(in_dir) else []
    except OSError:
        names = []
    cases = [name for name in names if name.endswith(".in")]
    if cases:
        os.makedirs(out_dir, exist_ok=True)
        for name in cases:
            with open(os.path.join(in_dir, name), "rb") as f:
                data = f.read()
            out = solve(data)
            with open(os.path.join(out_dir, name[:-3] + ".out"), "wb") as f:
                f.write(out)
        return
    sys.stdout.buffer.write(solve(sys.stdin.buffer.read()))


if __name__ == "__main__":
    main()
