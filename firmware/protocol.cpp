#include "protocol.hpp"
namespace mel {
namespace {
uint16_t u16(const uint8_t* p){return static_cast<uint16_t>(static_cast<unsigned>(p[0])|(static_cast<unsigned>(p[1])<<8));}
uint64_t u64(const uint8_t* p){uint64_t v=0;for(unsigned i=0;i<8;++i)v|=static_cast<uint64_t>(p[i])<<(8*i);return v;}
void put16(uint8_t* p,uint16_t v){p[0]=static_cast<uint8_t>(v);p[1]=static_cast<uint8_t>(v>>8);}
void put64(uint8_t* p,uint64_t v){for(unsigned i=0;i<8;++i)p[i]=static_cast<uint8_t>(v>>(8*i));}
}
uint16_t crc16(std::span<const uint8_t> bytes){uint32_t crc=65535;for(auto b:bytes){crc^=static_cast<uint32_t>(b)<<8;for(unsigned i=0;i<8;++i)crc=((crc<<1)^((crc&32768)?0x1021u:0u))&65535u;}return static_cast<uint16_t>(crc);}
Wire encode(const Packet& p){Wire w;if(p.size>max_payload)return w;w.size=10u+p.size;auto* b=w.bytes.data();b[0]=0x4d;b[1]=0x46;b[2]=1;b[3]=p.op;put16(b+4,p.seq);put16(b+6,p.size);std::copy_n(p.data.begin(),p.size,b+8);put16(b+8+p.size,crc16({b+2,6u+p.size}));return w;}
void Decoder::discard(unsigned n){std::move(bytes_.begin()+n,bytes_.begin()+used_,bytes_.begin());used_-=n;}
std::optional<Packet> Decoder::push(uint8_t byte){
 if(used_==bytes_.size()){discard(1);++errors;}
 bytes_[used_++]=byte;
 while(used_>=2){
 if(bytes_[0]!=0x4d||bytes_[1]!=0x46){discard(1);continue;}
 if(used_<8)return {};
 const auto size=u16(bytes_.data()+6);
 if(bytes_[2]!=1||size>max_payload){discard(1);++errors;continue;}
 const unsigned total=10u+size;
 if(used_<total)return {};
 if(u16(bytes_.data()+8+size)!=crc16({bytes_.data()+2,6u+size})){discard(1);++errors;continue;}
 Packet p;p.op=bytes_[3];p.seq=u16(bytes_.data()+4);p.size=size;std::copy_n(bytes_.begin()+8,size,p.data.begin());discard(total);return p;
 }
 return {};
}
Frame Controller::frame(uint64_t now) const {
 return active_program_&&now>=active_program_->at?active_program_->program.frame(now-active_program_->at):engine.frame(now);
}
Scene Controller::current_scene(uint64_t now) const {
 return active_program_&&now>=active_program_->at?active_program_->program.scene(now-active_program_->at):engine.scene;
}
uint64_t Controller::current_start(uint64_t now) const {
 return active_program_&&now>=active_program_->at?now-active_program_->program.cue_elapsed(now-active_program_->at):engine.start;
}
void Controller::advance(uint64_t now){
 if(pending_program_&&now>=pending_program_->at){active_program_=pending_program_;pending_program_.reset();}
 if(pending_&&now>=pending_->at){
  const auto p=*pending_;
  if(active_program_){
   const auto image=frame(p.at);
   engine.select(p.id,p.at);
   if(p.type!=Transition::cut&&p.duration)engine.outgoing=Engine::Outgoing{engine.scene,p.at,p.type,p.duration,image};
   active_program_.reset();
  }else engine.select(p.id,p.at,p.type,p.duration);
  pending_.reset();
 }
}
Packet Controller::handle(const Packet& p,uint64_t now){
 Packet r;r.op=static_cast<uint8_t>(p.op|0x80u);r.seq=p.seq;r.size=1;
 auto fail=[&](Error e){r.data[0]=static_cast<uint8_t>(e);return r;};
 if(p.size>max_payload)return fail(Error::bad_length);
 switch(static_cast<Op>(p.op)){
 case Op::hello:if(p.size!=0)return fail(Error::bad_length);r.data[1]=1;r.data[2]=18;r.data[3]=34;r.size=4;break;
 case Op::select:{
 if(p.size!=9)return fail(Error::bad_length);
 if(p.data[0]>=names.size())return fail(Error::bad_value);
 const auto at=u64(p.data.data()+1);
 if(at!=0&&at<now)return fail(Error::late);
 advance(now);pending_program_.reset();pending_=Pending{p.data[0],at==0?now:at};advance(now);break;}
 case Op::status:if(p.size!=0)return fail(Error::bad_length);advance(now);r.data[1]=static_cast<uint8_t>(current_scene(now));r.data[2]=static_cast<uint8_t>(side);put16(r.data.data()+3,static_cast<uint16_t>(fps));put64(r.data.data()+5,current_start(now));r.data[13]=(pending_||pending_program_)?1:0;r.size=14;break;
 case Op::viewport:if(p.size!=1)return fail(Error::bad_length);if(p.data[0]>1)return fail(Error::bad_value);side=p.data[0];break;
 case Op::rate:{if(p.size!=2)return fail(Error::bad_length);const auto hz=u16(p.data.data());if(hz<1||hz>240)return fail(Error::bad_value);fps=hz;break;}
 case Op::clock:if(p.size!=0)return fail(Error::bad_length);put64(r.data.data()+1,now);r.size=9;break;
 case Op::list:if(p.size!=0)return fail(Error::bad_length);for(auto name:names){for(char ch:name)r.data[r.size++]=static_cast<uint8_t>(ch);r.data[r.size++]=0;}break;
 case Op::stats:{
 if(p.size!=0)return fail(Error::bad_length);
 stats.uptime_us=now;
 for(auto value:stats.values()){put64(r.data.data()+r.size,value);r.size+=8;}
 break;}
 case Op::bootsel:
  if(p.size!=4)return fail(Error::bad_length);
  if(p.data[0]!='B'||p.data[1]!='O'||p.data[2]!='O'||p.data[3]!='T')return fail(Error::bad_value);
  boot_requested=true;break;
 case Op::arm:
  if(p.size!=1)return fail(Error::bad_length);
  if(p.data[0]>1)return fail(Error::bad_value);
  armed=p.data[0]!=0;break;
 case Op::transition:{
  if(p.size!=18)return fail(Error::bad_length);
  const auto at=u64(p.data.data()+1),duration=u64(p.data.data()+10);
  if(p.data[0]>=names.size()||p.data[9]<1||p.data[9]>transition_max||!duration||duration>10000000)return fail(Error::bad_value);
  if(at&&at<now)return fail(Error::late);
  advance(now);
  pending_program_.reset();pending_=Pending{p.data[0],at?at:now,static_cast<Transition>(p.data[9]),duration};advance(now);break;}
 case Op::capabilities:
  if(p.size)return fail(Error::bad_length);
  r.data[1]=7;r.size=2;break;
 case Op::program:{
  if(p.size<9)return fail(Error::bad_length);
  const auto at=u64(p.data.data());
  const unsigned count=p.data[8];
  if(!count||count>32||p.size!=9+count*10)return fail(Error::bad_length);
  if(at&&at<now)return fail(Error::late);
  std::array<Cue,32> cues{};
  for(unsigned i=0;i<count;++i){
   const auto* b=p.data.data()+9+i*10;
   uint32_t duration=0,blend=0;
   for(unsigned j=0;j<4;++j){duration|=static_cast<uint32_t>(b[2+j])<<(8*j);blend|=static_cast<uint32_t>(b[6+j])<<(8*j);}
   cues[i]={static_cast<Scene>(b[0]),static_cast<Transition>(b[1]),duration,blend};
  }
  Program program;
  if(!program.assign({cues.data(),count}))return fail(Error::bad_value);
  advance(now);pending_.reset();pending_program_=ScheduledProgram{program,at?at:now};advance(now);break;}
 case Op::program_status:
  if(p.size)return fail(Error::bad_length);
  advance(now);r.data[1]=active_program_?1:0;r.data[2]=pending_program_?1:0;
  put64(r.data.data()+3,active_program_?active_program_->at:0);
  put64(r.data.data()+11,pending_program_?pending_program_->at:0);r.size=19;break;
 default:return fail(Error::unknown_op);
 }
 return r;
}
}
