import hashlib


def stable_block_id(sheet: str, r1: int, c1: int, r2: int, c2: int, suffix: str = "") -> str:
    raw = f"{sheet}|{r1}|{c1}|{r2}|{c2}|{suffix}"
    h = hashlib.sha256(raw.encode()).hexdigest()[:12]
    return f"blk_{h}"
