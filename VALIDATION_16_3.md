# Oche 16.3 functional validation

18 December 2026 · Operational software checks only

## Findings

The original blank form arose when a running server returned old metadata to a newer page. The form now loads from the same release as its API, shows five inputs before metadata arrives and fails closed on incompatible data. The phone sign-in retains same-origin checks. All tests used freshly calculated previews. No live commitments or historical model comparisons were made.

## Browser checks

| Test | Observed result |
|---|---|
| Desktop, Players Championship, best of 11 legs, Littler vs Humphries | Four models, M3 winner 53.89% vs 46.11%, fair odds 1.86 and 2.17. M3 expected combined 180s 7.171. |
| Desktop, World Championship, best of five sets, extended deciding set, Humphries vs Arihara | Automatic Asian Tour evidence selected R4 for Arihara in M3. M1 retained individual history. M3 returned 6.752 combined 180s, 14.41 legs and 3.61 sets. |
| Same set fixture with individual override | Visible manual label. M3 returned 6.528 combined 180s and 13.05 legs. Expanded correct scores and exact checkout table rendered. |
| External Cloudflare URL, 390 × 844 browser viewport | One-use sign-in redirected to the phone desk. Metadata, history and forecast requests succeeded. Invalid name rejected, then Littler vs Humphries completed with all four models. M3 returned 53.94% and 7.166 combined. No page overflow. |
| Invalid inputs | Duplicate selection rejected on desktop. Unavailable player rejected on mobile. Both allowed a corrected preview. |

These are illustrative matchup configurations run through the live engine, without asserting that the matches were scheduled. Each structural preview used 65,536 draws. Independent default seeds produce small differences. The results do not establish predictive superiority. Mobile inspection used a browser viewport through the external HTTPS tunnel, not a physical handset. The tunnel was closed after testing.

## Numerical and installation checks

Compared the three desktop browser responses with displayed values, including winner probabilities and reciprocal odds, expected counts, duration, whitewash, assignments and an exact checkout example. Runtime checks cover mass, half-line complements, joint and marginal reconciliation, winner and correct-score agreement, legal targets and duration bounds. A temporary ledger accepted an overridden preview and blocked an unconfirmed prospective commitment. The original ledger was left untouched.

Fresh installation into an empty checkout on Apple Silicon used the existing Python environment and authorised private release. The installer rebuilt the native libraries and loaded 3,898 verified singles. The four-model fixture test and phone access tests passed. This was not an installation on a second Mac or a fresh download of Python dependencies.

## Coverage and limits

Of 128 World Championship entrants, 99 have verified operational route links. Twelve have a reviewed player ID but an unresolved entrant link, and 17 lack a verified selector link. A verified route is not sufficient for substitution. The frozen eligibility checks still apply. The local audit lists exceptions separately.

World Championship supports M3 for extended best of five only, with M1 on other supported rules. A2 and D+X2 are individual comparisons on their supported formats. M3 has no demonstrated statistically significant superiority over M1. Distributions retain finite model support and simulated zeroes may reflect sampling. The package requires separately authorised data, and an updated service requires a fresh launch.
