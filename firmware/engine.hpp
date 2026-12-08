#pragma once
#include <array>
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
enum class Scene:uint8_t { barber_pole, panels, aurora, lava_lamp, matrix_rain, rotating_checkerboard, floating_spheres, electric_storm, storm_curtain, stress };
constexpr std::array<std::string_view,10> names{"barber-pole","panels","aurora","lava-lamp","matrix-rain","rotating-checkerboard","floating-spheres","electric-storm","storm-curtain","stress"};
Frame render(Scene scene,uint64_t elapsed_us);
struct Engine {
 Scene scene=Scene::barber_pole;
 uint64_t start=0;
 bool select(uint8_t id,uint64_t at){if(id>=names.size())return false;scene=static_cast<Scene>(id);start=at;return true;}
 Frame frame(uint64_t now) const {return render(scene,now>=start?now-start:0);}
};
}
