# Math layer benchmark for PrimeChain Next

A first measurement of the candidates for the deterministic math layer: extra mathematics that each block must carry, hard to find and easy to check, so that the pace of blocks comes from work the chain can verify instead of from a clock.

The question for each candidate is the same:

1. How long does the proposer need to find the work for one block?
2. How long does every other validator, and every node syncing later, need to check it?
3. How big is the certificate?
4. How steady is the cost from one block to the next, since the number of items per block is meant to be the lever?

Everything here is Python on PARI/GP (cypari2), single core, on a small cloud machine. Absolute times will differ on validator hardware; the ratios are the point.

## Candidates as implemented

| | Work per block | Certificate | Verification |
|---|---|---|---|
| C1 | A primitive element of GF(p^k) for the closing prime p and k = 1..K | the element and the factorization of p^k − 1 | primality of the factors, product check, one exponentiation per prime factor |
| C2 | Curves y² = x³ + ax + b chosen from the previous block hash until M distinct traces (isogeny classes) are found | curve index, trace, a point, and the factorization of the group order | point on curve, [N]P = O, order of P leaves one multiple of it in the Hasse interval |
| C3 | Class groups of M imaginary quadratic fields with discriminants of a fixed size chosen from the previous block hash | discriminant, class number, group structure | recompute (no short certificate for a class number is known) |
| C4 | An ECPP primality certificate for a large prime chosen from the previous block hash | the ECPP chain | PARI primecertisvalid |

The previous block hash is a stand-in (SHA-256 of the previous prime). Blocks are consecutive primes, as on the chain. Every certificate in every run verified.

## Result 1: tied to the chain's own prime, the work is too small to slow anything

The chain's primes are small: prime 3,000,029 is block 216,818, which testnet 4 reaches in about 1.7 days at 0.66 s per block, and prime 10⁹ is about 51 million blocks away, roughly one year at that pace. At these sizes, work defined on the block's own prime costs milliseconds (30 blocks each, median per block):

| Closing prime | C1 find (K = 6) | C1 verify | C2 find (M = 16) | C2 verify | C3 find (60 bit) | C3 verify |
|---|---|---|---|---|---|---|
| 3 × 10⁶ (testnet 4 today) | 2.1 ms | 0.9 ms | 0.7 ms | 1.0 ms | 14 ms | 14 ms |
| 10⁹ (about a year) | 11.8 ms | 1.3 ms | 1.6 ms | 1.2 ms | 15 ms | 15 ms |
| 10¹² | 103 ms | 4.1 ms | 7.1 ms | 1.7 ms | 16 ms | 14 ms |

To slow blocks from 0.66 s to a target such as 7.5 s, each block needs about 7 s of work. The size of the work therefore has to be set by the protocol (a field size, a degree, a discriminant size), not inherited from the block's prime, which also keeps the cost from drifting as the chain grows.

## Result 2: the candidates differ most in how cheap they are to check

With the size set by a parameter (10 blocks each, median per block):

| Candidate and lever | Find | Verify | Find / verify | Max / median find | Certificate |
|---|---|---|---|---|---|
| C1, K = 8 | 19 ms | 2.1 ms | 9 | 4.2 | 306 B |
| C1, K = 12 | 553 ms | 7.5 ms | 73 | 9.6 | 622 B |
| C2, 4 classes over a 64 bit prime | 850 ms | 0.7 ms | 1,157 | 1.14 | 157 B |
| C2, 4 classes over a 128 bit prime | 2,814 ms | 3.6 ms | 788 | 1.11 | 272 B |
| C2, 4 classes over a 192 bit prime | 8,361 ms | 6.4 ms | 1,313 | 1.12 | 387 B |
| C3, 80 bit discriminant | 99 ms | 100 ms | 1.0 | 2.5 | 21 B |
| C3, 100 bit discriminant | 361 ms | 364 ms | 1.0 | 5.7 | 27 B |
| C4, 256 bit prime | 83 ms | 3.2 ms | 26 | 1.6 | about 690 B |
| C4, 512 bit prime | 378 ms | 21 ms | 18 | 1.4 | about 3.2 KB |

For C2, the prime the curves live over is chosen from the previous block hash at the given size.

What this means:

1. C3 has no asymmetry. A class number has no short certificate, so every validator recomputes the proposer's work, and the PARI method used is conditional on GRH; an unconditional proof costs far more. The brake is paid again by every validator on every block, and again by every node that syncs from genesis.
2. C1 becomes asymmetric at higher degree, but its cost is factoring p^k − 1, which is unpredictable: at K = 12 the slowest block took almost ten times the median. A lever that jumps like this gives an unsteady pace.
3. C2 over a protocol sized prime is the clear winner on these measurements: point counting is expensive while checking a point and its order is cheap, so verification is about a thousand times faster than finding, the cost barely moves between blocks (slowest within 14% of the median), and the certificate stays under 400 bytes for four classes.
4. C4 sits in between: a real asymmetry of 14 to 26 times, steady, and the output (a proof that a large number is prime) has some lasting value.

## Why the asymmetry matters: sync cost

At 7.5 s per block a year is about 4.2 million blocks. If each block carries about 7 s of work:

- With C2 at 128 bits, about 10 classes per block, a node checking a year of blocks spends about 10 hours of CPU on the math layer.
- With C3, checking means redoing it: about 330 days of CPU for one year of chain.

A fresh validator or explorer has to be able to catch up, so a candidate without a cheap check fails here no matter how good its output is.

## Points for the design

1. Hardware still sets the pace. The work per block is fixed, but the time to do it depends on the proposer's machine, and the items are independent, so more cores finish sooner. The pace then follows the proposers' hardware rather than their clocks. The vote on the number of items still has to follow measurement, and a slow validator makes its own blocks slow.
2. Seeding from the previous block hash prevents precomputation and grinding, because the work for height h cannot start before block h − 1 is decided.
3. The rings layer already checks quadratic fields: field certificates, class number one, generators of primes. C3 overlaps with it; any class group work should reuse that checking code rather than add a second one.
4. Usefulness: C2's output (point counts of random curves) is modest as a public record. A combination may work best: C2 style work as the brake, because it is cheap to check and steady, and C4 style prime certificates where a lasting record is wanted.

## C5: elliptic curves over Q by conductor

The design proposed for the brake: the previous block hash picks a window of conductors above 500,000, where Cremona's complete tables end (2,164,259 isogeny classes below 500,000), and the block carries n new isogeny classes with conductor in that window.

Method (conductor.py):

- Window start W = 500,000 + (seed mod 4,500,000), so windows fall between 0.5 and 5 million. Widths of 1,000 and 10,000 were tested, 12 windows each, with a budget of 60 s per block.
- Find: Weierstrass models with a1, a3 in {0, 1} and a2 in {−1, 0, 1}, in shells of growing |a4|, keeping models whose discriminant is at most 64 times the top of the window; conductor by Tate's algorithm (PARI ellglobalred); the isogeny class (ellisomat) is named by its smallest minimal model; repeat until n distinct classes are found.
- Check, per class: the carried model is minimal, its conductor is in the window, and the full isogeny class has the carried size with every member of that conductor.
- Each block runs in a fresh process.

This search finds classes that have a model with small coefficients first. It is one reasonable method, and a proposer may use any other.

Find time to reach n classes (12 windows per width):

| Width | n = 16 | n = 64 | n = 256 | Classes found in 60 s |
|---|---|---|---|---|
| 1,000 | median 3.5 s (1.1 to 6.3) | median 16.9 s (4.4 to 20.9) | none of 12 | 111 to 210 |
| 10,000 | median 0.38 s (0.10 to 0.71) | median 1.4 s (0.44 to 2.2) | median 6.0 s (1.6 to 9.6) | 256 in all 12 |

Check: median 0.026 ms per class (90th percentile 0.032 ms, slowest 0.3 ms over 4,990 classes). The carried model is about 6 to 7 bytes. 99% of the classes found have a single curve.

Answers to the two questions:

1. Steadiness and window width. No window stalled at width 10,000 for n = 256, but a width of 1,000 cannot supply 256 classes within a minute. From window to window the find time varies about 5 to 7 times, and most of that follows the window's position: the time grows about in proportion to W (log slope 0.9 at width 1,000 and 1.0 at width 10,000). A window near 0.8 million is about five times cheaper than one near 4.5 million.
2. Checking against C2. Per class, the conductor check (0.026 ms) is cheaper than the C2 check at 128 bits (about 0.9 ms), but one C2 class takes much longer to find, so per block the two are close. A block of about 7 s needs roughly 300 conductor classes (width 10,000); checking them takes about 8 ms, and a year of chain at 7.5 s per block about 9 hours, against about 10 hours for C2.

What the numbers raise:

1. The supply of classes runs out fast. 300 classes per block and 4.2 million blocks a year is about 1.26 billion new classes a year, nearly 600 times the 2,164,259 classes below 500,000. A window range fixed at 0.5 to 5 million would be used up within days, so the range has to climb with height. Since the find time grows about in proportion to W, the brake would then tighten as the chain ages, and n would need regular votes downward.
2. Newness needs a growing index. To check that a class is new, every validator needs the set of all classes recorded so far: about 1.26 billion entries a year at this rate.
3. Not everything above 500,000 is new to LMFDB. LMFDB holds all curves of prime conductor up to 300,000,000 and all curves with 7 smooth conductor ([LMFDB completeness](https://www.lmfdb.org/EllipticCurve/Q/Completeness)). In these runs 3 to 5% of the classes found had a prime conductor, so the rule should exclude prime conductors, or define new as new to the chain.
4. A record of easy classes. The search returns the classes with small models first. These are real new records, but a window is not completely tabulated; a complete list for a conductor needs modular symbols, at much higher cost.

## C6: isogeny classes of prime conductor

The variant: few expensive classes instead of many cheap ones, using windows of prime conductors above 300,000,000, where LMFDB's own tables end.

First, a point on newness. LMFDB also distributes the Stein–Watkins data set, which holds 11,372,286 isogeny classes of prime conductor up to 10¹⁰ ([LMFDB](https://www.lmfdb.org/EllipticCurve/Q/stein-watkins)) and is expected to be nearly exhaustive there, and Bennett and Rechnitzer report 435,893,911 curves of prime conductor up to 10¹², likely complete (cited in [arXiv 1602.01894](https://arxiv.org/abs/1602.01894)). Classes that are new to the world therefore start above 10¹².

Method (prime_conductor.py and c/primegen.c):

- A model whose discriminant is ±p with p prime is minimal and has conductor p. For each head (a1, a2, a3) and each a4 in growing shells, the discriminant is a quadratic in a6, so the search solves for the a6 that put |Δ| in the window instead of scanning. It is written in C; each hit is named by its isogeny class in PARI.
- Floors 3 × 10⁸, 10¹⁰, 10¹² and 10¹⁴; window start W = floor + (seed mod floor); widths 1,000, 10,000 and 100,000; 8 windows each; a budget of 12 s per window, enough for most windows to run dry.
- Check as for C5, plus primality of the conductor.

Classes found per window and find times (8 windows each):

| Floor | Width | Classes in window (min, median, max) | Time for n = 8 (median, max) | Time until the window runs dry (median) | Check per class |
|---|---|---|---|---|---|
| 3 × 10⁸ | 100,000 | 145, 178, 181 | 2.1 ms, 2.5 ms | 8.5 s | 0.05 ms |
| 3 × 10⁸ | 10,000 | 12, 17.5, 24 | 5.3 ms, 22 ms | 0.57 s | 0.06 ms |
| 10¹⁰ | 100,000 | 70, 81.5, 98 | 4.4 ms, 6.7 ms | 5.1 s | 0.05 ms |
| 10¹⁰ | 10,000 | 5, 10, 13 | 54 ms, 107 ms (6 of 8 windows) | 0.54 s | 0.07 ms |
| 10¹² | 100,000 | 21, 33, 46 | 35 ms, 59 ms | 4.3 s | 0.07 ms |
| 10¹² | 10,000 | 1, 4.5, 7 | none reach 8 | 0.43 s | 0.09 ms |
| 10¹⁴ | 100,000 | 9, 13.5, 14 | 0.46 s, 1.25 s | 4.1 s | 0.13 ms |

At width 1,000 most windows hold zero to three classes at every floor.

The search finds nearly every class in a window. The counts match the density expected from the Stein–Watkins and Bennett–Rechnitzer totals: about 170 per 100,000 near 4.5 × 10⁸, 81 near 1.5 × 10¹⁰ and 32 near 1.5 × 10¹². Small models of prime discriminant are exactly what those surveys enumerated.

Answers to the three questions:

1. Find time per class and steadiness. The first classes in a window cost milliseconds; the cost only rises for the last few classes in the window, and then the window runs dry. Find time is set by how many classes the window holds, not by search effort, and that number varies a lot between windows (1 to 7 at width 10,000 above 10¹²).
2. Smallest n and width for a 7 s block with no stalls. None found. Whenever n is safely below the window's supply, the block takes milliseconds (at 10¹², width 100,000: n = 16 succeeded in all 8 windows, median 57 ms, slowest 0.46 s). As n approaches the supply, some windows stall: n = 32 failed in three of eight windows there, which held only 21, 22 and 30 classes. No setting gave seconds of steady work.
3. Growth with the floor. Per class the find time grows (n = 8 at width 100,000: 2.1 ms, 4.4 ms, 35 ms, 0.46 s from 3 × 10⁸ to 10¹⁴) while the supply per window shrinks (178, 82, 33, 14). The check grows little (0.05 ms to 0.13 ms).

What this suggests: prime conductor classes are good content but not a brake. Above 10¹² they are new to the world, a block can carry a few of them for milliseconds of work and about 0.1 ms of checking each, and the newness index stays small: 8 classes per block is about 34 million a year, while the octave from 10¹² to 2 × 10¹² holds roughly 300 million classes. Like the class group of Q(√−p), they can sit next to a brake, and C2 remains the steady, asymmetric candidate for the brake itself.

## The class group of Q(√−p) as content

This is a different object from C3: the class group of the field for the block's own closing prime p, checked unconditionally by counting reduced forms. A plain C count (c/forms.c, one core) gives:

| p | Discriminant | h | Count time |
|---|---|---|---|
| 3,000,017 | −12,000,068 | 1,292 | 5.3 ms |
| 70,000,027 | −70,000,027 | 1,187 | 31 ms |
| 1,000,000,007 | −1,000,000,007 | 26,629 | 439 ms |
| 1,000,000,009 | −4,000,000,036 | 19,588 | 1,757 ms |

All class numbers match PARI's qfbclassno. Today the check takes milliseconds, as expected. With this simple count, the cost grows in proportion to the discriminant, so it follows the frontier: summed over the first year at 7.5 s per block (frontier from about 3 million to about 75 million) it comes to about 49 hours, with about 83 ms per block by the end of that year. A count that grows more slowly with the discriminant would keep this small for longer.

## C2 checker in C++ (cpp/)

A first C++ checker for C2, written to sit next to the certificate code in PrimeChain Next (next/include/primechain_next/curvework.hpp and next/src/curvework.cpp); small stand-ins for numbers.hpp and crypto.hpp let it build here on its own.

A block carries n items. Each names a curve by its index (coefficients from the previous block hash), its trace t, a point P and the factorization of N = q + 1 − t. The check: P is on the curve, the factors are prime (deterministic BPSW) and multiply to N, [N]P = O, and the order of P has exactly one multiple in the Hasse interval. Traces must differ within a block.

Tests: BPSW against base 2 and Lucas pseudoprimes; PARI generated vectors at 32 to 192 bits accepted (gen_vectors.py); ten kinds of tampering refused. Check time per item on one core, first version without low level tuning:

| Field size | Check per item |
|---|---|
| 64 bits | 0.33 ms |
| 128 bits | 0.86 ms |
| 192 bits | 1.92 ms |

```
cd cpp && make test && make bench
```

## Next steps I can take

1. Move the C2 check into C++ next to the existing certificate code, to get validator grade verification times.
2. Measure on validator class hardware, single core and all cores, to see how much the pace depends on the machine.
3. Draft the block format: where the math items sit, how the seed is defined, and the parameter for the number of items.

## Reproduce

```
pip install cypari2
python3 bench.py --scales 3000000,1000000000,1000000000000 --blocks 30 --K 6 --M2 16 --M3 1 --bits 60
python3 sweep.py 10
python3 ecpp.py 8
python3 conductor.py --windows 12 --widths 1000,10000 --n 256 --budget 60
python3 analyze_conductor.py
gcc -O3 -o c/primegen c/primegen.c -lm
python3 prime_conductor.py --floors 300000000,10000000000,1000000000000,100000000000000 --widths 100000,10000,1000 --windows 8 --n 100000 --budget 12
python3 analyze_prime.py
gcc -O3 -o c/forms c/forms.c -lm && ./c/forms 3000017 3
```

Raw numbers: results.json, sweep.json, ecpp.json, conductor.jsonl, conductor_summary.json, prime_conductor.jsonl, prime_conductor_summary.json.
