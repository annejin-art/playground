# Worth Four Games: What the Combine Sees in Receivers, and What It Misses

**For a wide receiver's top speed, the entire Combine is worth about four regular-season games. For his burst and his brakes, it is worth less than one.**

## The word scouts love

Read enough wide receiver reports and one adjective keeps coming back: *sudden*. A sudden receiver gets to full speed in a blink and stops on a dime. It is the trait that wins at the top of a route, and it is the trait the Combine is supposed to help teams see, through the shuttle, the three-cone, and a full afternoon of position drills.

This project tests that promise with the tracking data from both sides of the draft. We follow 107 receivers from their Combine drills into three regular seasons of NFL tracking, and we ask a simple question of each part of *sudden*: does what the Combine measured show up on Sundays?

The short answer is that the Combine sees straight-line speed clearly. It barely sees starting and stopping at all. A rookie's first game already tells you more about those two traits than everything recorded in Indianapolis.

## Measuring sudden the same way in Indianapolis and on Sunday

Comparing a drill to a game only works if both are measured with the same ruler. We split *sudden* into three traits and defined each one identically on both sides.

| | At the Combine | On Sundays |
|---|---|---|
| **Top speed** | max speed in the 40-yard dash | 90th percentile of max speed on GO routes |
| **Burst** | official 10-yard split | speed 1.0 s after the snap on GO routes |
| **Brakes** | first major stop in the curl and comeback drills | first major stop on HITCH routes |

A *stop* is the first moment speed falls at least 40% below its running peak, from a peak of at least 3 yards per second. We score it by average deceleration across the brake window, adjusted for entry speed and body weight, plus route depth in games. Two data details shaped this. The provided acceleration column is an unsigned magnitude, so it cannot tell braking from speeding up; we derived signed deceleration from speed itself. And only 33 of the 107 receivers ran the three-cone, so the route drills, which nearly every receiver ran, are the Combine's real record of how they stop.

![Fig 1](notebook/figures/fig1_anatomy.png)
*Fig 1. The same measurement applied to Puka Nacua's curl drill at the Combine and to one of his hitch routes on Sunday.*

## Finding 1: sudden is real on Sundays

Before blaming the Combine, we checked that there is something to find. Splitting each player's snaps into alternating halves, the two halves agree strongly: reliability is 0.84 for top speed, 0.90 for burst, and 0.69 for brakes. On Sundays, burst and brakes are stable individual traits. Scouts are not imagining them.

## Finding 2: the Combine only sees top speed

**Table 1. What the Combine measures, and whether it carries over**

| Trait | Combine score reliability | Game reliability | Combine to game carryover (Spearman) |
|---|---|---|---|
| Top speed | 0.93 | 0.84 | **+0.58** (n = 65, p < 0.001) |
| Burst | 0.50 (tracking) | 0.90 | **−0.07** (n = 66, p = 0.56) |
| Brakes | 0.29 | 0.69 | **+0.06** (n = 54, p = 0.66) |

Top speed carries over cleanly. Burst and brakes do not carry over at all, even though both are steady traits in games. Fig 2 shows the difference at a glance: the top speed points climb the diagonal, while the other two panels are a cloud.

![Fig 2](notebook/figures/fig2_carryover.png)
*Fig 2. Combine percentile against game percentile for each trait.*

The football reading is not mysterious. A 40-yard dash from a set start on an empty track is a different movement from a release off the line with a corner in your face. A curl drill run once, with nobody covering you, says little about how a receiver throttles down when there is a zone defender to read.

## Finding 3: worth four games

If the Combine cannot see these traits, how quickly can a team see them some other way? We lined up each receiver's routes in time order, used his first N routes to predict his average over all his later routes, and compared that against the Combine's prediction for the same players.

![Fig 3](notebook/figures/fig3_worth_four_games.png)
*Fig 3. Predictive power of early rookie data (colored) against the entire Combine (dashed), by games played.*

For top speed, the Combine holds its own for a while. Rookie data ties it by game 2 (0.41 against 0.42) and passes it by game 4 (0.53 against 0.43). For burst, rookie data wins from the first game (0.40 against −0.02). For brakes, it wins by the second game (0.34 against 0.10). By midseason, early data predicts the rest of a career at around 0.6 to 0.7 for all three traits.

## Trying to break it

A finding this clean deserves suspicion, so we built three counterfactual worlds and asked what the data would look like in each.

**A world with no traits at all.** We shuffled player identities across snaps, so nothing individual remains. Our early-versus-late method then finds nothing, staying within about ±0.33 at most. The real values of 0.52, 0.58 and 0.46 sit far outside that band, so the traits are not an artifact of the method.

**A world with unlimited Combine reps.** Correcting for measurement noise on both sides, top speed's underlying link is 0.66 (95% CI 0.45 to 0.82). Burst's is −0.05 (−0.40 to 0.31). That matters: even if a receiver ran the 40 a hundred times, its start would still not measure game burst. The drill measures a different movement. For brakes the interval is too wide to call (−0.43 to 0.73).

**A world where the thesis is false.** Suppose the Combine saw burst and brakes as well as it sees speed, with a true link of 0.66, measured with the Combine's actual reliability. We simulated 10,000 draft classes in that world.

![Fig 4](notebook/figures/fig5_counterfactual.png)
*Fig 4. Carryover we would expect if the Combine could see sudden, against what we observed.*

In that world, burst carryover should land near 0.43. Ours was −0.03, which happened in 1 of 10,000 simulations. For brakes, the expected value is 0.28 and ours was 0.06, which happened about 1 time in 20. Burst is settled. Brakes are consistent with the thesis but not settled, mostly because the Combine's brake score is so noisy to begin with.

We also checked that the burst result does not hinge on how a dash start is detected (start thresholds of 0.5, 1.0 and 2.0 yards per second give carryover of −0.03, +0.02 and +0.01), and that every number holds on regular-season games alone.

## Finding 4: more sudden is not simply better

It is tempting to assume that the harder a receiver can stop, the better. The data pushes back.

On hitch routes against zone coverage, the hardest stops come with the least separation at the throw: each extra yard per second squared of peak deceleration costs about a quarter of a yard (t = −6.5, 2,493 snaps, player fixed effects). Against man coverage the sign flips to slightly positive and is not significant (t = +1.2, 652 snaps), and the difference between the two is clear (t = −2.9). This matches an old coaching line: snap it off against man, settle into the window against zone.

![Fig 5](notebook/figures/fig4_coverage.png)
*Fig 5. Separation at the throw by braking intensity on hitch routes.*

We do not read this snap-level result as cause and effect. A receiver's habitual braking style, estimated from his other snaps, does not predict separation on a given snap (t = +0.38). Part of the pattern is likely the defense causing the stop rather than the stop causing the coverage. But at the player level, the habit itself still looks costly. Receivers who brake hardest on average get less separation across all routes (Spearman −0.25, 58 players). That holds after controlling for slot share, deep-route share and top speed (t = −2.79) and after adding team-season effects, which absorb most quarterback and scheme differences (t = −2.68).

## What teams should do

**Table 2. How often the Combine misplaces a rookie by more than 30 percentile points (first six games, 2023 to 2025 classes)**

| Trait | Rookies | Off by more than 30 points | Random pairing would give |
|---|---|---|---|
| Top speed | 57 | 28% | 49% |
| Burst | 58 | **47%** | 49% |
| Brakes | 49 | **45%** | 49% |

On burst and brakes, the Combine's ranking of a rookie class is about as informative as a coin flip. The misses cut both ways. Ricky Pearsall ranked in the 9th percentile on the 10-yard split and the 83rd percentile for game burst; Brian Thomas Jr. went from the 89th to the 14th. On brakes, Tank Dell went from the 16th percentile to the 96th, and Ladd McConkey from the 18th to the 92nd. These are percentiles of traits, not grades. A high brake percentile means a harder stopper, which Finding 4 suggests is not automatically good.

Three practical moves follow.

1. **Keep the 40, and trust it for what it is.** Tracked max speed is reliable (0.93) and carries over (0.58). It is the one movement trait the Combine sees well.
2. **Stop reading suddenness off the drills.** The 40's start measures a different movement than a release, no matter how many times it is run. The brake drills are so noisy that, by the Spearman-Brown formula, a receiver would need about 20 stop reps to reach 0.8 reliability. Neither problem is fixed by watching more closely.
3. **Watch the first month instead.** Burst and brakes stabilize within about six games of rookie tracking and beat the Combine from the first game. For player evaluation, a team's own September film is the better Combine.

## Limitations

This study covers wide receivers only. Game tracking includes only the rookies in the dataset, not defenders, so separation comes from the provided field rather than from our own geometry. Man and zone labels describe the team's coverage, not the specific defender. Samples are modest, with at most about 65 players per comparison. Neither early game traits nor the Combine predicted rest-of-rookie-season production (yards or targets per route, about 48 players), so our claim is about seeing a trait, not forecasting a career.

*All numbers, tables and figures are reproduced end to end in the attached notebook.*
