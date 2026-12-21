#pragma once
// Stand-in for PrimeChain Next's crypto.hpp: SHA3-256 through OpenSSL.
#include <array>
#include <cstdint>
#include <vector>
#include <openssl/evp.h>
namespace primechain {
using Hash256 = std::array<std::uint8_t, 32>;
namespace crypto {
inline Hash256 sha3_256(const std::vector<std::uint8_t>& bytes) {
    Hash256 out{};
    unsigned int len = 0;
    EVP_Digest(bytes.data(), bytes.size(), out.data(), &len, EVP_sha3_256(), nullptr);
    return out;
}
}  // namespace crypto
}  // namespace primechain
