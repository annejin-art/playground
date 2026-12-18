# Writeup outline: NFL Big Data Bowl 2027

Limits: at most 2,000 words, fewer than 10 tables plus figures (plan: 5 figures and 2 tables), with an attached public notebook.
Judging weights: Football 30, Data Science 30, Writeup 20, Data Visualization 20.

## Title (chosen)
**Worth Four Games: What the Combine Sees in Receivers, and What It Misses**

Opening line of the abstract: *For a wide receiver's top speed, the entire Combine is worth about three to four regular-season games. For his burst and his brakes, it is worth less than one.*
Because the title promises a number, the hook must deliver the number in the first paragraph, then explain it.

## One-sentence thesis
For wide receivers, the Combine reliably measures top speed and almost nothing about change of speed. Burst and brakes, the qualities scouts call *sudden*, are stable individual traits on Sundays, yet the Combine cannot see them. A rookie's first game already tells you more about them than all of Indianapolis.

---

## 1. Hook: the word scouts love (~150 words)
- *Sudden* is the most valued adjective in WR scouting reports: the ability to stop and go. The Combine is where teams try to measure it (3-cone, shuttle, position drills).
- The belief we test: Combine movement data tells you who is sudden.
- Deliver the title's number up front: four games for top speed, less than one for starting and stopping. The rest of the piece earns it.
- **Fig 1**: two receivers' speed traces through a curl at the Combine and a hitch on Sunday. Same shape language, different stories.

## 2. Measuring sudden the same way in Indy and on Sunday (~300 words)
- Three traits, each defined identically in drills and games:
  - **Top speed**: max speed (40-yard dash vs the 90th percentile on GO routes).
  - **Burst**: speed 1.0 s after first movement (40-yard start vs GO route after the snap). Also the official 10-yard split.
  - **Brakes**: the first major deceleration, from a running max of at least 3 yd/s down 40% or more. Measured as mean deceleration, normalized for entry speed, body weight and route depth (curl and comeback drills vs HITCH routes).
- Data notes that matter: the `a` column is an unsigned magnitude, so signed deceleration is derived from speed. 10 Hz smoothing. Only 33 of 107 WRs ran the 3-cone (24 with tracking), which is why position route drills (about 100 WRs each) are the Combine brake source.
- **Fig 2**: anatomy of a braking event (entry speed, onset, minimum, brake time) annotated on one trace.

## 3. Finding 1: sudden is a real trait on Sundays (~150 words)
- Split-half reliability of player averages in games: burst 0.80, top speed 0.79, brakes 0.75 (regular season; burst and top speed to be recomputed).
- So the game side has a stable individual signal. Any Combine failure is not because there is nothing to find.

## 4. Finding 2: the Combine only sees top speed (~300 words)
- **Table 1**: for each trait, Combine reliability, game reliability, and Combine → game carryover.
  - Top speed: 0.87 / 0.79 / **0.58**
  - Burst (tracking): 0.35 / 0.80 / 0.00; official 10-yard split: n/a / 0.80 / 0.08
  - Brakes: 0.17 (curl vs comeback) / 0.75 / 0.07
- **Fig 3**: three small scatter plots side by side (Combine vs game for each trait). The visual contrast is the argument.
- Football reading: drills without defenders, run once or twice, cannot capture how a receiver starts and stops under game conditions.

## 5. Finding 3: worth four games (~300 words)
- Using a rookie's first N routes to predict the rest of his career, compared against the Combine.
- Top speed: game data ties the Combine by game 2 and clearly passes it by game 4 (10 GO routes: 0.53 vs 0.43).
- Burst and brakes: game data beats the Combine from game 1 (3 routes: 0.40 vs −0.02 for burst, 0.34 vs 0.10 for brakes).
- **Fig 4 (hero chart)**: predictive power vs games played, three panels, with the Combine as a horizontal band. The crossover point is the headline.
- Line to land: *For top speed the Combine is worth about four games. For burst and brakes it is worth less than one.*

## 6. Finding 4: more sudden is not simply better (~250 words)
- Receivers whose habitual stop is harder get less separation overall (58 WRs; rho = −0.30; t = −3.27 after controlling for slot share, deep-route share and game top speed).
- On individual HITCH snaps vs zone coverage, harder stops coincide with less separation (t = −6.9), while vs man the sign flips (interaction t = −2.9).
- Be explicit: the snap-level result is likely partly reverse causality (a receiver stops short because a zone defender is sitting there). Present it as a coaching consistency check ("throttle down vs zone, snap it off vs man"), not a causal claim.
- **Fig 5**: separation vs braking intensity, split by man and zone.

## 7. Trying to break it (~250 words)
- **Positive control**: the same per-snap variance test showed that even top speed is only 8–11% player-driven on a single snap. We dropped an earlier "96% situational" claim because of this. Carryover, not per-snap variance, is the discriminating test.
- Role confounds (slot vs outside, route mix), route depth, entry speed, body weight.
- Start-time detection sensitivity for Combine burst (threshold method vs alternatives). The official 10-yard split gives the same answer.
- Selection: longer holdouts keep only high-volume players. Report n at each step.

## 8. What teams should do (~200 words)
- Stop reading change-of-direction quality off Combine drills for receivers. Keep the 40 for top speed.
- Use rookie tracking: burst and brakes stabilize in about 6–7 games and beat the Combine from game 1.
- **Table 2 (traits only, not production)**: the misread board for 2023–2025 WR rookies, first 6 regular-season games vs the Combine, with percentiles computed on the same players. Share of rookies misplaced by more than 30 percentile points: top speed 28%, burst 47%, brakes 45%; a random pairing would give 49%. Add 3–4 named examples per side (only well-sampled players). See FINDINGS_v7_misread.md.
- Also state plainly that neither early-game traits nor the Combine predicted rest-of-rookie-season production (n≈48). The claim is about seeing the trait, not forecasting value.
- Suggestion to the Combine: more repetitions, and a standardized stop drill with tracked deceleration.

## 9. Limitations (~100 words)
- WRs only. No defender tracking (separation comes from the provided field). 3 seasons, at most about 100 players per test. Man/zone is a team-level label.

---

## Remaining analysis before writing
1. ~~Restrict game data to regular season~~ Done; all numbers above are regular season (see FINDINGS_v5_REG.md).
2. Team and QB controls for Finding 4.
3. Alternative start detection for Combine burst.
4. Build the Table 2 leaderboard (names from `players.csv`).
5. Produce Figs 1–5 and package everything into one public Kaggle notebook.

## Schedule (deadline Jan 6, 23:59 UTC)
- Dec 19–21: items 1–4.
- Dec 22–26: figures and notebook.
- Dec 27–Jan 2: write and edit (author writes, agent edits).
- Jan 3–5: final checks and submit. Do not leave it to Jan 6.
