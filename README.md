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
```

Raw numbers: results.json, sweep.json, ecpp.json.
