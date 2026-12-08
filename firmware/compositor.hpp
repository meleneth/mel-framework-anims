#pragma once
#include "engine.hpp"
namespace mel {
enum class Blend:uint8_t { over, add, maximum, multiply };
constexpr unsigned mix(unsigned a,unsigned b,unsigned alpha){
 return (a*(255-alpha)+b*alpha+127)/255;
}
// A mask is independent of luminance: black can be opaque.
inline void composite(Frame& dst,const Frame& src,Blend mode=Blend::over,uint8_t opacity=255,const Frame* mask=nullptr){
 for(unsigned i=0;i<dst.pixels.size();++i){
  const unsigned a=dst.pixels[i],b=src.pixels[i];
  unsigned value=b;
  switch(mode){
   case Blend::over:break;
   case Blend::add:value=std::min(255u,a+b);break;
   case Blend::maximum:value=std::max(a,b);break;
   case Blend::multiply:value=(a*b+127)/255;break;
  }
  const unsigned alpha=mask?(static_cast<unsigned>(opacity)*mask->pixels[i]+127)/255:opacity;
  dst.pixels[i]=static_cast<uint8_t>(mix(a,value,alpha));
 }
}
}
