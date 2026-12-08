#include "engine.hpp"
#include <cstdlib>
#define CHECK(x) do { if(!(x)) std::abort(); } while(false)
int main(){mel::Frame f;f.dot(-1,0,255);f.dot(17,33,100);f.dot(17,33,50);CHECK(f.viewport(1).back()==100);CHECK(f.viewport(0).back()==0);mel::Engine a,b;CHECK(a.select(1,100));CHECK(b.select(1,100));CHECK(!a.select(99,0));for(uint64_t t=100;t<10000000;t+=12345){CHECK(a.frame(t).pixels==b.frame(t).pixels);auto l=a.frame(t).viewport(0),r=b.frame(t).viewport(1);auto full=a.frame(t);for(unsigned y=0;y<34;++y)for(unsigned x=0;x<9;++x){CHECK(l[y*9+x]==full.pixels[y*18+x]);CHECK(r[y*9+x]==full.pixels[y*18+x+9]);}}CHECK(mel::render(mel::Scene::barber_pole,0).pixels!=mel::render(mel::Scene::barber_pole,200000).pixels);}
