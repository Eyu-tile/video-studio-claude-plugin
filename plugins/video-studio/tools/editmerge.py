"""Three-way merge of EDLs: the agent's changes and the person's changes since a common base, unit by unit.

Units are the shots, texts, overlays, sfx, blurs and tracks (matched by their "id", else by what they are: a shot
by source and in/out, a text by its words and start, an overlay or sfx by file and time), and the top-level keys.
Each field of a unit merges on its own: changed on one side only -> that change; changed the same on both ->
fine; changed differently on both -> a conflict, and the PERSON's value wins (they looked at it last).
A unit deleted by one side and changed by the other is a conflict too: the person's choice wins.
"""
import copy
import json

MISSING = object()   # a key that is not there (never copied: identity matters)
LISTS = ("segments", "texts", "overlays", "sfx", "blurs", "tracks")
PREFIX = {"segments": "s", "texts": "t", "overlays": "o", "sfx": "x", "blurs": "b", "tracks": "k"}


def identity(kind, u):
    if kind == "segments":
        return ("seg", u.get("src"), round(float(u.get("start", 0)), 3), round(float(u.get("end", 0)), 3))
    if kind == "texts":
        return ("text", u.get("text"), round(float(u.get("start", 0)), 2))
    if kind in ("overlays", "sfx"):
        return (kind, u.get("file"), round(float(u.get("start", u.get("at", 0))), 2))
    if kind == "tracks":
        return ("track", u.get("name"))
    return (kind, json.dumps(u, sort_keys=True))


def assign_ids(edl):
    """Give every unit without an id a stable one (s1, s2 ... t1 ...). Returns how many were added."""
    n = 0
    for kind in LISTS:
        items = edl.get(kind) or []
        used = {u.get("id") for u in items if isinstance(u, dict)}
        k = 1
        for u in items:
            if isinstance(u, dict) and not u.get("id"):
                while f"{PREFIX[kind]}{k}" in used:
                    k += 1
                u["id"] = f"{PREFIX[kind]}{k}"
                used.add(u["id"])
                n += 1
    return n


def _keyed(kind, items, base_items):
    """{key: unit} where key is the unit's id, or the id of the base unit it is the same thing as."""
    by_ident = {identity(kind, u): u.get("id") for u in base_items if u.get("id")}
    out, order = {}, []
    for i, u in enumerate(items):
        key = u.get("id") or by_ident.get(identity(kind, u))
        if key is None:
            key = ("new", i, json.dumps(u, sort_keys=True))
        out[key] = u
        order.append(key)
    return out, order


def _cp(v):
    return v if v is MISSING else copy.deepcopy(v)


def _show(v):
    return "(none)" if v is MISSING else json.dumps(v)[:60]


def _merge_value(b, a, p, where, conflicts):
    if a == p:
        return _cp(a)
    if a == b:
        return _cp(p)
    if p == b:
        return _cp(a)
    conflicts.append(f"{where}: agent {_show(a)} vs person {_show(p)} -> person's")
    return _cp(p)


def _merge_unit(b, a, p, where, conflicts):
    keys = list(dict.fromkeys(list(p) + list(a) + list(b)))
    out = {}
    for k in keys:
        v = _merge_value(b.get(k, MISSING), a.get(k, MISSING), p.get(k, MISSING), f"{where}.{k}", conflicts)
        if v is not MISSING:
            out[k] = v
    return out


def merge(base, agent, person):
    """(merged EDL, [conflict lines])."""
    conflicts = []
    out = {}
    for k in dict.fromkeys(list(person) + list(agent) + list(base)):
        if k in LISTS:
            continue
        v = _merge_value(base.get(k, MISSING), agent.get(k, MISSING), person.get(k, MISSING), k, conflicts)
        if v is not MISSING:
            out[k] = v
    for kind in LISTS:
        bi, ai, pi = (x.get(kind) or [] for x in (base, agent, person))
        if not (bi or ai or pi):
            continue
        B, border = _keyed(kind, bi, bi)
        A, aorder = _keyed(kind, ai, bi)
        P, porder = _keyed(kind, pi, bi)
        merged = {}
        for key in dict.fromkeys(porder + aorder + border):
            b, a, p = B.get(key), A.get(key), P.get(key)
            name = f"{kind}[{key if isinstance(key, str) else '?'}]"
            if b is None:                       # new on one or both sides
                merged[key] = copy.deepcopy(p if p is not None else a)
            elif a is None and p is None:
                continue
            elif p is None:                     # the person deleted it
                if a != b:
                    conflicts.append(f"{name}: the agent changed it, the person deleted it -> deleted")
                continue
            elif a is None:                     # the agent deleted it
                if p != b:
                    conflicts.append(f"{name}: the agent deleted it, the person changed it -> kept")
                    merged[key] = copy.deepcopy(p)
                continue
            else:
                merged[key] = _merge_unit(b, a, p, name, conflicts)
        # order: the person's if they reordered (or nobody did), else the agent's; new units after their neighbour
        base_kept = [k for k in border if k in merged]
        person_kept = [k for k in porder if k in merged]
        agent_kept = [k for k in aorder if k in merged]
        if kind == "segments":
            primary = person_kept if [k for k in person_kept if k in base_kept] != base_kept else agent_kept
            secondary = agent_kept if primary is person_kept else person_kept
        else:
            primary, secondary = person_kept, agent_kept
        order = list(primary)
        for i, k in enumerate(secondary):
            if k in order:
                continue
            prev = next((secondary[j] for j in range(i - 1, -1, -1) if secondary[j] in order), None)
            order.insert(order.index(prev) + 1 if prev is not None else 0, k)
        for k in merged:
            if k not in order:
                order.append(k)
        if kind not in ("segments",):
            order.sort(key=lambda k: float(merged[k].get("start", merged[k].get("at", 0)) or 0))
        out[kind] = [merged[k] for k in order]
    return out, conflicts
