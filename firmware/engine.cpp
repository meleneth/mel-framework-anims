#include "engine.hpp"
#include "scenes.hpp"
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
}
