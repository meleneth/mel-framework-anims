#pragma once
#include "engine.hpp"
#include "program.hpp"
#include "stats.hpp"
#include <optional>
#include <span>
namespace mel {
// Wire: 0x4d 0x46, version, opcode, sequence LE16, length LE16,
// payload, CRC16-CCITT LE16 (version through payload).
constexpr unsigned max_payload=  640;
enum class Op:uint8_t { hello=1, select=2, status=3, viewport=4, rate=5, clock=6, list=7, stats=8, bootsel=9, arm=10, transition=11, capabilities=12, program=13, program_status=14 };
enum class Error:uint8_t { ok, bad_length, bad_value, unknown_op, late };
struct Packet {
 uint8_t op{};
 uint16_t seq{},size{};
 std::array<uint8_t,max_payload> data{};
};
uint16_t crc16(std::span<const uint8_t> bytes);
struct Wire {
 std::array<uint8_t,max_payload+10> bytes{};
 unsigned size{};
};
Wire encode(const Packet& p);
class Decoder {
 std::array<uint8_t,max_payload+10> bytes_{};
 unsigned used_{};
 void discard(unsigned n);
public:
 uint32_t errors{};
 std::optional<Packet> push(uint8_t byte);
};
class Controller {
 struct Pending {uint8_t id;uint64_t at;Transition type=Transition::cut;uint64_t duration=0;};
 std::optional<Pending> pending_;
 struct ScheduledProgram {Program program;uint64_t at;};
 std::optional<ScheduledProgram> pending_program_,active_program_;

public:
 Engine engine;
 Stats stats;
 bool boot_requested=false;
 bool armed=false;
 unsigned side=0, fps=120;
 bool start_default(std::span<const Cue> cues,uint64_t at){
  Program p;if(!p.assign(cues))return false;
  pending_.reset();pending_program_=ScheduledProgram{p,at};return true;
 }
 void advance(uint64_t now);
 Frame frame(uint64_t now) const;
 Scene current_scene(uint64_t now) const;
 uint64_t current_start(uint64_t now) const;
 Packet handle(const Packet& p,uint64_t now);
};
}
