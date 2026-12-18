# Using Oche

## Demonstration

Choose a fixture, then Individual, Combined or Match winner. The green bar in the header is the first player's M3 win probability. In the distribution chart green columns show M3. Expand the full table for small tails. Slide wide tables sideways. Change a line to see both probabilities and reciprocal fair odds. A blank price means zero mass. Lines reflect the archived numerical support.

Try James Wade and Niko Springer under Profiles, then choose chapter four of How it works. In chapter five compare 196 with 197. In chapter six select a saved match and step through each visit. Chapter seven uses the fixture selected on Forecasts. Performance defaults to mainstream fixtures. Prospective reporting is a dated status summary only.

## Local calculator

Choose two verified players, tournament, match date and scheduled format. Preview forecasts. The date defaults to today in UTC. Use the verified register spelling. Read the per-model assignment and coverage cards before saving.

Advanced settings starts closed. Automatic uses reviewed event evidence and the frozen selector. Unknown routes retain individual estimates. World Championship 2026/27 entrant evidence applies only within that edition. Other dated entries and first-day profiles do not carry forward automatically. Prior card evidence can block substitution. A missing player or route is not evidence of qualifier status.

Select None to suppress a route or individual to decline a representative. Manual routes need dated evidence and confirmation. An explicit representative must pass the same eligibility checks. Only M3 and C2 can apply a representative. Reset restores automatic choices and default model settings without clearing the fixture. Changing tournament or date clears manual player evidence. Defaults use the active snapshot, history strictly before the earlier of today and match date, unknown starter, 65,536 draws and a generated seed. Model comparisons default to M3, A2, D+X2 and M1 outside the World Championship. World Championship supports M3 alongside M1 only for extended best of five.

For prospective recording, enter the verified UTC time and confirm the schedule under Advanced before calculating. Date-only previews use a midnight placeholder and cannot be committed prospectively. Set a distinct fixture reference for repeat pairings on one date. A preview never writes to the ledger. Manual selections are preserved in the record and export.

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

### Verified player selection · 16.1

Only reviewed individual IDs appear. Names without sufficient corroboration stay out of the selector even if an archive contains matches. Do not substitute a similar spelling when a player is unavailable. Ask the custodian to review the original event, country and source register. Regenerate uncommitted previews after updating. Historical records retain their original IDs.

### Restarting after an update · 16.2.1

Use Launch.command and the new address it opens. Closing a browser tab alone does not restart the server. An older server can still hold a previous register in memory. If a version warning appears, stop that session and reopen the launcher. The form remains disabled until the verified register and snapshot choices load.

For optional phone access on a private installation with cloudflared installed, run the following from the repository root.

    .venv/bin/python -B Phone/share.py --12h

Confirm sharing only when ready. Cloudflare relays traffic. Use the fresh HTTPS address and single-use code displayed on your Mac. Keep them private. Stop sharing with Control-C. This uses a separate phone ledger. Keep any existing phone ledger in its original location and continue to use its original launcher. Never add private data to Git.

## Reading 16.3 results

Start typing either player's surname, then choose the full name. The other player's exact identity is excluded. Choose the tournament, confirm the date and select the scheduled format, including the deciding-set rule. Use Preview forecasts. The elapsed time is a running indicator, not an estimate of remaining time. Use a fresh address after updates.

The winner bar uses player order. M3 leads when supported, with M1 as benchmark. For each count panel choose a half-integer line to see both sides and fair odds. For example, over 3.5 means at least four. Open the full distribution to see the entire numerical support. Tables scroll within the panel. Decimal odds use unrounded event probabilities. No listed prices are executable quotes.

Combined totals use joint structural draws. Winning margin is the average absolute final score difference in legs or sets. A whitewash in set play means zero sets won by the losing player. Correct scores appear in A–B order. Open Player profiles to inspect historical coverage, prior shares and score-specific probabilities. The scoring example is conditional on 501 in a non-opening leg. Checkout probability varies by remaining score. The indicated 180 propensity is the historical input before visit context. An absent route does not identify a qualifier. Inspect the assignment for each model, especially after manual changes.

In advanced mode, explicitly choosing only individual models disables the winner, combined and match-score outputs. Unsupported models are not extrapolated. Automatic seeds vary between previews. Use an explicit seed with the same inputs, snapshot and model versions for repeatability.
