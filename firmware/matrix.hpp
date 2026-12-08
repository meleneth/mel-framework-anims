#pragma once
#include <array>
#include <cstdint>
#include <span>
namespace mel {
using Pixels=std::array<uint8_t,306>;
using Registers=std::array<uint8_t,351>;
inline constexpr std::array<uint16_t,306> mapping={
0,30,60,90,120,150,180,210,275,
1,31,61,91,121,151,181,211,276,
2,32,62,92,122,152,182,212,277,
3,33,63,93,123,153,183,213,278,
4,34,64,94,124,154,184,214,274,
5,35,65,95,125,155,185,215,284,
6,36,66,96,126,156,186,216,285,
7,37,67,97,127,157,187,217,286,
8,38,68,98,128,158,188,218,287,
9,39,69,99,129,159,189,219,283,
10,40,70,100,130,160,190,220,293,
11,41,71,101,131,161,191,221,294,
12,42,72,102,132,162,192,222,295,
13,43,73,103,133,163,193,223,292,
14,44,74,104,134,164,194,224,302,
15,45,75,105,135,165,195,225,303,
16,46,76,106,136,166,196,226,304,
17,47,77,107,137,167,197,227,301,
18,48,78,108,138,168,198,228,311,
19,49,79,109,139,169,199,229,312,
20,50,80,110,140,170,200,230,313,
21,51,81,111,141,171,201,231,310,
22,52,82,112,142,172,202,232,320,
23,53,83,113,143,173,203,233,321,
24,54,84,114,144,174,204,234,322,
25,55,85,115,145,175,205,235,319,
26,56,86,116,146,176,206,236,329,
27,57,87,117,147,177,207,237,330,
28,58,88,118,148,178,208,238,331,
29,59,89,119,149,179,209,239,328,
270,279,288,297,306,315,324,333,338,
271,280,289,298,307,316,325,334,339,
272,281,290,299,308,317,326,335,340,
273,282,291,300,309,318,327,336,337
};
constexpr Registers map_pixels(const Pixels& pixels){Registers out{};for(unsigned i=0;i<pixels.size();++i)out[mapping[i]]=pixels[i];return out;}
class MatrixBus {
public:
 virtual ~MatrixBus()=default;
 virtual bool write(std::span<const uint8_t>)=0;
 virtual void delay_ms(unsigned)=0;
 virtual void enable(bool)=0;
};
class Matrix {
 MatrixBus& bus_;
 Registers last_{};
 bool ready_=false;
 bool page(uint8_t p);
 bool reg(uint8_t p,uint8_t addr,uint8_t value);
 bool block(uint8_t p,unsigned offset,std::span<const uint8_t> values);
 bool fail();
public:
 explicit Matrix(MatrixBus& bus):bus_(bus){}
 bool initialize();
 bool present(const Pixels& pixels);
 void off(){bus_.enable(false);ready_=false;}
};
}
