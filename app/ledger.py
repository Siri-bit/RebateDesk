"""Read-only demo ledger and retrospective volume rebate rules."""
from contextlib import closing
from pathlib import Path
import sqlite3

ROOT = Path(__file__).resolve().parents[1]
START, AS_OF = "2026-10-01", "2026-12-25"
PERIOD = "Q4 2026"
# Threshold (paise), name, whole percent. The best rate applies to all net spend.
TIERS = ((0, "Base", 0), (10_000_000, "Bronze", 2),
         (25_000_000, "Silver", 3), (50_000_000, "Gold", 5))
LIMIT = 1_000_000_000


def database():
    # Each request gets an isolated snapshot, so the demo needs no setup or reset.
    db = sqlite3.connect(":memory:")
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    db.executescript((ROOT / "data/ledger.sql").read_text(encoding="utf-8"))
    return db


def customers():
    with closing(database()) as db:
        return [dict(r) for r in db.execute("SELECT id, name FROM customer ORDER BY id")]


def evaluate(balance):
    amount = max(0, balance)
    idx = max(i for i, tier in enumerate(TIERS) if tier[0] <= amount)
    _, name, rate = TIERS[idx]
    nxt = None
    if idx + 1 < len(TIERS):
        threshold, label, pct = TIERS[idx + 1]
        nxt = dict(tier=label, target=threshold, rate=pct, gap=threshold-balance)
    # Round half up to the nearest paisa once, after aggregating.
    return dict(net=amount, tier=name, rate=rate, rebate=(amount*rate+50)//100, next=nxt)


def snapshot(customer):
    with closing(database()) as db:
        row = db.execute("SELECT * FROM customer WHERE id=?", (customer,)).fetchone()
        if row is None:
            raise KeyError(customer)
        entries = [dict(e) for e in db.execute(
            """SELECT ref, posted, paise FROM entry WHERE customer=?
               AND posted BETWEEN ? AND ? ORDER BY posted, ref""", (customer, START, AS_OF))]
    gross = sum(max(0, e["paise"]) for e in entries)
    refunds = -sum(min(0, e["paise"]) for e in entries)
    return dict(**dict(row), period=PERIOD, as_of=AS_OF, entries=entries, gross=gross,
                refunds=refunds, **evaluate(gross-refunds))


def project(s, extra):
    if not 0 <= extra <= LIMIT:
        raise ValueError("Purchase amount outside the demo range")
    result = evaluate(s["gross"] - s["refunds"] + extra)
    return dict(**result, extra=extra, increase=result["rebate"] - s["rebate"])


def money(paise, symbol="₹"):
    units, f = divmod(abs(paise), 100)
    digits = str(units)
    groups = [digits[-3:]]
    digits = digits[:-3]
    while digits:
        groups.insert(0, digits[-2:])
        digits = digits[:-2]
    return ("-" if paise < 0 else "") + symbol + ",".join(groups) + (f".{f:02d}" if f else "")
