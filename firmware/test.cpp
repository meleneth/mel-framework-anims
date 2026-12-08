#include "engine.hpp"
#include "compositor.hpp"
#include <cstdlib>
#define CHECK(x) do { if(!(x)) std::abort(); } while(false)
int main(){mel::Frame f;f.dot(-1,0,255);f.dot(17,33,100);f.dot(17,33,50);CHECK(f.viewport(1).back()==100);CHECK(f.viewport(0).back()==0);mel::Engine a,b;CHECK(a.select(1,100));CHECK(b.select(1,100));CHECK(!a.select(99,0));for(uint64_t t=100;t<10000000;t+=12345){CHECK(a.frame(t).pixels==b.frame(t).pixels);auto l=a.frame(t).viewport(0),r=b.frame(t).viewport(1);auto full=a.frame(t);for(unsigned y=0;y<34;++y)for(unsigned x=0;x<9;++x){CHECK(l[y*9+x]==full.pixels[y*18+x]);CHECK(r[y*9+x]==full.pixels[y*18+x+9]);}}CHECK(mel::render(mel::Scene::barber_pole,0).pixels!=mel::render(mel::Scene::barber_pole,200000).pixels);
 for(unsigned i=2;i<mel::names.size();++i){auto scene=static_cast<mel::Scene>(i);auto p=mel::render(scene,0),q=mel::render(scene,1234567);CHECK(p.pixels!=q.pixels);CHECK(q.pixels==mel::render(scene,1234567).pixels);}
 mel::Frame dst,src,mask;dst.pixels.fill(200);src.pixels.fill(0);mask.dot(0,0,255);mel::composite(dst,src,mel::Blend::over,255,&mask);CHECK(dst.pixels[0]==0&&dst.pixels[1]==200);
 src.pixels.fill(100);mel::composite(dst,src,mel::Blend::add);CHECK(dst.pixels[0]==100&&dst.pixels[1]==255);
 mel::composite(dst,src,mel::Blend::multiply);CHECK(dst.pixels[1]==100);
 auto s0=mel::render(mel::Scene::stress,0),s1=mel::render(mel::Scene::stress,4166);for(unsigned i=0;i<s0.pixels.size();++i)CHECK(s0.pixels[i]!=s1.pixels[i]);
 mel::Frame black,white;white.pixels.fill(255);
 for(unsigned i=1;i<=mel::transition_max;++i){auto type=static_cast<mel::Transition>(i);CHECK(mel::transition(black,white,type,0,1000).pixels==black.pixels);CHECK(mel::transition(black,white,type,1000,1000).pixels==white.pixels);}
 CHECK(mel::transition(black,white,mel::Transition::crossfade,500,1000).pixels[0]==127);
 mel::Engine live;CHECK(live.select(1,1000000,mel::Transition::crossfade,2000000));CHECK(live.frame(1000000).pixels==mel::render(mel::Scene::barber_pole,1000000).pixels);
 const auto interrupted=live.frame(2000000);CHECK(live.select(2,2000000,mel::Transition::wipe,1000000));CHECK(live.frame(2000000).pixels==interrupted.pixels);
 CHECK(live.frame(3000000).pixels==mel::render(mel::Scene::aurora,1000000).pixels);
 const auto stars=mel::render(mel::Scene::melstars,1000000);
 CHECK(stars.pixels==mel::render(mel::Scene::melstars,1000000).pixels);
 CHECK(stars.pixels==mel::render(mel::Scene::melstars,25000000).pixels);
 CHECK(std::count_if(stars.pixels.begin(),stars.pixels.end(),[](uint8_t v){return v>0;})>20);
 CHECK(*std::max_element(stars.pixels.begin(),stars.pixels.end())>150);
}
