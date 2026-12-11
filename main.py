import os
from heapq import heappush, heappop

try:
    from _json import make_scanner
except ImportError:  # pragma: no cover - CPython always ships _json
    make_scanner = None

# The input is plain decimal integers separated by single spaces and LFs.
# Turning the separators into commas lets the C JSON scanner parse the whole
# file as one array of exact ints, faster than map(int, data.split()).
_TBL = bytes.maketrans(b" \n", b",,")


class _ScanCtx:
    memo = {}
    parse_int = int
    parse_float = float
    parse_constant = None
    object_hook = None
    object_pairs_hook = None
    strict = True


def _parse(data):
    if make_scanner is not None:
        try:
            scan = make_scanner(_ScanCtx())
            return scan(
                (b"[" + data.translate(_TBL).rstrip(b",") + b"]").decode(), 0
            )[0]
        except Exception:
            pass
    return list(map(int, data.split()))


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR") or "/input"
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    names = os.listdir(in_dir)
    name = names[0]
    if len(names) != 1:
        for cand in names:
            if cand.endswith(".in"):
                name = cand
                break
    with open(os.path.join(in_dir, name), "rb") as f:
        data = f.read()

    nums = _parse(data)
    del data
    n, m, q = nums[0], nums[1], nums[2]
    ans = [-1] * q
    q0 = 3 + 3 * m
    mask = 32767  # nodes are < 25000 < 2**15
    inf = 1 << 60

    # Group queries by source, deduplicating repeated (s, t) pairs.
    # groups[s] is a dict target -> list of answer indices.
    groups = {}
    for idx, (s, t) in enumerate(zip(nums[q0::2], nums[q0 + 1::2])):
        if s == t:
            ans[idx] = 0
            continue
        g = groups.get(s)
        if g is None:
            groups[s] = {t: [idx]}
        else:
            lst = g.get(t)
            if lst is None:
                g[t] = [idx]
            else:
                lst.append(idx)

    if groups and m:
        # Adjacency as packed ints: (weight << 15) | target.
        adj = [[] for _ in range(n)]
        for u, v, w in zip(nums[3:q0:3], nums[4:q0:3], nums[5:q0:3]):
            if u != v:  # a self-loop can never shorten a path (w >= 0)
                adj[u].append((w << 15) | v)
        # Dial's bucket queue wins when weights are tiny (few distinct
        # distances); only worth checking on a large graph.
        maxw = max(nums[5:q0:3]) if m > 5000 else 65
        del nums

        # A fresh dist list per source is cheapest when there are few
        # sources; with many sources over a large node set, resetting only
        # the touched nodes avoids O(sources * n) work.
        fresh = len(groups) * n <= 600000
        use_dial = fresh and maxw <= 64
        shared_dist = None if fresh else [inf] * n
        is_target = bytearray(n)
        push = heappush
        pop = heappop

        for s, targets in groups.items():
            if not adj[s]:
                continue  # only s itself is reachable; s == t handled above
            early = len(targets) <= 1024
            if use_dial:
                # Bucket queue: one list per distinct distance present,
                # a small heap over those distances. 0-weight edges append
                # to the bucket currently being drained.
                dist = [inf] * n
                dist[s] = 0
                remaining = len(targets) if early else -1
                if early:
                    for t in targets:
                        is_target[t] = 1
                buckets = {0: [s]}
                bheap = [0]
                done = False
                while bheap and not done:
                    d = pop(bheap)
                    bucket = buckets.pop(d, None)
                    if bucket is None:
                        continue
                    i = 0
                    while i < len(bucket):
                        u = bucket[i]
                        i += 1
                        if d != dist[u]:
                            continue
                        if is_target[u]:
                            is_target[u] = 0
                            for idx in targets[u]:
                                ans[idx] = d
                            remaining -= 1
                            if not remaining:
                                done = True
                                break
                        for code in adj[u]:
                            v = code & mask
                            nd = d + (code >> 15)
                            if nd < dist[v]:
                                dist[v] = nd
                                if nd == d:
                                    bucket.append(v)
                                else:
                                    b = buckets.get(nd)
                                    if b is None:
                                        buckets[nd] = [v]
                                        push(bheap, nd)
                                    else:
                                        b.append(v)
                if not early:
                    for t, lst in targets.items():
                        dv = dist[t]
                        if dv != inf:
                            for idx in lst:
                                ans[idx] = dv
                else:
                    for t in targets:
                        is_target[t] = 0
            elif fresh and not early:
                # Dense targets: settling the whole reach and filling the
                # answers afterwards beats checking every pop for a target.
                dist = [inf] * n
                dist[s] = 0
                heap = [s]  # packed key: (distance << 15) | node
                while heap:
                    key = pop(heap)
                    d = key >> 15
                    u = key & mask
                    if d != dist[u]:
                        continue
                    for code in adj[u]:
                        v = code & mask
                        nd = d + (code >> 15)
                        if nd < dist[v]:
                            dist[v] = nd
                            push(heap, (nd << 15) | v)
                for t, lst in targets.items():
                    dv = dist[t]
                    if dv != inf:
                        for idx in lst:
                            ans[idx] = dv
            else:
                # Sparse targets: stop once every target is settled.
                remaining = len(targets)
                for t in targets:
                    is_target[t] = 1
                if fresh:
                    dist = [inf] * n
                    touched = None
                else:
                    dist = shared_dist
                    touched = [s]
                dist[s] = 0
                heap = [s]
                while heap:
                    key = pop(heap)
                    d = key >> 15
                    u = key & mask
                    if d != dist[u]:
                        continue
                    if is_target[u]:
                        is_target[u] = 0
                        for idx in targets[u]:
                            ans[idx] = d
                        remaining -= 1
                        if not remaining:
                            break
                    for code in adj[u]:
                        v = code & mask
                        nd = d + (code >> 15)
                        dv = dist[v]
                        if nd < dv:
                            if touched is not None and dv == inf:
                                touched.append(v)
                            dist[v] = nd
                            push(heap, (nd << 15) | v)
                for t in targets:
                    is_target[t] = 0
                if touched is not None:
                    for v in touched:
                        dist[v] = inf

    out_name = name[:-3] + ".out" if name.endswith(".in") else name + ".out"
    with open(os.path.join(out_dir, out_name), "w") as f:
        f.write("\n".join(map(str, ans)))
        f.write("\n")


if __name__ == "__main__":
    main()
