"""Proof of Pattern, Episode 4: the Benner Cycle.

Tests the "Periods When to Make Money" card against U.S. stock data (Shiller, 1871-2026).

The card's three rows repeat fixed rhythms:
  A  panic years            gaps 18, 20, 16  (period 54 years)
  B  good times, sell       gaps 9, 10, 8    (period 27 years)
  C  hard times, buy        gaps 7, 11, 9    (period 27 years)
Anchored on the widely circulated card: A 1927..., B 1926..., C 1924....
Years before 1924 are filled in by running the same rhythm backward
(this reproduces 1873 and 1891 as panic years, as in Benner's book).

Scoring uses only 1876 onward: everything after the card was in print.

Baseline: every other phase of the same rhythms. Same gaps, same number of
signals, just shifted in time. That's 27 x 27 = 729 buy/sell cards and
54 panic cards. If Benner's dates are special, the real card should rank near the top.
"""
import json
import numpy as np
import pandas as pd

START, END = 1876, 2026  # score window (card in print by 1875)


def rhythm(anchor, gaps, lo=1860, hi=2070):
    """All years in a repeating-gap sequence through `anchor`.
    gaps[i] is the gap from the i-th year (anchor = index 0) to the next one."""
    years = {anchor}
    y, i = anchor, 0
    while y <= hi:
        y += gaps[i % len(gaps)]
        i += 1
        years.add(y)
    y, i = anchor, -1
    while y >= lo:
        y -= gaps[i % len(gaps)]
        i -= 1
        years.add(y)
    return sorted(v for v in years if lo <= v <= hi)


A_GAPS, B_GAPS, C_GAPS = (18, 20, 16), (9, 10, 8), (7, 11, 9)
A_REAL = rhythm(1927, A_GAPS)
B_REAL = rhythm(1926, B_GAPS)
C_REAL = rhythm(1924, C_GAPS)


def load(path="data/sp500.csv"):
    d = pd.read_csv(path, parse_dates=["Date"]).set_index("Date")
    d["Dividend"] = d["Dividend"].ffill()  # last months lack dividend data
    p, div, cpi = d["SP500"], d["Dividend"], d["Consumer Price Index"]
    tr = (p + div / 12) / p.shift(1)  # monthly total return
    real = tr * cpi.shift(1) / cpi
    cash = (1 + d["Long Interest Rate"].shift(1) / 100 / 12) * cpi.shift(1) / cpi
    out = pd.DataFrame({"stock": real, "cash": cash, "price": p}).dropna()
    return out[(out.index.year >= START) & (out.index.year <= END)]


def positions(idx, buys, sells, month):
    """1 = in stocks. Buy in C years, sell in B years, at the given calendar month."""
    ev = sorted([(y, 1) for y in buys] + [(y, 0) for y in sells])
    state, pos, k = 0, np.zeros(len(idx)), 0
    # start state: whatever the last signal before the window said
    prior = [s for y, s in ev if y < START]
    state = prior[-1] if prior else 0
    evd = {}
    for y, s in ev:
        evd.setdefault(y, s if y not in evd else evd[y])
    for i, t in enumerate(idx):
        if t.month == month and t.year in evd:
            state = evd[t.year]
        pos[i] = state
    return pos


def score(r, pos):
    # position decided at start of month applies to that month's return
    m = np.where(pos == 1, r["stock"].values, r["cash"].values)
    yrs = len(m) / 12
    cagr = np.prod(m) ** (1 / yrs) - 1
    ex = np.log(m) - np.log(r["cash"].values)
    sharpe = ex.mean() / ex.std() * np.sqrt(12)
    return cagr, sharpe


def shift_years(years, k):
    return [y + k for y in years]


def main():
    r = load()
    out = {"window": [START, END], "A": A_REAL, "B": B_REAL, "C": C_REAL}
    bh = score(r, np.ones(len(r)))
    out["buy_and_hold"] = {"real_cagr": bh[0], "sharpe": bh[1]}

    # Buy/sell test, three execution months
    out["trade"] = {}
    for name, month in [("january", 1), ("july", 7), ("december", 12)]:
        real = score(r, positions(r.index, C_REAL, B_REAL, month))
        sims = []
        for kb in range(27):
            for kc in range(27):
                pos = positions(r.index, shift_years(C_REAL, kc), shift_years(B_REAL, kb), month)
                sims.append(score(r, pos))
        sims = np.array(sims)
        out["trade"][name] = {
            "real_cagr": real[0], "real_sharpe": real[1],
            "exposure": float(positions(r.index, C_REAL, B_REAL, month).mean()),
            "rank_cagr": int((sims[:, 0] > real[0] + 1e-12).sum() + 1),
            "rank_sharpe": int((sims[:, 1] > real[1] + 1e-12).sum() + 1),
            "n_cards": len(sims),
            "pct_beating_real_sharpe": float((sims[:, 1] > real[1] + 1e-12).mean()),
            "sim_sharpe_median": float(np.median(sims[:, 1])),
            "sim_cagr_median": float(np.median(sims[:, 0])),
            "cards_beating_buy_hold_sharpe": int((sims[:, 1] > bh[1]).sum()),
        }
        if name == "july":
            np.save("sims_july.npy", sims)  # used for the histogram

    # Panic test: worst drop inside each calendar year (nominal price, monthly closes)
    price = r["price"]
    yr_dd = {}
    for y, s in price.groupby(price.index.year):
        prev = price[price.index.year == y - 1]
        base = pd.concat([prev.tail(1), s])
        yr_dd[y] = float((base / base.cummax() - 1).min())
    yrs_in = [y for y in yr_dd if START <= y <= END]
    allmean = np.mean([yr_dd[y] for y in yrs_in])

    def panic_stat(ayears):
        hits = [yr_dd[y] for y in ayears if y in yr_dd]
        return np.mean(hits), len(hits)

    real_p, n_p = panic_stat(A_REAL)
    sims_p = [panic_stat(shift_years(A_REAL, k))[0] for k in range(54)]
    worst = sorted(yrs_in, key=lambda y: yr_dd[y])[:10]
    out["panic"] = {
        "a_years_scored": [y for y in A_REAL if y in yr_dd],
        "mean_drawdown_a_years": real_p, "mean_drawdown_all_years": allmean,
        "rank_among_54_phases": int(sum(s < real_p - 1e-12 for s in sims_p) + 1),
        "per_year": {y: yr_dd[y] for y in A_REAL if y in yr_dd},
        "ten_worst_years": {y: yr_dd[y] for y in worst},
        "worst_ten_that_are_a_years": [y for y in worst if y in A_REAL],
    }
    # Generous version: give each panic year a +/-1 year window, take the worst year in it
    def panic_window(ayears):
        return np.mean([min(yr_dd.get(y + d, 0) for d in (-1, 0, 1))
                        for y in ayears if START <= y <= END])
    real_w = panic_window(A_REAL)
    sims_w = [panic_window(shift_years(A_REAL, k)) for k in range(54)]
    out["panic_plus_minus_1"] = {
        "mean_worst_drawdown_a_windows": real_w,
        "median_of_54_phases": float(np.median(sims_w)),
        "rank_among_54_phases": int(sum(s < real_w - 1e-12 for s in sims_w) + 1),
    }

    # Does the trade's edge hold in both halves of history? (July execution)
    halves = {}
    for lo, hi in [(1876, 1950), (1951, 2026)]:
        m = (r.index.year >= lo) & (r.index.year <= hi)
        rr = r[m]
        pos = positions(r.index, C_REAL, B_REAL, 7)[m]
        s_real = score(rr, pos)
        s_bh = score(rr, np.ones(len(rr)))
        sims = [score(rr, positions(r.index, shift_years(C_REAL, kc), shift_years(B_REAL, kb), 7)[m])[1]
                for kb in range(27) for kc in range(27)]
        halves[f"{lo}-{hi}"] = {"card_sharpe": s_real[1], "card_cagr": s_real[0],
                                "buy_hold_sharpe": s_bh[1], "buy_hold_cagr": s_bh[0],
                                "rank_sharpe": int(sum(s > s_real[1] + 1e-12 for s in sims) + 1)}
    out["trade_halves_july"] = halves

    # forward-looking calls for the record
    out["calls_ahead"] = {"next_B_sell": [y for y in B_REAL if y >= 2026][:2],
                          "next_A_panic": [y for y in A_REAL if y >= 2026][:1],
                          "next_C_buy": [y for y in C_REAL if y >= 2026][:1]}
    with open("results.json", "w") as f:
        json.dump(out, f, indent=2, default=float)
    print(json.dumps(out, indent=2, default=float))


if __name__ == "__main__":
    main()
