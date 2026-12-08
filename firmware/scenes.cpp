#include "scenes.hpp"
#include "compositor.hpp"
#include <cmath>
namespace mel {
namespace {
constexpr float tau=6.283185307179586f;
uint8_t gray(float v){return static_cast<uint8_t>(std::clamp(v,0.f,255.f)+0.5f);}
float wave(float x){return std::sin(x);}
void line(Frame& f,int x,int y,int x2,int y2,uint8_t v){
 int dx=std::abs(x2-x),dy=-std::abs(y2-y),sx=x<x2?1:-1,sy=y<y2?1:-1,e=dx+dy;
 while(true){f.dot(x,y,v);if(x==x2&&y==y2)break;const int e2=2*e;if(e2>=dy){e+=dy;x+=sx;}if(e2<=dx){e+=dx;y+=sy;}}
}
Frame aurora(float t){
 Frame sum;
 for(int band=0;band<3;++band){
  Frame layer;
  const float b=static_cast<float>(band);
  for(int x=0;x<width;++x){
   const float xf=static_cast<float>(x);
   const float center=7.f+b*8.f+4.f*wave(xf/3.2f+t/(20.f+b*7.f)+b)+2.f*wave(xf/1.7f-t/31.f);
   for(int y=0;y<height;++y){
    const float yf=static_cast<float>(y),s=wave(xf*1.9f+yf*.7f+t/3.f);
    const float v=std::max(0.f,(band==0?180.f:band==1?125.f:80.f)-std::abs(yf-center)*(48.f-b*7.f));
    layer.dot(x,y,gray(v*(.65f+.35f*s*s)));
   }
  }
  composite(sum,layer,Blend::add);
 }
 return sum;
}
Frame lava(float t){
 constexpr float blobs[4][5]={{4,.05f,.115f,1.5f,3.7f},{9,.38f,.083f,2.2f,4.5f},{14,.68f,.101f,1.7f,3.9f},{6.5f,.86f,.069f,1.2f,3.2f}};
 float cx[4],cy[4],r[4];
 for(unsigned i=0;i<4;++i){const auto& b=blobs[i];const float p=b[1]-t*b[2]/34.f;cy[i]=(p-std::floor(p))*46.f-6.f;cx[i]=b[0]+b[3]*wave(t/23.f+b[1]*tau);r[i]=b[4];}
 Frame f;
 for(int y=0;y<height;++y)for(int x=0;x<width;++x){
  float field=0;
  for(unsigned i=0;i<4;++i){const float dx=(static_cast<float>(x)-cx[i])/r[i],dy=(static_cast<float>(y)-cy[i])/(r[i]*1.35f);field+=1.f/(.32f+dx*dx+dy*dy);}
  const auto v=gray(std::clamp((field-.72f)/1.5f,0.f,1.f)*235.f);
  f.dot(x,y,v?static_cast<uint8_t>(20+v):static_cast<uint8_t>((x==0||x==width-1)&&y>=3&&y<height-3?12:0));
 }
 return f;
}
Frame rain(uint64_t tick){
 constexpr int speeds[]={2,3,2,4,3,2,5,3,4},offsets[]={5,21,12,30,1,17,26,9,33};
 Frame f;
 for(int x=0;x<width;++x){
  const int head=(offsets[x%9]+static_cast<int>((tick%104)*static_cast<unsigned>(speeds[x%9])/2))%52-9;
  for(int d=0;d<7+(x*5)%9;++d){const int y=head-d;if(y<0||y>=height)continue;const int glyph=(x*13+y*7+static_cast<int>((tick/3)%6))%6;if(d&&glyph==0)continue;
   const auto v=static_cast<uint8_t>(d==0?255:std::max(18,190-d*18));f.dot(x,y,v);if((glyph==2||glyph==4)&&d>1)f.dot(x+1,y,static_cast<uint8_t>(v/3));
  }
 }
 return f;
}
Frame checker(float t){
 Frame f;const float a=tau*t/96.f,c=std::cos(a),s=wave(a);
 for(int y=0;y<height;++y)for(int x=0;x<width;++x){const float dx=static_cast<float>(x)-8.5f,dy=static_cast<float>(y)-16.5f;const int ix=static_cast<int>(std::floor((c*dx+s*dy)/5.f)),iy=static_cast<int>(std::floor((-s*dx+c*dy)/5.f));if((ix+iy)%2==0)f.dot(x,y,255);}
 return f;
}
Frame spheres(float t){
 constexpr float spec[3][3]={{8.5f,3.5f,4.4f},{4,4.2f,0},{12.5f,5.2f,2.1f}};
 constexpr unsigned index[]={2,0,1};
 Frame f;
 for(unsigned i=0;i<3;++i){
  const float j=static_cast<float>(index[i]),r=spec[i][1],phase=spec[i][2],cx=spec[i][0]+2.5f*wave(t/(19.f+j*5.f)+phase),cy=17.f+12.f*wave(t/(27.f+j*4.f)+phase);
  Frame layer,mask;
  for(int y=0;y<height;++y)for(int x=0;x<width;++x){const float nx=(static_cast<float>(x)-cx)/r,ny=(static_cast<float>(y)-cy)/r,d=nx*nx+ny*ny;if(d<=1.f){const float z=std::sqrt(1.f-d);layer.dot(x,y,gray(24.f+205.f*std::max(0.f,-.45f*nx-.55f*ny+.72f*z)*std::sqrt(z)));mask.dot(x,y,255);}}
  const int hx=static_cast<int>(std::round(cx-r*.35f)),hy=static_cast<int>(std::round(cy-r*.4f));layer.dot(hx,hy,255);mask.dot(hx,hy,255);
  composite(f,layer,Blend::over,255,&mask);
 }
 return f;
}
Frame storm(uint64_t tick){
 Frame f,bolt;
 for(int d=0;d<23;++d){const int x=(d*11+static_cast<int>((tick%29)*2))%29-6,y=(d*17+static_cast<int>((tick%41)*3))%41-4;line(f,x,y,x-1,y+3,static_cast<uint8_t>(35+d%4*16));}
 const auto flash=tick%73;
 if(flash==0||flash==1||flash==4){
  constexpr int points[7][2]={{12,-1},{10,7},{12,10},{8,17},{9,21},{5,28},{6,34}};
  for(unsigned i=0;i<6;++i){const auto& a=points[i];const auto& b=points[i+1];line(bolt,a[0],a[1],b[0],b[1],flash==0?255:180);if(i==2||i==4)line(bolt,b[0],b[1],b[0]+4,b[1]+2,145);}
 }
 composite(f,bolt,Blend::add);
 return f;
}
}
Frame render_effect(Scene scene,uint64_t elapsed_us){
 // Bounded phase avoids losing fractional precision on long-running devices.
 const float t=static_cast<float>(elapsed_us%3600000000ULL)*.000012f;
 const uint64_t tick=(elapsed_us/1000000)*12+(elapsed_us%1000000)*12/1000000;
 switch(scene){
  case Scene::aurora:return aurora(t);
  case Scene::lava_lamp:return lava(t);
  case Scene::matrix_rain:return rain(tick);
  case Scene::rotating_checkerboard:return checker(static_cast<float>(elapsed_us%8000000)*.000012f);
  case Scene::floating_spheres:return spheres(t);
  case Scene::electric_storm:return storm(tick);
  case Scene::storm_curtain:{auto f=aurora(t);composite(f,storm(tick),Blend::add,180);return f;}
  case Scene::stress:{Frame f;const unsigned phase=static_cast<unsigned>((elapsed_us/1000)%256);for(unsigned i=0;i<f.pixels.size();++i)f.pixels[i]=static_cast<uint8_t>((i*73+phase*17)%256);return f;}
  default:return {};
 }
}
}
