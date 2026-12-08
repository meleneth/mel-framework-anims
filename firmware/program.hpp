#pragma once
#include "engine.hpp"
#include <span>
namespace mel {
struct Cue {
 Scene scene{};
 Transition transition{};
 uint32_t duration_ms{};
 uint32_t transition_ms{};
};
// Entry duration includes the transition into that entry. A looping program
// uses the preceding cue's live clock across the wrap. No per-frame mutation.
class Program {
 std::array<Cue,32> cues_{};
 unsigned count_=0;
 uint64_t cycle_=0;
public:
 bool assign(std::span<const Cue> cues){
  if(cues.empty()||cues.size()>cues_.size())return false;
  uint64_t cycle=0;
  for(const auto& c:cues){
   if(static_cast<unsigned>(c.scene)>=names.size()||static_cast<unsigned>(c.transition)>transition_max||
      !c.duration_ms||c.duration_ms>3600000||c.transition_ms>10000||c.transition_ms>c.duration_ms||
      (c.transition==Transition::cut)!=(c.transition_ms==0))return false;
   cycle+=static_cast<uint64_t>(c.duration_ms)*1000;
  }
  std::copy(cues.begin(),cues.end(),cues_.begin());count_=static_cast<unsigned>(cues.size());cycle_=cycle;return true;
 }
 struct Position {unsigned index;uint64_t elapsed;bool first;};
 Position position(uint64_t elapsed) const {
  if(!count_)return {};
  uint64_t phase=elapsed%cycle_;
  for(unsigned i=0;i<count_;++i){
   const auto duration=static_cast<uint64_t>(cues_[i].duration_ms)*1000;
   if(phase<duration)return {i,phase,elapsed<cycle_&&i==0};
   phase-=duration;
  }
  return {};
 }
 bool valid() const{return count_!=0;}
 Scene scene(uint64_t elapsed) const{return cues_[position(elapsed).index].scene;}
 uint64_t cue_elapsed(uint64_t elapsed) const{return position(elapsed).elapsed;}
 Frame frame(uint64_t elapsed) const {
  if(!count_)return {};
  const auto p=position(elapsed);const auto& current=cues_[p.index];
  auto incoming=render(current.scene,p.elapsed);
  const auto duration=static_cast<uint64_t>(current.transition_ms)*1000;
  if(p.first||!duration||p.elapsed>=duration)return incoming;
  const auto& previous=cues_[(p.index+count_-1)%count_];
  auto outgoing=render(previous.scene,static_cast<uint64_t>(previous.duration_ms)*1000+p.elapsed);
  return transition(outgoing,incoming,current.transition,p.elapsed,duration);
 }
};
}
