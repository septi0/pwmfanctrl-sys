import os
import shelve
import logging
import select
import time
from pwmfanctrl_sys.sys_pwm import SysPWM
from pwmfanctrl_sys.sys_gpio import SysGPIO

__all__ = ['PWMFanCtrlSys']

class PWMFanCtrlSys:
    def __init__(self) -> None:
        self._logger: logging.Logger = logging.getLogger()
        
        self._logger.setLevel(logging.INFO)
        
        handler = logging.StreamHandler()
        self._logger.addHandler(handler)
        
        self._shelve_file: str = self._get_shelve_filepath()
        
        self._defaults: dict = {
            'fan_speed': 100,  # Default fan speed in percentage
            'fan_frequency': 25000,  # Default fan frequency in Hz (25kHz)
            'pwm_chip': 'pwmchip0',  # Default PWM chip
            'pwm_channel': 0  # Default PWM channel
        }
    
    def set_data(self, *, fan_speed: int | None = None, fan_frequency: int | None = None, pwm_chip: str | None = None, pwm_channel: int | None = None) -> bool:
        """Set the fan settings."""
        if fan_speed is not None and (fan_speed < 0 or fan_speed > 100):
            self._logger.error("Fan speed must be between 0 and 100.")
            return False
        
        if fan_frequency is not None and fan_frequency <= 0:
            self._logger.error("Fan frequency must be a positive integer.")
            return False
        
        with shelve.open(self._shelve_file, writeback=True) as db:
            if fan_speed is not None:
                db['fan_speed'] = fan_speed
            if fan_frequency is not None:
                db['fan_frequency'] = fan_frequency
            if pwm_chip is not None:
                db['pwm_chip'] = pwm_chip
            if pwm_channel is not None:
                db['pwm_channel'] = pwm_channel
            db.pop('released', None)
        
        self._logger.info("Settings saved successfully.")
        
        return self.initialize()
    
    def reset_data(self) -> bool:
        """Reset the fan settings to default values."""
        # clear the shelve data
        with shelve.open(self._shelve_file, writeback=True) as db:
            db.clear()
        
        self._logger.info("Settings reset to default values.")
        
        return self.initialize()
    
    def read_PWM_values(self) -> bool:
        """Read the current PWM settings for the fan."""
        settings = self._get_settings()
        pwm_chip = settings['pwm_chip']
        pwm_channel = settings['pwm_channel']
        
        pwm = SysPWM(pwm_chip, pwm_channel)
        
        try:
            period = pwm.get_period()
            duty_cycle = pwm.get_duty_cycle()
        except Exception as e:
            self._logger.error(f"Failed to read PWM data: {e}")
            return False
        
        if period <= 0:
            self._logger.info(f"PWM on chip '{pwm_chip}', channel {pwm_channel} is not configured (period is 0).")
            return True
        
        fan_speed = round(duty_cycle * 100 / period) # Convert duty cycle to percentage
        fan_frequency = int(1e9 / period) # Convert period in nanoseconds to frequency in Hz
        
        self._logger.info(f"Current PWM settings on chip '{pwm_chip}', channel {pwm_channel}:")
        self._logger.info(f"Speed: {fan_speed}%, Frequency: {fan_frequency}Hz")
        
        return True
    
    def read_tach_value(self, gpio_pin: int) -> bool:
        """Read the current tachometer value for the fan."""
        
        try:
            rpm = self._do_read_tach_value(gpio_pin, duration = 3)
        except KeyboardInterrupt:
            self._logger.info("Tachometer reading interrupted by user")
            return True
        except Exception as e:
            self._logger.error(f"Failed to read tachometer value: {e}")
            return False
        
        self._logger.info(f"Fan speed: {rpm:.2f} RPM from GPIO pin {gpio_pin}.")
        
        return True
    
    def initialize(self) -> bool:
        with shelve.open(self._shelve_file) as db:
            released = db.get('released', False)
        
        if released:
            self._logger.info("Fan control is released, nothing to initialize. Use set or reset to take it back.")
            return True
        
        settings = self._get_settings()
        fan_speed = settings['fan_speed']
        fan_frequency = settings['fan_frequency']
        pwm_chip = settings['pwm_chip']
        pwm_channel = settings['pwm_channel']
        
        pwm = SysPWM(pwm_chip, pwm_channel)
        
        period = int(1 / fan_frequency * 1e9)  # Convert frequency to period in nanoseconds
        duty_cycle = int(fan_speed / 100 * period) # Convert speed percentage to duty cycle in nanoseconds
        
        try:
            # the kernel rejects a period shorter than the current duty cycle, and any duty cycle while the period is 0
            if pwm.get_duty_cycle() > period:
                pwm.set_duty_cycle(0)
            pwm.set_period(period)
            pwm.set_duty_cycle(duty_cycle)
            pwm.set_polarity('normal')
            pwm.enable()
        except Exception as e:
            self._logger.error(f"Failed to initialize fan: {e}")
            return False
        
        self._logger.info(f"Fan initialized on chip '{pwm_chip}', channel {pwm_channel} with settings: ")
        self._logger.info(f"Speed: {fan_speed}%, Frequency: {fan_frequency}Hz")
        
        return True
    
    def release(self) -> bool:
        settings = self._get_settings()
        
        pwm = SysPWM(settings['pwm_chip'], settings['pwm_channel'])
        
        try:
            pwm.disable()
            pwm.release()
        except Exception as e:
            self._logger.error(f"Failed to release fan control: {e}")
            return False
        
        # clear the settings and remember the release, so initialize at boot doesn't take the fan back
        with shelve.open(self._shelve_file, writeback=True) as db:
            db.clear()
            db['released'] = True
        
        self._logger.info("Fan control released. System can manage the fan now.")
        
        return True
    
    def _get_settings(self) -> dict:
        with shelve.open(self._shelve_file) as db:
            return {key: db.get(key, default) for key, default in self._defaults.items()}
    
    def _get_shelve_filepath(self) -> str:
        if os.getuid() == 0:
            filepath = '/var/lib/pwmfanctrl-sys/data.db'
        else:
            filepath = os.path.expanduser('~/.pwmfanctrl-sys/data.db')
        
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        
        return filepath
    
    def _do_read_tach_value(self, gpio_pin: int, *, duration: int = 5) -> float:
        gpio = SysGPIO(gpio_pin)
        
        gpio.set_direction('in')  # Set GPIO pin as input
        gpio.set_edge('rising')  # Set edge detection to rising
        
        with gpio.value_fd() as f:
            self._logger.info(f"Reading tachometer value from GPIO pin {gpio_pin}...")
            
            poller = select.poll()
            poller.register(f, select.POLLPRI | select.POLLERR)
            
            f.read()
            pulse_count = 0
            start_time = time.time()
            
            while time.time() - start_time < duration:
                events = poller.poll(duration * 1000)
                
                if events:
                    f.seek(0)
                    f.read()
                    pulse_count += 1
        
        return (pulse_count * 60) / (2 * duration)  # Calculate RPM (assuming 2 pulses per revolution)
