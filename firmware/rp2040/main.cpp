#include "matrix.hpp"
#include "protocol.hpp"
#include "default_showcase.hpp"
#include "pico/stdlib.h"
#include "pico/stdio_usb.h"
#include "hardware/i2c.h"
#include "tusb.h"
#include "pico/bootrom.h"
#include "hardware/watchdog.h"
namespace {
class Bus final:public mel::MatrixBus {
 mel::Stats& stats_;
public:
 explicit Bus(mel::Stats& stats):stats_(stats){gpio_init(29);gpio_put(29,false);gpio_set_dir(29,GPIO_OUT);i2c_init(i2c1,1000000);gpio_set_function(26,GPIO_FUNC_I2C);gpio_set_function(27,GPIO_FUNC_I2C);gpio_pull_up(26);gpio_pull_up(27);}
 bool write(std::span<const uint8_t> data) override{
  const auto start=time_us_64();
  const auto count=i2c_write_timeout_us(i2c1,0x30,data.data(),data.size(),false,5000);
  stats_.i2c_us+=time_us_64()-start;
  ++stats_.i2c_transactions;
  if(count>0)stats_.i2c_bytes+=static_cast<uint64_t>(count);
  const bool ok=count==static_cast<int>(data.size());
  if(!ok)++stats_.i2c_errors;
  return ok;
 }
 void delay_ms(unsigned n) override{sleep_ms(n);}
 void enable(bool v) override{gpio_put(29,v);}
};
}
int main(){
 // Never use the SDB pin as a bootloader activity LED.
 gpio_init(29);gpio_put(29,false);gpio_set_dir(29,GPIO_OUT);
 if(watchdog_enable_caused_reboot())reset_usb_boot(0,0);
 watchdog_enable(3000,false);
 mel::Controller controller;
 Bus bus(controller.stats);mel::Matrix matrix(bus);if(!stdio_init_all())reset_usb_boot(0,0);
 gpio_init(0);gpio_pull_up(0);sleep_us(100);bool sleep_present=!gpio_get(0);
 gpio_pull_down(0);sleep_us(100);sleep_present=sleep_present||gpio_get(0);
 // Default playback begins after a recovery window; USB commands are
 // serviced throughout. Watchdog-reset boots still enter ROM instead.
 controller.side=MEL_DEFAULT_SIDE;
 const auto startup_at=time_us_64()+2000000;
 if(!controller.start_default(mel::default_cues,startup_at))reset_usb_boot(0,0);
 controller.armed=true;
 mel::Decoder decoder;auto& stats=controller.stats;
 uint64_t deadline=0,retry=0;bool active=false;
 unsigned previous_fps=controller.fps;
 unsigned consecutive_failures=0;
 while(true){
  watchdog_update();
  for(unsigned i=0;i<128;++i){
   int ch=getchar_timeout_us(0);if(ch<0)break;
   auto p=decoder.push(static_cast<uint8_t>(ch));stats.decode_errors=decoder.errors;
   if(p){auto response=mel::encode(controller.handle(*p,time_us_64()));for(unsigned j=0;j<response.size;++j)putchar_raw(response.bytes[j]);}
  }
  if(controller.boot_requested){matrix.off();sleep_ms(100);reset_usb_boot(0,0);}
  const auto now=time_us_64();controller.advance(now);
  if(previous_fps!=controller.fps){deadline=now;previous_fps=controller.fps;}
  const bool awake=now>=startup_at&&controller.armed&&tud_mounted()&&!tud_suspended()&&(!sleep_present||gpio_get(0));
  if(!awake){if(active)matrix.off();active=false;deadline=now;}
  else if(!active&&now>=retry){
   active=matrix.initialize();if(!active){++stats.init_failures;if(++consecutive_failures>=3){matrix.off();reset_usb_boot(0,0);}}
   retry=time_us_64()+1000000;deadline=time_us_64();
  }
  else if(active&&now>=deadline){
   const auto period=1000000u/controller.fps;
   const auto skipped=(now-deadline)/period;
   stats.missed+=skipped;deadline+=(skipped+1)*period;
   const auto frame=controller.frame(now).viewport(controller.side);
   const auto rendered_at=time_us_64();
   const auto render_time=rendered_at-now;
   ++stats.rendered;stats.render_us+=render_time;
   stats.render_max_us=std::max(stats.render_max_us,render_time);
   const auto transactions=stats.i2c_transactions;
   const bool ok=matrix.present(frame);
   const auto present_time=time_us_64()-rendered_at;
   stats.present_us+=present_time;
   stats.present_max_us=std::max(stats.present_max_us,present_time);
   if(ok){consecutive_failures=0;++stats.presented;if(stats.i2c_transactions!=transactions)++stats.changed_frames;}
   else{active=false;if(++consecutive_failures>=3){matrix.off();reset_usb_boot(0,0);}retry=time_us_64()+1000000;}
  }
  tight_loop_contents();
 }
}
