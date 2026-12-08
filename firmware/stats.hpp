#pragma once
#include <array>
#include <cstdint>
namespace mel {
struct Stats {
 uint64_t uptime_us{};
 uint64_t rendered{};
 uint64_t presented{};
 uint64_t changed_frames{};
 uint64_t missed{};
 uint64_t render_us{};
 uint64_t present_us{};
 uint64_t i2c_us{};
 uint64_t i2c_transactions{};
 uint64_t i2c_bytes{};
 uint64_t i2c_errors{};
 uint64_t decode_errors{};
 uint64_t init_failures{};
 uint64_t render_max_us{};
 uint64_t present_max_us{};
 constexpr std::array<uint64_t,15> values() const {
  return {uptime_us, rendered, presented, changed_frames, missed, render_us, present_us, i2c_us, i2c_transactions, i2c_bytes, i2c_errors, decode_errors, init_failures, render_max_us, present_max_us};
 }
};
}
