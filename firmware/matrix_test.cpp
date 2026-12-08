#include "matrix.hpp"
#include <cstdlib>
#include <vector>
#define CHECK(x) do{if(!(x))std::abort();}while(false)
struct Bus:mel::MatrixBus{
 bool enabled=false,good=true;
 std::vector<std::vector<uint8_t>> writes;
 bool write(std::span<const uint8_t> data) override{writes.emplace_back(data.begin(),data.end());return good;}
 void delay_ms(unsigned) override{}
 void enable(bool v) override{enabled=v;}
};
int main(){
 std::array<bool,351> seen{};for(auto i:mel::mapping){CHECK(i<seen.size()&&!seen[i]);seen[i]=true;}
 mel::Pixels p{};p[0]=23;p[305]=42;auto r=mel::map_pixels(p);CHECK(r[0]==23&&r[337]==42);
 Bus b;mel::Matrix m(b);CHECK(!m.present(p));CHECK(m.initialize()&&b.enabled);
 b.writes.clear();CHECK(m.present(p));CHECK(b.writes.size()==6);CHECK(b.writes[2].size()==2&&b.writes[2][1]==23);CHECK(b.writes[5][0]==157&&b.writes[5][1]==42);
 b.writes.clear();CHECK(m.present(p)&&b.writes.empty());p[0]=24;b.good=false;CHECK(!m.present(p)&&!b.enabled);CHECK(!m.present(p));b.good=true;CHECK(m.initialize());CHECK(m.present(p));
}
