# Proof of Pattern, Episode 4: The Benner Cycle

Data and code for Proof of Pattern, Test 04.

**Claim tested:** the "Periods When to Make Money" card (Samuel Benner, 1875, and a similar card from George Tritch's hardware company in Denver) can time the U.S. stock market. It lists panic years (A), years to sell (B) and years to buy (C).

**Verdict: NOISE.**

- Trading the card (buy in C years, sell in B years, cash in between) turned $1 in 1876 into about $2,900 after inflation. Just holding stocks turned it into about $27,000.
- Adjusted for risk, the card is slightly ahead of buy and hold (Sharpe 0.34 vs 0.33), but 124 of 729 shifted copies of the card do at least as well. That's the top 17%, not the top 5%.
- The card's panic years were calmer than a typical year (average worst drop 5.5% vs 10.5%). They rank 52nd of 54 possible shifts. None of the 10 worst years since 1876 is a panic year on the card.

## What's here

| File | What it is |
| --- | --- |
| `data/sp500.csv` | Monthly S&P composite since 1871 (Robert Shiller's data, via the datasets/s-and-p-500 repository) |
| `benner_test.py` | The test |
| `results.json` | The numbers used in the episode |

## The method

1. **The card.** Each row repeats fixed gaps: A every 18, 20, 16 years; B every 9, 10, 8; C every 7, 11, 9. Anchored on the widely shared card (A 1927, B 1926, C 1924). Years before 1924 come from running the same rhythm backward; this gives 1873 and 1891 as panic years, as in Benner's book.
2. **Out of sample only.** Scoring starts in 1876, after the rhythm was in print.
3. **Returns.** Monthly total return (price plus dividends), adjusted for inflation with the CPI. Cash earns the long-term interest rate, which flatters the card slightly.
4. **Trade test.** In stocks from each C year to the next B year, in cash from each B year to the next C year. Trades happen in July (headline), with January and December as checks.
5. **Baseline.** Every other phase of the same rhythms: same gaps, same number of signals, shifted in time. 27 × 27 = 729 buy/sell cards. If Benner's dates were special, his card should rank near the top. Signal threshold: top 5%.
6. **Panic test.** For each year, the worst fall from the previous high inside that year (monthly prices). The panic row is compared with all 54 of its possible shifts, then again with a year of slack either side.

## Results

| Trade month | Card real return / yr | Card Sharpe | Rank of 729 | Shifted cards doing better |
| --- | --- | --- | --- | --- |
| January | 4.9% | 0.30 | 184 | 25% |
| July (headline) | 5.4% | 0.34 | 124 | 17% |
| December | 5.5% | 0.36 | 93 | 13% |

Buy and hold: 7.0% a year after inflation, Sharpe 0.33. The card is in stocks about 34% of the time.

By half: 1876–1950, the card ranks 200th of 729; 1951–2026, 78th of 729.

| Panic test | Card | Typical | Rank of 54 |
| --- | --- | --- | --- |
| Worst drop inside panic years | 5.5% | 10.5% (all years) | 52 |
| Worst year within ±1 year of each panic year | 15.7% | 18.8% (median shift) | 42 |

Three rows together leave 71% of all years within one year of some date on the card, which is why almost every crash seems to have a card year nearby.

## Open calls, logged December 2026

The card's next dates: **sell 2026, buy 2032, panic 2035.** We'll check them as they arrive.

## Run it yourself

```
pip install numpy pandas
python benner_test.py
```

It reads `data/sp500.csv` and writes `results.json`. There's no randomness; every shift is tested.

## Caveats

- Different versions of the card circulate, and a 1933 newspaper version moved some dates. This tests the widely shared 1924–2059 card and its rhythm.
- Benner wrote about pig iron, hogs and corn, not stocks. This tests the stock-market claim the card is shared with today.
- Shiller's monthly prices are monthly averages, so the sharpest intramonth drops are understated for every year alike.
- Not investment advice.

## License

MIT License. Copyright (c) 2026 MWK LLC. See `LICENSE`.
