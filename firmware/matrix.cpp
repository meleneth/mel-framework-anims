#include "matrix.hpp"
#include <algorithm>
namespace mel {
bool Matrix::page(uint8_t p){const std::array<uint8_t,2> unlock{0xfe,0xc5},select{0xfd,p};return bus_.write(unlock)&&bus_.write(select);}
bool Matrix::reg(uint8_t p,uint8_t addr,uint8_t value){const std::array<uint8_t,2> data{addr,value};return page(p)&&bus_.write(data);}
bool Matrix::block(uint8_t p,unsigned offset,std::span<const uint8_t> values){if(values.size()>180||offset+values.size()>(p%2==0?180u:171u))return false;std::array<uint8_t,181> data{};data[0]=static_cast<uint8_t>(offset);std::copy(values.begin(),values.end(),data.begin()+1);return page(p)&&bus_.write({data.data(),values.size()+1});}
bool Matrix::fail(){off();return false;}
bool Matrix::initialize(){
 off();bus_.delay_ms(10);bus_.enable(true);bus_.delay_ms(10);
 // DVT and later mapping, eight scan switches. Conservative scaling
 // of 50 follows Framework's lower stock limit (including 10k boards).
 Registers scale{};for(auto i:mapping)scale[i]=50;
 Registers zero{};
 if(!reg(4,0x3f,0xae))return fail();
 bus_.delay_ms(10);
 if(!reg(4,0,0x10)||!reg(4,1,0xff)||!reg(4,0x36,0)||
    !block(2,0,{scale.data(),180})||!block(3,0,{scale.data()+180,171})||
    !block(0,0,{zero.data(),180})||!block(1,0,{zero.data()+180,171})||
    !reg(4,0,0x11))return fail();
 last_=zero;ready_=true;return true;
}
bool Matrix::present(const Pixels& pixels){
 if(!ready_)return false;
 const auto next=map_pixels(pixels);
 for(unsigned p=0;p<2;++p){
  const unsigned base=p*180,n=p==0?180u:171u;
  unsigned first=0;while(first<n&&last_[base+first]==next[base+first])++first;
  if(first==n)continue;
  unsigned end=n;while(end>first&&last_[base+end-1]==next[base+end-1])--end;
  // One contiguous run per page: bounded overhead even for dense changes.
  if(!block(static_cast<uint8_t>(p),first,{next.data()+base+first,end-first}))return fail();
 }
 last_=next;return true;
}
}
