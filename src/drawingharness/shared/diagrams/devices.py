"""The devices of the low-voltage contract seen per circuit: which one is fed from outside the circuit, which ones it feeds."""


def by_circuit(devices):
    """(head, foot) per circuit: the device fed from outside the circuit, and those it feeds within it, in order."""
    by_id, heads, foot = {d["id"]: d for d in devices}, {}, {}
    for d in devices:
        up = by_id.get(d.get("upstream"))
        if d.get("circuit") and not (up and up.get("circuit") == d["circuit"]):
            heads[d["circuit"]] = d
    for circuit, head in heads.items():
        chain, current = [], head
        while True:
            below = [d for d in devices if d.get("upstream") == current["id"] and d.get("circuit") == circuit]
            if not below:
                break
            current = below[0]
            chain.append(current)
        foot[circuit] = chain
    return heads, foot
