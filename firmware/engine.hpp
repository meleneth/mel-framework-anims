#pragma once
#include <array>
#include <optional>
#include <algorithm>
#include <cstdint>
#include <string_view>
namespace mel {
constexpr int width=18,height=34;
struct Frame {
 std::array<uint8_t,width*height> pixels{};
 void dot(int x,int y,uint8_t v) { if(x>=0&&x<width&&y>=0&&y<height){auto &p=pixels[static_cast<unsigned>(y*width+x)];p=std::max(p,v);} }
 void rect(int x,int y,int w,int h,uint8_t v,bool fill=true){for(int j=0;j<h;++j)for(int i=0;i<w;++i)if(fill||i==0||j==0||i==w-1||j==h-1)dot(x+i,y+j,v);}
 std::array<uint8_t,306> viewport(unsigned side) const {std::array<uint8_t,306> out{};if(side>1)return out;for(unsigned y=0;y<34;++y)for(unsigned x=0;x<9;++x)out[y*9+x]=pixels[y*18+side*9+x];return out;}
};
enum class Scene:uint8_t { barber_pole, panels, aurora, lava_lamp, matrix_rain, rotating_checkerboard, floating_spheres, electric_storm, storm_curtain, stress, squares, burning_fuse, lightning_strike, meshed_gears, interference, orbital_trails, star_tunnel, melstars, hypercube, event_horizon, dna, moire, radar, fireworks, digital_clockwork, plasma, julia, life, voxel_flight, walker, morph, raycast };
constexpr std::array<std::string_view,32> names{"barber-pole","panels","aurora","lava-lamp","matrix-rain","rotating-checkerboard","floating-spheres","electric-storm","storm-curtain","stress","squares","burning-fuse","lightning-strike","meshed-gears","interference","orbital-trails","star-tunnel","melstars","hypercube","event-horizon","dna","moire","radar","fireworks","digital-clockwork","plasma","julia","life","voxel-flight","walker","morph","raycast"};
Frame render(Scene scene,uint64_t elapsed_us);
enum class Transition:uint8_t { cut, crossfade, wipe, slide, dissolve, iris, shutters, ripple };
constexpr unsigned transition_max=static_cast<unsigned>(Transition::ripple);
Frame transition(Frame const& a,Frame const& b,Transition type,uint64_t elapsed,uint64_t duration);
struct Engine {
 struct Outgoing {Scene scene;uint64_t start;Transition type;uint64_t duration;std::optional<Frame> frozen;};
 std::optional<Outgoing> outgoing;
 Scene scene=Scene::barber_pole;
 uint64_t start=0;
 bool select(uint8_t id,uint64_t at,Transition type=Transition::cut,uint64_t duration=0);
 Frame frame(uint64_t now) const;
 bool transitioning(uint64_t now) const {return outgoing&&now>=start&&now-start<outgoing->duration;}

};
}
