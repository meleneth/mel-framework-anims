#include "matrix.hpp"
#include "protocol.hpp"
#include "pico/stdlib.h"
#include "pico/stdio_usb.h"
#include "hardware/i2c.h"
#include "tusb.h"
namespace {
class Bus final:public mel::MatrixBus {
public:
 Bus(){gpio_init(29);gpio_put(29,false);gpio_set_dir(29,GPIO_OUT);i2c_init(i2c1,1000000);gpio_set_function(26,GPIO_FUNC_I2C);gpio_set_function(27,GPIO_FUNC_I2C);gpio_pull_up(26);gpio_pull_up(27);}
 bool write(std::span<const uint8_t> data) override{return i2c_write_timeout_us(i2c1,0x30,data.data(),data.size(),false,5000)==static_cast<int>(data.size());}
 void delay_ms(unsigned n) override{sleep_ms(n);}
 void enable(bool v) override{gpio_put(29,v);}
};
}
int main(){
 Bus bus;mel::Matrix matrix(bus);stdio_init_all();
 // Detect the active-low EC sleep signal using the upstream pull test.
 gpio_init(0);gpio_pull_up(0);sleep_us(100);bool sleep_present=!gpio_get(0);
 gpio_pull_down(0);sleep_us(100);sleep_present=sleep_present||gpio_get(0);
 mel::Controller controller;mel::Decoder decoder;
 uint64_t deadline=0,retry=0;bool active=false;
 while(true){
  for(unsigned i=0;i<128;++i){int ch=getchar_timeout_us(0);if(ch<0)break;if(auto p=decoder.push(static_cast<uint8_t>(ch))){auto response=mel::encode(controller.handle(*p,time_us_64()));for(unsigned j=0;j<response.size;++j)putchar_raw(response.bytes[j]);}}
  const auto now=time_us_64();controller.advance(now);
  const bool awake=tud_mounted()&&!tud_suspended()&&(!sleep_present||gpio_get(0));
  if(!awake){if(active)matrix.off();active=false;deadline=now;}
  else if(!active&&now>=retry){active=matrix.initialize();retry=now+1000000;deadline=now;}
  else if(active&&now>=deadline){
   const auto period=1000000u/controller.fps;
   deadline+=((now-deadline)/period+1)*period;
   if(!matrix.present(controller.engine.frame(now).viewport(controller.side))){active=false;retry=now+1000000;}
  }
  tight_loop_contents();
 }
}
