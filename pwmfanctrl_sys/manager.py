import os
import sys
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
    
    def set_data(self, *, fan_speed: int | None = None, fan_frequency: int | None = None, pwm_chip: str | None = None, pwm_channel: int | None = None) -> None:
        """Set the fan settings."""
        if fan_speed is not None and (fan_speed < 0 or fan_speed > 100):
            self._logger.error("Fan speed must be between 0 and 100.")
            return
        
        if fan_frequency is not None and fan_frequency <= 0:
            self._logger.error("Fan frequency must be a positive integer.")
            return
        
        with shelve.open(self._shelve_file, writeback=True) as db:
            if fan_speed is not None:
                db['fan_speed'] = fan_speed
            if fan_frequency is not None:
                db['fan_frequency'] = fan_frequency
            if pwm_chip is not None:
                db['pwm_chip'] = pwm_chip
            if pwm_channel is not None:
                db['pwm_channel'] = pwm_channel
                
        self._logger.info("Settings saved successfully.")
        
        self.initialize()
        
    def reset_data(self) -> None:
        """Reset the fan settings to default values."""
        # clear the shelve data
        with shelve.open(self._shelve_file, writeback=True) as db:
            db.clear()
            
        self._logger.info("Settings reset to default values.")
        
        self.initialize()
        
    def read_PWM_values(self) -> None:
        """Read the current PWM settings for the fan."""
        # get required data from shelve
        with shelve.open(self._shelve_file) as db:
            pwm_chip = db.get('pwm_chip', 'pwmchip0')
            pwm_channel = db.get('pwm_channel', 0)

        pwm = SysPWM(pwm_chip, pwm_channel)
        
        try:
            period = pwm.get_period()
            duty_cycle = pwm.get_duty_cycle()
        except Exception as e:
            self._logger.error(f"Failed to read PWM data: {e}")
            return
        
        fan_speed = int(duty_cycle / period * 100) # Convert duty cycle to percentage
        fan_frequency = int(1 / (period * 1e-9)) # Convert period to frequency in Hz

        self._logger.info(f"Current PWM settings on chip '{pwm_chip}', channel {pwm_channel}:")
        self._logger.info(f"Speed: {fan_speed:.2f}%, Frequency: {fan_frequency}Hz")
        
    def read_tach_value(self, gpio_pin: int) -> None:
        """Read the current tachometer value for the fan."""
        
        try:
            rpm = self._do_read_tach_value(gpio_pin, duration = 3)
        except KeyboardInterrupt:
            self._logger.info("Tachometer reading interrupted by user")
            return
        except Exception as e:
            self._logger.error(f"Failed to read tachometer value: {e}")
            return
        
        self._logger.info(f"Fan speec: {rpm:.2f} RPM from GPIO pin {gpio_pin}.")
            
        
    def initialize(self) -> None:
        # get required data from shelve
        with shelve.open(self._shelve_file) as db:
            fan_speed = db.get('fan_speed', self._defaults['fan_speed'])
            fan_frequency = db.get('fan_frequency', self._defaults['fan_frequency'])
            pwm_chip = db.get('pwm_chip', self._defaults['pwm_chip'])
            pwm_channel = db.get('pwm_channel', self._defaults['pwm_channel'])

        pwm = SysPWM(pwm_chip, pwm_channel)
        
        period = int(1 / fan_frequency * 1e9)  # Convert frequency to period in nanoseconds
        duty_cycle = int(fan_speed / 100 * period) # Convert speed percentage to duty cycle in nanoseconds
        
        try:
            pwm.enable()
            pwm.set_period(period)
            pwm.set_duty_cycle(duty_cycle)
            pwm.set_polarity('normal')
        except Exception as e:
            self._logger.error(f"Failed to initialize fan: {e}")
            return

        self._logger.info(f"Fan initialized on chip '{pwm_chip}', channel {pwm_channel} with settings: ")
        self._logger.info(f"Speed: {fan_speed}%, Frequency: {fan_frequency}Hz")
        
    def release(self) -> None:
        # get required data from shelve
        with shelve.open(self._shelve_file) as db:
            pwm_chip = db.get('pwm_chip', 'pwmchip0')
            pwm_channel = db.get('pwm_channel', 0)

        pwm = SysPWM(pwm_chip, pwm_channel)
        
        try:
            pwm.disable()
            pwm.release()
        except Exception as e:
            self._logger.error(f"Failed to release fan control: {e}")
            return
        
        # clear the shelve data
        with shelve.open(self._shelve_file, writeback=True) as db:
            db.clear()

        self._logger.info("Fan control released. System can manage the fan now.")
        
    def _is_venv(self) -> bool:
        return sys.prefix != getattr(sys, 'base_prefix', sys.prefix)
    
    def _get_shelve_filepath(self) -> str:
        if self._is_venv():
            filepath = os.path.join(sys.prefix, 'var', 'data.db')
        elif os.getuid() == 0:
            filepath = '/var/lib/pwmfanctrl-sys/data.db'
        else:
            filepath = os.path.expanduser(f'~/.pwmfanctrl-sys/data.db')

        directory = os.path.dirname(filepath)
        
        if not os.path.exists(directory):
            os.makedirs(directory)
            
        return filepath
        
    def _do_read_tach_value(self, gpio_pin: int, *, duration: int = 5) -> float | None:
        pwm = SysGPIO(gpio_pin)
        
        pwm.set_direction('in')  # Set GPIO pin as input
        pwm.set_edge('rising')  # Set edge detection to rising
        
        with pwm.value_fd() as f:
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