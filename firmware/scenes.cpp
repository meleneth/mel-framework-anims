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
Frame squares(float t){
 Frame f;const float phase=std::fmod(t,48.f);const int offset=static_cast<int>(std::round((1.f-std::cos(tau*.5f*phase/47.f))*1.5f));
 for(int y=0;y<height;y+=5)for(int col=-4;col<width+4;col+=4){
  const float s=wave(tau*.5f*(phase+static_cast<float>(col*3+y*2))/48.f);
  f.rect(col+(y/5%2?-offset:offset),y,3,3,gray(70.f+185.f*s*s),false);
 }
 return f;
}
Frame fuse(uint64_t tick){
 Frame f,sparks;
 const int tip=static_cast<int>(tick%52);
 auto x_at=[](int y){return static_cast<int>(std::round(8.5f+6.3f*wave(static_cast<float>(y)/4.2f)));};
 if(tip<30){
  for(int y=2+tip;y<31;++y)line(f,x_at(y),y,x_at(y+1),y+1,static_cast<uint8_t>(42+(y%3)*12));
  const int y=2+tip,x=x_at(y);f.dot(x,y,255);
  for(unsigned i=0;i<7;++i){const float a=static_cast<float>(tick%10000)*1.71f+static_cast<float>(i)*2.39f;const int d=1+static_cast<int>((tick+i*3)%5);const float df=static_cast<float>(d);sparks.dot(x+static_cast<int>(std::round(std::cos(a)*df)),y+static_cast<int>(std::round(wave(a)*df)),static_cast<uint8_t>(230-d*35));}
  composite(f,sparks,Blend::add);
 }else for(int i=0;i<(52-tip)/3;++i)f.rect(8-i,16-i,i*2+1,i*2+1,static_cast<uint8_t>(std::max(20,210-i*35)),false);
 return f;
}
uint32_t random_step(uint32_t& s){s^=s<<13;s^=s>>17;s^=s<<5;return s;}
Frame lightning(uint64_t tick){
 Frame f,glow;
 const unsigned step=static_cast<unsigned>(tick%32);
 if(step>=20)return f;
 if(step==10){f.pixels.fill(92);return f;}
 uint32_t rng=static_cast<uint32_t>((tick/32)%4294967295ULL)^0xb017u;if(!rng)rng=1;
 int x=5+static_cast<int>(random_step(rng)%9),y=-1;
 const uint8_t level=step<9?static_cast<uint8_t>(105+step*9):static_cast<uint8_t>(step==9||step==11?255:std::max(12,190-static_cast<int>(step-12)*27));
 for(unsigned i=0;i<9&&y<height;++i){
  const int nx=std::clamp(x+static_cast<int>(random_step(rng)%5)-2,2,15),ny=std::min(height,y+4);
  const int direction=random_step(rng)%2?1:-1;
  if(step>=9||i<=step){line(f,x,y,nx,ny,level);if(step>=9){line(glow,x-1,y,nx-1,ny,static_cast<uint8_t>(level/4));line(glow,x+1,y,nx+1,ny,static_cast<uint8_t>(level/4));if(i%3==1)line(f,nx,ny,nx+direction*5,ny+6,static_cast<uint8_t>(level/2));}}
  x=nx;y=ny;
 }
 composite(f,glow,Blend::add);return f;
}
void gear(Frame& f,int cx,int cy,int radius,int teeth,float angle,uint8_t level){
 const float r=static_cast<float>(radius);
 for(int y=-radius;y<=radius;++y)for(int x=-radius;x<=radius;++x){
  const float xf=static_cast<float>(x),yf=static_cast<float>(y),d=std::sqrt(xf*xf+yf*yf);
  if(std::abs(d-(r-1.f))<.55f||std::abs(d-2.f)<.55f)f.dot(cx+x,cy+y,level);
 }
 for(int i=0;i<teeth;++i){const float a=angle+tau*static_cast<float>(i)/static_cast<float>(teeth),c=std::cos(a),s=wave(a),outer=r+static_cast<float>(i%2==0);line(f,cx+static_cast<int>(std::round(c*(r-1.f))),cy+static_cast<int>(std::round(s*(r-1.f))),cx+static_cast<int>(std::round(c*outer)),cy+static_cast<int>(std::round(s*outer)),255);}
 for(int i=0;i<4;++i){const float a=angle+tau*static_cast<float>(i)/4.f;line(f,cx,cy,cx+static_cast<int>(std::round(std::cos(a)*(r-2.f))),cy+static_cast<int>(std::round(wave(a)*(r-2.f))),static_cast<uint8_t>(level/2));}
}
Frame gears(float t){Frame f;const float a=t*tau/40.f;gear(f,5,7,6,12,a,190);gear(f,12,17,7,14,-a*12.f/14.f+tau/28.f,230);gear(f,4,29,5,10,a*12.f/10.f,175);return f;}
Frame interference(float t){
 Frame f;
 for(int y=0;y<height;++y)for(int x=0;x<width;++x){
  const float dx=static_cast<float>(x),dy=static_cast<float>(y);
  const float ax=dx-3.f-2.f*wave(t/29.f),ay=dy-9.f;
  const float bx=dx-14.f,by=dy-25.f-3.f*wave(t/37.f);
  const float v=wave(std::sqrt(ax*ax+ay*ay)*1.2f-t*.17f)+wave(std::sqrt(bx*bx+by*by)*1.2f-t*.13f);
  f.dot(x,y,gray(12.f+58.f*v*v));
 }
 return f;
}
void soft_dot(Frame& f,float x,float y,float level){
 const int ix=static_cast<int>(std::floor(x)),iy=static_cast<int>(std::floor(y));
 const float fx=x-static_cast<float>(ix),fy=y-static_cast<float>(iy);
 f.dot(ix,iy,gray(level*(1.f-fx)*(1.f-fy)));
 f.dot(ix+1,iy,gray(level*fx*(1.f-fy)));
 f.dot(ix,iy+1,gray(level*(1.f-fx)*fy));
 f.dot(ix+1,iy+1,gray(level*fx*fy));
}
Frame orbits(float t){
 Frame f;
 for(unsigned body=0;body<3;++body){
  Frame layer;const float b=static_cast<float>(body);
  for(unsigned j=0;j<24;++j){
   const float age=static_cast<float>(j),a=(t-age*.45f)*(.10f+b*.025f)+b*tau/3.f;
   soft_dot(layer,8.5f+(5.f+b)*wave(a),16.5f+(11.f+b*2.f)*wave(a*2.f+b),255.f-age*10.f);
  }
  composite(f,layer,Blend::add);
 }
 return f;
}
Frame tunnel(float t){
 Frame f;
 for(unsigned i=0;i<32;++i){
  uint32_t seed=0x9e3779b9u*(i+1);const float a=static_cast<float>(random_step(seed)%4096)*tau/4096.f;
  const float initial=static_cast<float>(random_step(seed)%4096)/4096.f;
  const float phase=initial+t*.012f;const float z=1.f-(phase-std::floor(phase));
  const float radius=1.f/(.09f+z),level=30.f+210.f*(1.f-z);
  const float x=8.5f+std::cos(a)*radius,y=16.5f+wave(a)*radius*1.8f;
  soft_dot(f,x,y,level);
  soft_dot(f,8.5f+(x-8.5f)*.88f,16.5f+(y-16.5f)*.88f,level*.35f);
 }
 return f;
}
// Reconstruct a bounded flamebuffer from historical emission slices.
// No mutable framebuffer: both modules can seek directly to the same time.
Frame melstars(uint64_t elapsed){
 std::array<uint16_t,width*height> heat{};
 const float time=static_cast<float>(elapsed%24000000ULL)/1000000.f;
 constexpr unsigned history=12,points=15;
 auto deposit=[&](float x,float y,unsigned energy){
  const int ix=static_cast<int>(std::floor(x)),iy=static_cast<int>(std::floor(y));
  const float fx=x-static_cast<float>(ix),fy=y-static_cast<float>(iy);
  for(int dy=0;dy<2;++dy)for(int dx=0;dx<2;++dx){
   const int px=ix+dx,py=iy+dy;if(px<0||px>=width||py<0||py>=height)continue;
   const auto amount=static_cast<unsigned>(static_cast<float>(energy)*(dx?fx:1.f-fx)*(dy?fy:1.f-fy)+.5f);
   auto& cell=heat[static_cast<unsigned>(py*width+px)];
   cell=static_cast<uint16_t>(std::min(4095u,static_cast<unsigned>(cell)+amount));
  }
 };
 Frame heads;
 for(unsigned age=0;age<history;++age){
  // Each slice represents a real emission time, not a rendered frame.
  const float a=static_cast<float>(age),t=time-a*.038f;
  if(elapsed<static_cast<uint64_t>(age)*38000)break;
  const float ax=t*tau/6.f,ay=t*tau/8.f,az=t*tau/4.f;
  const float sx=wave(ax),cx=std::cos(ax),sy=wave(ay),cy=std::cos(ay),sz=wave(az),cz=std::cos(az);
  for(unsigned i=0;i<points;++i){
   const float p=static_cast<float>(i),angle=p*tau/5.f;
   const float radius=i%5==0?1.0f:.86f;
   // Three intersecting five-point constellations, on different depth planes.
   float x=radius*std::cos(angle),y=radius*wave(angle),z=(static_cast<float>(i/5)-1.f)*.65f;
   const float twist=wave(t*tau/12.f+z*2.f)*.8f;
   const float tx=x*std::cos(twist)-y*wave(twist);
   y=x*wave(twist)+y*std::cos(twist);x=tx;
   const float ry=y*cx-z*sx,rz=y*sx+z*cx;
   y=ry;z=rz;
   const float rx=x*cy+z*sy;z=-x*sy+z*cy;x=rx;
   const float vx=x*cz-y*sz,vy=x*sz+y*cz;
   const float scale=1.f/(2.7f-z);
   const float px=8.5f+vx*scale*17.f,py=16.5f+vy*scale*27.f;
   const float brightness=std::clamp(165.f+z*55.f,60.f,245.f);
   const unsigned energy=static_cast<unsigned>(brightness*static_cast<float>(history-age)/static_cast<float>(history));
   // Hot cores rise from an older, cooler and wider plume.
   deposit(px,py-a*.25f,energy);
   if(age>0){
    uint32_t seed=(i+1)*0x9e3779b9u;
    const float drift=static_cast<float>(random_step(seed)%101)/50.f-1.f;
    deposit(px+drift*a*.18f,py-a*.48f,energy/3);
   }else soft_dot(heads,px,py,255.f);
  }
 }
 Frame f;
 for(unsigned i=0;i<heat.size();++i){
  const unsigned h=heat[i];
  // Compress the hot end while retaining dim sparks and overlapping trails.
  f.pixels[i]=static_cast<uint8_t>(std::min(255u,h*255u/(h+180u)));
 }
 composite(f,heads,Blend::add,210);
 return f;
}
// A 4D cube, rotated in two independent planes, then projected twice.
Frame hypercube(float t){
 Frame f,edges;
 struct Point {float x,y,z,w;};
 std::array<Point,16> v{};
 const float a=t*.025f,b=t*.033f,c=t*.017f;
 const float ca=std::cos(a),sa=wave(a),cb=std::cos(b),sb=wave(b),cc=std::cos(c),sc=wave(c);
 for(unsigned i=0;i<16;++i){
  const float x=i&1?1.f:-1.f,y=i&2?1.f:-1.f,z=i&4?1.f:-1.f,w=i&8?1.f:-1.f;
  const float xx=x*ca-w*sa,ww=x*sa+w*ca,yy=y*cb-z*sb,zz=y*sb+z*cb;
  const float d=1.f/(3.f-ww),u=xx*d,q=yy*d,p=zz*d;
  const float rx=u*cc-p*sc,rz=u*sc+p*cc,k=1.f/(2.f-rz);
  v[i]={8.5f+rx*k*24.f,16.5f+q*k*39.f,rz,ww};
 }
 for(unsigned i=0;i<16;++i){
  for(unsigned bit=0;bit<4;++bit){
   if(i&(1u<<bit))continue;
   const auto& p=v[i];const auto& q=v[i|(1u<<bit)];
   const float level=100.f+(p.z+q.z)*65.f;
   for(unsigned j=0;j<=16;++j){const float u=static_cast<float>(j)/16.f;soft_dot(edges,p.x+(q.x-p.x)*u,p.y+(q.y-p.y)*u,level);}
  }
  soft_dot(f,v[i].x,v[i].y,200.f);
 }
 composite(f,edges,Blend::add);return f;
}
// An orbiting accretion disk and an opaque moving gravitational silhouette.
Frame horizon(float t){
 Frame disk,shadow,black;
 const float cx=8.5f+1.1f*wave(t*.027f),cy=16.5f;
 for(unsigned i=0;i<72;++i){
  const float p=static_cast<float>(i),a=p*tau/72.f+t*.045f;
  const float radius=5.3f+1.9f*wave(p*.77f+t*.02f);
  const float x=cx+radius*std::cos(a),y=cy+radius*wave(a)*.55f+1.2f*wave(a*2.f);
  soft_dot(disk,x,y,140.f+100.f*wave(a));
  soft_dot(disk,x,y+1.f,60.f);
 }
 for(int y=0;y<height;++y)for(int x=0;x<width;++x){
  const float dx=static_cast<float>(x)-cx,dy=static_cast<float>(y)-cy,r=std::sqrt(dx*dx+dy*dy);
  shadow.dot(x,y,gray((4.3f-r)*255.f));
 }
 composite(disk,black,Blend::over,255,&shadow);
 for(unsigned i=0;i<48;++i){const float a=static_cast<float>(i)*tau/48.f;soft_dot(disk,cx+4.3f*std::cos(a),cy+4.3f*wave(a),100.f+80.f*wave(a-t*.05f));}
 return disk;
}
Frame dna(float t){
 Frame f,front;
 for(int y=0;y<height;++y){
  const float yf=static_cast<float>(y),a=yf*.36f-t*.08f,s=wave(a),z=std::cos(a);
  const float x1=8.5f+6.f*s,x2=8.5f-6.f*s;
  if(y%3==0)for(unsigned j=0;j<=12;++j){const float q=static_cast<float>(j)/12.f;soft_dot(f,x1+(x2-x1)*q,yf,65.f);}
  soft_dot(f,z>0?x2:x1,yf,95.f);
  soft_dot(front,z>0?x1:x2,yf,240.f);
 }
 composite(f,front,Blend::add);return f;
}
Frame moire(float t){
 Frame f;
 const float a=t*.018f,c=std::cos(a),s=wave(a);
 for(int y=0;y<height;++y)for(int x=0;x<width;++x){
  const float dx=static_cast<float>(x)-8.5f,dy=static_cast<float>(y)-16.5f;
  const float p=wave((dx*c+dy*s)*1.7f),q=wave((dx*c-dy*s)*1.85f+t*.045f);
  f.dot(x,y,gray(255.f*std::abs(p*q)));
 }
 return f;
}
Frame radar(float t){
 Frame f,targets;
 const float a=t*.065f,c=std::cos(a),s=wave(a);
 for(int y=0;y<height;++y)for(int x=0;x<width;++x){
  const float dx=static_cast<float>(x)-8.5f,dy=static_cast<float>(y)-16.5f,r=std::sqrt(dx*dx+dy*dy);
  if(r>8.4f)continue;
  const float cross=dx*s-dy*c,dot=dx*c+dy*s;
  if(std::abs(r-4.f)<.45f||std::abs(r-8.f)<.45f)f.dot(x,y,35);
  if(dot>=0.f&&cross>=-.5f&&cross<4.f)f.dot(x,y,gray(210.f*(1.f-std::max(0.f,cross)/4.f)));
 }
 for(unsigned i=0;i<5;++i){
  const float b=static_cast<float>(i)*2.399f+t*.009f,rad=2.f+static_cast<float>(i);
  const float delta=std::fmod(a-b+tau*1000.f,tau);
  soft_dot(targets,8.5f+rad*std::cos(b),16.5f+rad*wave(b),225.f*std::max(0.f,1.f-delta/2.5f));
 }
 composite(f,targets,Blend::add);return f;
}
Frame fireworks(uint64_t elapsed){
 Frame f;
 for(unsigned i=0;i<3;++i){
  const uint64_t phase=elapsed+static_cast<uint64_t>(i)*1300000;
  const auto cycle=phase/3900000;const float age=static_cast<float>(phase%3900000)/1000000.f;
  uint32_t seed=static_cast<uint32_t>(cycle)*0x85ebca6bu+(i+1)*0x9e3779b9u;if(!seed)seed=1;
  const float cx=3.f+static_cast<float>(random_step(seed)%120)/10.f,cy=6.f+static_cast<float>(random_step(seed)%120)/10.f;
  if(age<.85f){const float y=33.f+(cy-33.f)*age/.85f;soft_dot(f,cx,y,255.f);soft_dot(f,cx,y+2.f,80.f);continue;}
  const float e=age-.85f;if(e>2.6f)continue;
  Frame burst;
  for(unsigned j=0;j<18;++j){
   const float a=static_cast<float>(random_step(seed)%4096)*tau/4096.f,speed=2.f+static_cast<float>(random_step(seed)%55)/10.f;
   const float vx=std::cos(a)*speed,vy=wave(a)*speed;
   for(unsigned k=0;k<4;++k){
    const float q=std::max(0.f,e-static_cast<float>(k)*.065f);
    soft_dot(burst,cx+vx*q,cy+vy*q+2.3f*q*q,240.f*(1.f-e/2.6f)*(1.f-static_cast<float>(k)*.22f));
   }
  }
  composite(f,burst,Blend::add);
 }
 return f;
}
Frame clockwork(float t){
 Frame f;
 for(int y=0;y<height;y+=6){
  const float phase=t*.095f+static_cast<float>(y)*.12f;
  for(int x=0;x<width;++x){
   const float q=static_cast<float>(x)*.8f+(y/6%2?phase:-phase);
   const float pulse=wave(q);
   f.rect(x,y,1,4,gray(25.f+215.f*std::max(0.f,pulse)),true);
  }
  const int pos=static_cast<int>(std::round(8.5f+8.f*wave(phase)));
  f.dot(pos,y+4,255);
 }
 return f;
}
Frame plasma(float t){
 Frame f;
 // Separable waves avoid hundreds of repeated transcendental evaluations.
 std::array<float,width> xs{};std::array<float,height> ys{};
 for(int x=0;x<width;++x)xs[static_cast<unsigned>(x)]=wave(static_cast<float>(x)*.52f+t*.07f);
 for(int y=0;y<height;++y)ys[static_cast<unsigned>(y)]=wave(static_cast<float>(y)*.31f-t*.09f);
 for(int y=0;y<height;++y)for(int x=0;x<width;++x){
  const float v=xs[static_cast<unsigned>(x)]+ys[static_cast<unsigned>(y)]+wave(static_cast<float>(x+y)*.23f+t*.035f);
  f.dot(x,y,gray(127.5f+42.5f*v));
 }
 return f;
}
Frame julia(float t){
 Frame f;const float cr=-.72f+.12f*wave(t*.021f),ci=.22f+.15f*wave(t*.017f);
 const float zoom=1.05f+.32f*wave(t*.013f);
 for(int y=0;y<height;++y)for(int x=0;x<width;++x){
  float a=(static_cast<float>(x)-8.5f)*.15f*zoom,b=(static_cast<float>(y)-16.5f)*.12f*zoom;
  unsigned n=0;while(n<22&&a*a+b*b<4.f){const float next=a*a-b*b+cr;b=2.f*a*b+ci;a=next;++n;}
  f.dot(x,y,static_cast<uint8_t>(n==22?240:std::min(220u,n*11u)));
 }
 return f;
}
Frame life(uint64_t elapsed){
 // Restart from a deterministic seed each 12-second chapter; bounded seek.
 const uint64_t chapter=elapsed/12000000;
 const unsigned generation=static_cast<unsigned>((elapsed%12000000)/400000);
 uint32_t seed=static_cast<uint32_t>(chapter)*0x9e3779b9u+0x51f3u;if(!seed)seed=1;
 std::array<uint8_t,width*height> cells{},next{},trail{};
 for(auto& c:cells)c=static_cast<uint8_t>(random_step(seed)%5<2);
 for(unsigned step=0;step<=generation;++step){
  for(int y=0;y<height;++y)for(int x=0;x<width;++x){
   const unsigned i=static_cast<unsigned>(y*width+x);unsigned count=0;
   for(int dy=-1;dy<=1;++dy)for(int dx=-1;dx<=1;++dx)if(dx||dy)
    count+=cells[static_cast<unsigned>(((y+dy+height)%height)*width+(x+dx+width)%width)];
   next[i]=static_cast<uint8_t>(count==3||(cells[i]&&count==2));
   trail[i]=cells[i]?255:static_cast<uint8_t>(trail[i]*2u/3u);
  }
  cells=next;
 }
 Frame f;f.pixels=trail;return f;
}
float terrain(float x,float z){return 2.5f+1.4f*wave(x*.48f)+1.1f*wave(z*.36f)+.8f*wave(x*.32f+z*.27f);}
Frame voxel(float t){
 Frame f;const float travel=t*.12f,camera=5.4f+.5f*wave(t*.025f);
 for(int x=0;x<width;++x){
  int ceiling=height;
  for(int step=1;step<=24&&ceiling>0;++step){
   const float z=static_cast<float>(step)*.7f;
   const float wx=(static_cast<float>(x)-8.5f)*z*.12f+2.f*wave(t*.03f);
   const float h=terrain(wx,travel+z);
   const int top=std::clamp(static_cast<int>(16.f+(camera-h)*12.f/z),0,height);
   const float shade=205.f-static_cast<float>(step)*6.f+20.f*(terrain(wx+.25f,travel+z)-h);
   for(int y=top;y<ceiling;++y)f.dot(x,y,gray(shade));
   ceiling=std::min(ceiling,top);
  }
 }
 return f;
}
void soft_line(Frame& f,float x,float y,float x2,float y2,float level){
 const int count=std::max(1,static_cast<int>(std::ceil(std::max(std::abs(x2-x),std::abs(y2-y))*2.f)));
 for(int i=0;i<=count;++i){const float q=static_cast<float>(i)/static_cast<float>(count);soft_dot(f,x+(x2-x)*q,y+(y2-y)*q,level);}
}
Frame walker(float t){
 Frame f,limbs;const float phase=t*.23f,cx=8.5f+2.f*wave(t*.035f),hip=18.f+.7f*wave(phase*2.f);
 const float shoulder=hip-7.f;
 soft_line(f,cx,hip,cx,shoulder,220);
 for(unsigned side=0;side<2;++side){
  const float a=phase+static_cast<float>(side)*tau*.5f,sign=side?1.f:-1.f;
  const float kneeX=cx+sign*2.f+2.4f*wave(a),kneeY=hip+5.f;
  const float footX=cx+sign*2.5f+4.f*wave(a),footY=29.f-3.f*std::max(0.f,std::cos(a));
  soft_line(limbs,cx,hip,kneeX,kneeY,180);soft_line(limbs,kneeX,kneeY,footX,footY,240);
  const float elbowX=cx+sign*3.f-2.f*wave(a),elbowY=shoulder+4.f;
  soft_line(limbs,cx,shoulder,elbowX,elbowY,150);soft_line(limbs,elbowX,elbowY,elbowX-wave(a)*2.f,elbowY+4.f,220);
 }
 for(int y=-2;y<=2;++y)for(int x=-2;x<=2;++x)if(x*x+y*y<=5)soft_dot(f,cx+static_cast<float>(x),shoulder-3.f+static_cast<float>(y),210);
 composite(f,limbs,Blend::maximum);
 for(int x=0;x<width;++x)if((x+static_cast<int>(t*.3f))%4==0)f.dot(x,31,80);
 return f;
}
Frame morph(float t){
 Frame f;const float a=t*.025f,c=std::cos(a),s=wave(a),blend=.5f+.5f*wave(t*.035f);
 for(int y=0;y<height;++y)for(int x=0;x<width;++x){
  const float dx=static_cast<float>(x)-8.5f,dy=static_cast<float>(y)-16.5f;
  const float u=dx*c-dy*s,v=dx*s+dy*c;
  const float circle=std::sqrt(u*u+v*v)-6.f;
  const float bx=std::abs(u)-4.8f,by=std::abs(v)-4.8f;
  const float square=std::sqrt(std::max(0.f,bx)*std::max(0.f,bx)+std::max(0.f,by)*std::max(0.f,by))+std::min(0.f,std::max(bx,by));
  const float d=circle*(1.f-blend)+square*blend;
  f.dot(x,y,gray(230.f-std::abs(d)*100.f));
 }
 return f;
}
Frame raycast(float t){
 // Analytic ray intersections with two moving spheres and a floor.
 Frame f;
 const float centers[2][3]={{2.f*wave(t*.06f),-.7f,4.5f},{1.8f*std::cos(t*.047f),.8f,6.f}};
 for(int y=0;y<height;++y)for(int x=0;x<width;++x){
  float dx=(static_cast<float>(x)-8.5f)*.085f,dy=(16.5f-static_cast<float>(y))*.07f,dz=1.f;
  const float norm=1.f/std::sqrt(dx*dx+dy*dy+1.f);dx*=norm;dy*=norm;dz*=norm;
  float nearest=100.f,light=0.f;
  if(dy<-.03f){nearest=-1.8f/dy;const int tile=static_cast<int>(std::floor(dx*nearest))+static_cast<int>(std::floor(dz*nearest+t*.07f));light=(tile%2?35.f:85.f)/(1.f+nearest*.08f);}
  for(const auto& p:centers){
   const float dot=dx*p[0]+dy*p[1]+dz*p[2],disc=dot*dot-(p[0]*p[0]+p[1]*p[1]+p[2]*p[2]-1.45f*1.45f);
   if(disc<0.f)continue;
   const float hit=dot-std::sqrt(disc);
   if(hit<=0.f||hit>=nearest)continue;
   nearest=hit;const float nx=(dx*hit-p[0])/1.45f,ny=(dy*hit-p[1])/1.45f,nz=(dz*hit-p[2])/1.45f;
   light=30.f+220.f*std::max(0.f,-.4f*nx+.6f*ny-.69f*nz);
  }
  f.dot(x,y,gray(light));
 }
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
  case Scene::squares:return squares(static_cast<float>(elapsed_us%4000000)*.000012f);
  case Scene::burning_fuse:return fuse(tick);
  case Scene::lightning_strike:return lightning(tick);
  case Scene::meshed_gears:return gears(static_cast<float>(elapsed_us%140000000)*.000012f);
  case Scene::interference:return interference(t);
  case Scene::orbital_trails:return orbits(t);
  case Scene::star_tunnel:return tunnel(t);
  case Scene::melstars:return melstars(elapsed_us);
  case Scene::hypercube:return hypercube(t);
  case Scene::event_horizon:return horizon(t);
  case Scene::dna:return dna(t);
  case Scene::moire:return moire(t);
  case Scene::radar:return radar(t);
  case Scene::fireworks:return fireworks(elapsed_us);
  case Scene::digital_clockwork:return clockwork(t);
  case Scene::plasma:return plasma(t);
  case Scene::julia:return julia(t);
  case Scene::life:return life(elapsed_us);
  case Scene::voxel_flight:return voxel(t);
  case Scene::walker:return walker(t);
  case Scene::morph:return morph(t);
  case Scene::raycast:return raycast(t);
  default:return {};
 }
}
}
