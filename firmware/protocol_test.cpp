#include "protocol.hpp"
#include <cstdlib>
#define CHECK(x) do {if(!(x))std::abort();}while(false)
int main(){
 mel::Packet p;p.op=2;p.seq=0x1234;p.size=9;p.data[0]=1;p.data[1]=100;
 auto w=mel::encode(p);mel::Decoder d;std::optional<mel::Packet> received;
 for(unsigned i=0;i<w.size;++i){auto v=d.push(w.bytes[i]);if(v)received=v;else CHECK(i+1<w.size);}
 CHECK(received&&received->seq==p.seq&&received->data==p.data);
 mel::Controller c;CHECK(c.handle(*received,20).data[0]==0);c.advance(99);CHECK(c.engine.scene==mel::Scene::barber_pole);c.advance(100);CHECK(c.engine.scene==mel::Scene::panels&&c.engine.start==100);
 CHECK(c.handle(p,101).data[0]==static_cast<uint8_t>(mel::Error::late));
 p.data[0]=99;CHECK(c.handle(p,0).data[0]!=0);CHECK(c.engine.scene==mel::Scene::panels);
 w.bytes[9]^=1;for(unsigned i=0;i<w.size;++i)CHECK(!d.push(w.bytes[i]));CHECK(d.errors>0);
 w=mel::encode(p);received.reset();for(unsigned i=0;i<w.size;++i)if(auto v=d.push(w.bytes[i]))received=v;CHECK(received);
 mel::Packet rate;rate.op=5;rate.size=2;rate.data[0]=144;CHECK(c.handle(rate,0).data[0]==0&&c.fps==144);rate.data[1]=1;CHECK(c.handle(rate,0).data[0]!=0&&c.fps==144);
 const std::array<uint8_t,9> check{'1','2','3','4','5','6','7','8','9'};CHECK(mel::crc16(check)==0x29b1);
 mel::Packet stats;stats.op=8;c.stats.rendered=0x1234;c.stats.presented=2;
 const auto reply=c.handle(stats,99);CHECK(reply.size==121&&reply.data[0]==0);
 CHECK(reply.data[1]==99&&reply.data[9]==0x34&&reply.data[10]==0x12&&reply.data[17]==2);
 stats.size=1;CHECK(c.handle(stats,100).data[0]==static_cast<uint8_t>(mel::Error::bad_length));
 mel::Packet boot;boot.op=9;boot.size=4;
 CHECK(!c.boot_requested&&!c.armed);CHECK(c.handle(boot,0).data[0]!=0&&!c.boot_requested);
 boot.data[0]='B';boot.data[1]='O';boot.data[2]='O';boot.data[3]='T';
 CHECK(c.handle(boot,0).data[0]==0&&c.boot_requested);
 mel::Packet arm;arm.op=10;arm.size=1;arm.data[0]=2;
 CHECK(c.handle(arm,0).data[0]!=0&&!c.armed);
 arm.data[0]=1;CHECK(c.handle(arm,0).data[0]==0&&c.armed);
 arm.data[0]=0;CHECK(c.handle(arm,0).data[0]==0&&!c.armed);
 mel::Packet tr;tr.op=11;tr.size=18;tr.data[0]=2;tr.data[1]=200;tr.data[9]=1;tr.data[10]=100;
 CHECK(c.handle(tr,100).data[0]==0);c.advance(199);CHECK(c.engine.scene==mel::Scene::panels);c.advance(250);CHECK(c.engine.scene==mel::Scene::aurora&&c.engine.start==200&&c.engine.transitioning(250));CHECK(!c.engine.transitioning(300));
 tr.data[9]=99;CHECK(c.handle(tr,100).data[0]!=0);
 mel::Packet program;program.op=13;program.size=29;program.data[0]=100;program.data[8]=2;
 program.data[9]=1;program.data[11]=10;
 program.data[19]=2;program.data[20]=1;program.data[21]=20;program.data[25]=5;
 mel::Controller player;CHECK(player.handle(program,0).data[0]==0);player.advance(99);CHECK(player.current_scene(99)==mel::Scene::barber_pole);
 player.advance(100);CHECK(player.current_scene(100)==mel::Scene::panels);
 CHECK(player.frame(10100).pixels==mel::render(mel::Scene::panels,10000).pixels);
 CHECK(player.current_scene(10100)==mel::Scene::aurora);
 CHECK(player.current_scene(30100)==mel::Scene::panels);
 CHECK(player.frame(30100).pixels==player.frame(60100).pixels);
 auto before=player.frame(12000);mel::Packet manual;manual.op=11;manual.size=18;manual.data[0]=3;manual.data[9]=1;manual.data[10]=100;
 CHECK(player.handle(manual,12000).data[0]==0);CHECK(player.frame(12000).pixels==before.pixels);
 CHECK(player.current_scene(12100)==mel::Scene::lava_lamp);
 program.data[20]=99;CHECK(player.handle(program,0).data[0]!=0);
}
