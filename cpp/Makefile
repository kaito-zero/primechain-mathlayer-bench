# Standalone build of the C2 checker. In PrimeChain Next the same curvework.hpp/.cpp sit in
# next/include/primechain_next and next/src, and link against the real numbers.hpp and crypto.hpp.
CXX ?= g++
CXXFLAGS ?= -O2 -std=c++20 -Wall -Wextra
curvework-tests: curvework.cpp curvework_tests.cpp curvework_vectors.inc include/primechain_next/*.hpp
	$(CXX) $(CXXFLAGS) -Iinclude -I. curvework.cpp curvework_tests.cpp -o $@ -lgmpxx -lgmp -lcrypto
test: curvework-tests
	./curvework-tests unit && ./curvework-tests vectors && ./curvework-tests refusals
bench: curvework-tests
	./curvework-tests bench
clean:
	rm -f curvework-tests
.PHONY: test bench clean
