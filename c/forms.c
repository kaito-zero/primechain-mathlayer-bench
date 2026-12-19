/* Class number of Q(sqrt(-p)) by counting reduced binary quadratic forms (a,b,c),
   b^2 - 4ac = D, |b| <= a <= c, b >= 0 when |b| == a or a == c. Unconditional. */
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#include <time.h>
static long long classno(long long D) { /* D < 0 fundamental */
  long long h = 0, aD = -D, amax = (long long)sqrt((double)aD / 3.0) + 1;
  for (long long a = 1; a <= amax; a++) {
    for (long long b = -a + 1; b <= a; b++) {
      if (((b - D) & 1) != 0) continue;           /* b ≡ D mod 2 */
      long long num = b * b - D;
      if (num % (4 * a)) continue;
      long long c = num / (4 * a);
      if (c < a) continue;
      if (c == a && b < 0) continue;
      h++;
    }
  }
  return h;
}
int main(int argc, char **argv) {
  long long p = atoll(argv[1]); int reps = argc > 2 ? atoi(argv[2]) : 1;
  long long D = (p % 4 == 3) ? -p : -4 * p;
  struct timespec t0, t1; long long h = 0;
  clock_gettime(CLOCK_MONOTONIC, &t0);
  for (int i = 0; i < reps; i++) h = classno(D);
  clock_gettime(CLOCK_MONOTONIC, &t1);
  double ms = ((t1.tv_sec - t0.tv_sec) * 1e3 + (t1.tv_nsec - t0.tv_nsec) / 1e6) / reps;
  printf("%lld %lld %lld %.3f\n", p, D, h, ms);
}
