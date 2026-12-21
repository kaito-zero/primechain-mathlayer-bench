#pragma once
// Math layer draft, candidate C2: elliptic curve isogeny classes over a prime field chosen by the
// previous block hash. See github.com/kaito-zero/primechain-mathlayer-bench for the measurements.
//
// The seed (the previous block hash) fixes a prime q of `bits` bits and an endless list of curves
// y^2 = x^3 + a x + b over F_q, one per index. A block carries `count` items. Each item names a
// curve by its index and gives its trace t, a point P and the factorization of N = q + 1 - t.
// Finding an item means counting points on a curve (expensive); checking it costs a few scalar
// multiplications:
//   1. P is on curve(index);
//   2. the factors are prime and multiply to N;
//   3. [N]P = O, and the order of P, worked out from the factorization, has exactly one multiple
//      in the Hasse interval [q + 1 - 2 sqrt(q), q + 1 + 2 sqrt(q)], which is then N.
// The traces in one block must be distinct (distinct isogeny classes over F_q).
//
// Primality here is the deterministic BPSW test (strong base 2 plus strong Lucas with Selfridge
// parameters). No composite is known to pass it, and every validator computes the same answer.
#include "primechain_next/numbers.hpp"

#include <array>
#include <cstdint>
#include <string>
#include <vector>

namespace primechain::next::curvework {

using Seed = std::array<std::uint8_t, 32>;

struct Factor {
    Integer prime;
    std::uint32_t exponent{1};
};

struct Item {
    std::uint64_t index{0};
    Integer trace;            // stored as |t|; the sign is traceNegative
    bool traceNegative{false};
    Integer x, y;             // the point P
    std::vector<Factor> factors;  // N = q + 1 - t, primes strictly ascending
};

struct Params {
    unsigned bits{128};       // size of the field prime q (32 to 512)
    std::uint32_t count{4};   // items per block
};

// Deterministic BPSW primality test.
bool isProbablePrime(const Integer& n);
// The field prime for a seed: the least BPSW prime >= (H mod 2^bits) | 2^(bits-1).
Integer fieldPrime(const Seed& seed, unsigned bits);
// The curve with this index: a and b in [0, q).
void curveCoefficients(const Seed& seed, std::uint64_t index, const Integer& q, Integer& a, Integer& b);

// Checks one item against q; error names the first failed condition.
bool checkItem(const Seed& seed, const Integer& q, const Item& item, std::string& error);
// Checks a whole block's items: count, distinct indices, distinct traces, every item.
bool checkBlock(const Seed& seed, const Params& params, const std::vector<Item>& items, std::string& error);

}  // namespace primechain::next::curvework
