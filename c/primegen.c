/* Search for elliptic curves y^2 + a1 xy + a3 y = x^3 + a2 x^2 + a4 x + a6 whose discriminant
   is +-p with p prime in [W, W + w). Such a model is minimal and has prime conductor p.
   For each head (a1, a2, a3) and each a4 in shells 0, 1, -1, 2, -2, ..., the discriminant is a
   quadratic in a6:  D(a6) = -432 a6^2 + B a6 + C, so the a6 with |D| in the window are found
   by solving the quadratic instead of scanning.
   Prints one line per hit as soon as it is found: a1 a2 a3 a4 a6 D
   usage: primegen W w Amax                                                     */
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
typedef __int128 i128;
typedef unsigned __int128 u128;
typedef unsigned long long u64;

static u64 mulmod(u64 a, u64 b, u64 m) { return (u128)a * b % m; }
static u64 powmod(u64 a, u64 e, u64 m) { u64 r = 1; a %= m; while (e) { if (e & 1) r = mulmod(r, a, m); a = mulmod(a, a, m); e >>= 1; } return r; }
static int is_prime(u64 n) {
  if (n < 2) return 0;
  static const u64 sp[] = {2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37};
  for (int i = 0; i < 12; i++) { if (n % sp[i] == 0) return n == sp[i]; }
  u64 d = n - 1; int s = 0; while (!(d & 1)) { d >>= 1; s++; }
  for (int i = 0; i < 12; i++) {
    u64 x = powmod(sp[i], d, n);
    if (x == 1 || x == n - 1) continue;
    int ok = 0;
    for (int r = 1; r < s; r++) { x = mulmod(x, x, n); if (x == n - 1) { ok = 1; break; } }
    if (!ok) return 0;
  }
  return 1;
}

static i128 W, Wtop; /* window [W, Wtop) */

static void check_range(int a1, int a2, int a3, long long a4, long long lo, long long hi, i128 B, i128 C) {
  for (long long a6 = lo; a6 <= hi; a6++) {
    i128 D = -432 * (i128)a6 * a6 + B * a6 + C;
    i128 aD = D < 0 ? -D : D;
    if (aD >= W && aD < Wtop && is_prime((u64)aD)) {
      printf("%d %d %d %lld %lld %lld\n", a1, a2, a3, a4, a6, (long long)D);
      fflush(stdout);
    }
  }
}

/* integer a6 near the real roots of -432 x^2 + B x + C = T */
static void near_roots(int a1, int a2, int a3, long long a4, i128 B, i128 C, i128 T, long long span) {
  long double disc = (long double)B * B + 1728.0L * (long double)(C - T);
  if (disc < 0) return;
  long double s = sqrtl(disc);
  long double r1 = ((long double)B - s) / 864.0L, r2 = ((long double)B + s) / 864.0L;
  long long c1 = (long long)floorl(r1), c2 = (long long)floorl(r2);
  check_range(a1, a2, a3, a4, c1 - span, c1 + span, B, C);
  if (c2 - c1 > 2 * span) check_range(a1, a2, a3, a4, c2 - span, c2 + span, B, C);
}

int main(int argc, char **argv) {
  W = (i128)atoll(argv[1]); Wtop = W + (i128)atoll(argv[2]); long long Amax = atoll(argv[3]);
  int heads[12][3]; int nh = 0;
  for (int a1 = 0; a1 <= 1; a1++) for (int a2 = -1; a2 <= 1; a2++) for (int a3 = 0; a3 <= 1; a3++) {
    heads[nh][0] = a1; heads[nh][1] = a2; heads[nh][2] = a3; nh++; }
  for (long long k = 0; k <= Amax; k++) {
    for (int sgn = 0; sgn < (k ? 2 : 1); sgn++) {
      long long a4 = sgn ? -k : k;
      for (int h = 0; h < nh; h++) {
        int a1 = heads[h][0], a2 = heads[h][1], a3 = heads[h][2];
        i128 b2 = a1 * a1 + 4 * a2, b4 = 2 * (i128)a4 + a1 * a3;
        i128 c8 = (i128)a2 * a3 * a3 - (i128)a1 * a3 * a4 - (i128)a4 * a4;
        i128 B = -b2 * b2 * b2 - 216 * a3 * a3 + 36 * b2 * b4;
        i128 C = -b2 * b2 * c8 - 8 * b4 * b4 * b4 - 27 * a3 * a3 * a3 * a3 + 9 * b2 * b4 * a3 * a3;
        /* the window edges +-W and +-Wtop: every a6 with |D| in the window lies between
           consecutive roots of these four levels; walk each root neighbourhood */
        long double slope_min = 1.0L;
        long long span;
        /* width of the band of a6 values whose D moves by at most the window width near a root */
        long double vtx = (long double)B / 864.0L;
        (void)vtx; (void)slope_min;
        i128 levels[4] = {W, Wtop, -W, -Wtop};
        for (int L = 0; L < 4; L++) {
          long double disc = (long double)B * B + 1728.0L * (long double)(C - levels[L]);
          if (disc < 0) continue;
          long double s = sqrtl(disc);
          /* |dD/da6| at the root is s; the window spans about (Wtop - W)/s steps */
          span = (long long)((long double)(Wtop - W) / (s > 1 ? s : 1)) + 2;
          if (span > 2000000) span = 2000000;
          near_roots(a1, a2, a3, a4, B, C, levels[L], span);
        }
      }
    }
  }
  return 0;
}
