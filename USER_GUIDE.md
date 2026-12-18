# Using Oche

## Demonstration

Choose a fixture, then Individual, Combined or Match winner. The green bar in the header is the first player's M3 win probability. In the distribution chart green columns show M3. Expand the full table for small tails. Slide wide tables sideways. Change a line to see both probabilities and reciprocal fair odds. A blank price means zero mass. Lines reflect the archived numerical support.

Try James Wade and Niko Springer under Profiles, then choose chapter four of How it works. In chapter five compare 196 with 197. In chapter six select a saved match and step through each visit. Chapter seven uses the fixture selected on Forecasts. Performance defaults to mainstream fixtures. Prospective reporting is a dated status summary only.

## Local calculator

Select exact IDs rather than relying on name matches. Confirm competition, scheduled rules, round in the fixture reference, UTC start, exclusive history cutoff and starter. Unverified routes stay blank. Enter dated source evidence for supported entrants. Keep the starter unknown for M3. Use 65,536 draws and a recorded seed for a reproducible run. World Championship support for M3 requires extended BO5. Select M1 alone on other supported World rules. Never force a disabled model.

C3 is the internal key for M3. Preview before committing. The first M3 draw is recorded during the native run and can be stepped through. Check warnings, profiles, and assignment. Import quotes manually or via CSV or JSON with source, captured, market, line, selection, rule and odds. Match both sides by source, time and line. Normalised probabilities require all outcomes. Differences do not demonstrate profitability.

Confirm timing before prospective commitment. Record changes through a linked correction. Keep complete ledger exports private. A planned start cannot certify actual start. Review actual start evidence before treating a result as prospective.

## Batch and results

Copy configs/preview.example into a private JSON Lines file, one object per fixture. Replace all example fields, verify both identities and rules, then set scheduleConfirmed true. Select C3 for M3. Run from the repository root with a new output filename.

    mkdir -p exports
    .venv/bin/python -B scripts/ops.py preview private/fixtures.jsonl exports/batch.jsonl

Each output has models keyed by name, players in A/B order, pmf indexed from zero, joint triples [A,B,mass] where supported, a winner vector, seed and cutoff. Batch preview makes no commitments. Use the desk for each independently verified commitment.

For a legitimately completed result copy configs/result.example, specify the committed forecast ID and fixture, both IDs in forecast order, winner 0 for A or 1 for B, all maximums, scoring visits, legs, completion time and verified source. After independent review run

    .venv/bin/python -B scripts/ops.py settle private/results.jsonl exports/scores.jsonl

This appends to the private results chain. Use parent result ID and reason for corrections. Output contains the two player score records followed by combined and winner scores where supported. These are operational summaries, with the original evaluation helper's count smoothing. They do not replace the approved prospective evaluation protocol. If interrupted check already written rows before restarting. Never submit ambiguous or abandoned matches.
