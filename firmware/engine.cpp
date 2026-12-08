#include "engine.hpp"
#include "scenes.hpp"
#include "compositor.hpp"
namespace mel {
Frame render(Scene scene,uint64_t elapsed_us){
 Frame f;
 // Original Python scenes were authored at 12 frames per second.
 const auto tick=(elapsed_us/1000000)*12+(elapsed_us%1000000)*12/1000000;
 if(scene==Scene::barber_pole){for(int origin:{0,9}){f.rect(origin,0,9,3,255);f.rect(origin,31,9,3,255);for(int y=3;y<31;++y){f.dot(origin,y,255);f.dot(origin+8,y,255);for(int x=1;x<8;++x)f.dot(origin+x,y,(x+y+static_cast<int>((tick/2)%10))%10<5?255:0);}}}
 else if(scene==Scene::panels){
 constexpr int layouts[4][4][2]={{{1,3},{10,3},{1,20},{10,20}},{{5,3},{5,11},{5,19},{5,27}},{{-3,7},{5,7},{13,7},{5,23}},{{1,12},{10,12},{1,21},{10,21}}};
 const auto phase=elapsed_us%8000000; const unsigned a=static_cast<unsigned>(phase/2000000),b=(a+1)%4;
 const int t=static_cast<int>((phase%2000000)*1024/2000000);const int s=t*t*(3072-2*t)/1048576;
 for(unsigned i=0;i<4;++i){const auto interpolate=[&](unsigned d){const int n=layouts[a][i][d]*1024+(layouts[b][i][d]-layouts[a][i][d])*s;return (n>=0?n+512:n-512)/1024;};const int x=interpolate(0),y=interpolate(1);const auto v=static_cast<uint8_t>(110+i*40);f.rect(x,y,7,7,v,false);f.rect(x+2,y+2,3,3,static_cast<uint8_t>(v/2));}
 }
 else return render_effect(scene,elapsed_us);
 return f;
}
Frame transition(Frame const& a,Frame const& b,Transition type,uint64_t elapsed,uint64_t duration){
 if(!duration||elapsed>=duration||type==Transition::cut)return b;
 if(!elapsed)return a;
 Frame f;
 const unsigned alpha=static_cast<unsigned>(elapsed*255/duration);
 if(type==Transition::crossfade){f=a;composite(f,b,Blend::over,static_cast<uint8_t>(alpha));return f;}
 const unsigned shift=static_cast<unsigned>((elapsed*width+duration/2)/duration);
 constexpr unsigned bayer[4][4]={{0,8,2,10},{12,4,14,6},{3,11,1,9},{15,7,13,5}};
 for(unsigned y=0;y<height;++y)for(unsigned x=0;x<width;++x){
  const unsigned i=y*width+x;
  if(type==Transition::wipe)f.pixels[i]=x<shift?b.pixels[i]:a.pixels[i];
  else if(type==Transition::slide)f.pixels[i]=x+shift<width?a.pixels[i+shift]:b.pixels[i+shift-width];
  else if(type==Transition::iris||type==Transition::shutters||type==Transition::ripple){
   const int dx=static_cast<int>(2*x)-17,dy=static_cast<int>(2*y)-33;
   unsigned rank=0;
   if(type==Transition::iris)rank=static_cast<unsigned>(dx*dx+dy*dy)*255/1378;
   else if(type==Transition::shutters)rank=static_cast<unsigned>(std::abs(dx))*255/17;
   else rank=static_cast<unsigned>(std::clamp(static_cast<int>(y)*7+std::abs(dx)*2-17,0,255));
   const int coverage=std::clamp(static_cast<int>(alpha)* (255+32)/255-static_cast<int>(rank),0,32);
   f.pixels[i]=static_cast<uint8_t>(mix(a.pixels[i],b.pixels[i],static_cast<unsigned>(coverage)*255/32));
  }
  else f.pixels[i]=bayer[y%4][x%4]*duration<16*elapsed?b.pixels[i]:a.pixels[i];
 }
 return f;
}
bool Engine::select(uint8_t id,uint64_t at,Transition type,uint64_t duration){
 if(id>=names.size()||duration>10000000||static_cast<unsigned>(type)>transition_max)return false;
 if(type==Transition::cut||!duration)outgoing.reset();
 else {
  Outgoing next{scene,start,type,duration,{}};
  // Interrupting an active blend freezes the exact composited frame at the
  // logical boundary; no recursive transition graph or unbounded storage.
  if(transitioning(at))next.frozen=frame(at);
  outgoing=next;
 }
 scene=static_cast<Scene>(id);start=at;return true;
}
Frame Engine::frame(uint64_t now) const {
 const auto elapsed=now>=start?now-start:0;
 auto incoming=render(scene,elapsed);
 if(!transitioning(now))return incoming;
 auto old=outgoing->frozen?*outgoing->frozen:render(outgoing->scene,now>=outgoing->start?now-outgoing->start:0);
 return transition(old,incoming,outgoing->type,elapsed,outgoing->duration);
}
}
