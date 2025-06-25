import os

__all__ = ['SysPWM', 'SysPWMError']

class SysPWMError(Exception):
    """Base class for SysPWM exceptions."""
    pass

class SysPWM:
    def __init__(self, pwmchip: str, channel: int = 0) -> None:
        self._pwmchip: str = pwmchip
        self._channel: int = channel
        
        self._pwmchip_path: str = f'/sys/class/pwm/{self._pwmchip}'
        self._channel_path: str = f'{self._pwmchip_path}/pwm{self._channel}'
        
    def enable(self) -> None:
        """Enable the PWM channel."""
        self._ensure_channel_exists()
        
        self._write('enable', '1')
            
    def disable(self) -> None:
        """Disable the PWM channel."""
        self._ensure_channel_exists()
        
        self._write('enable', '0')
            
    def set_period(self, period_ns: int) -> None:
        """Set the period of the PWM channel."""
        self._ensure_channel_exists()
        
        if period_ns <= 0:
            raise ValueError("Period must be a positive integer.")
        
        self._write('period', str(int(period_ns)))
            
    def set_duty_cycle(self, duty_cycle_ns: int) -> None:
        """Set the duty cycle of the PWM channel."""
        self._ensure_channel_exists()
        
        if duty_cycle_ns < 0:
            raise ValueError("Duty cycle must be a non-negative integer.")
        
        self._write('duty_cycle', str(int(duty_cycle_ns)))
            
    def set_polarity(self, polarity: str) -> None:
        """Set the polarity of the PWM channel."""
        self._ensure_channel_exists()
        
        if polarity not in ['normal', 'inversed']:
            raise ValueError("Polarity must be either 'normal' or 'inversed'.")
        
        self._write('polarity', polarity)
            
    def get_period(self) -> int:
        """Get the current period of the PWM channel."""
        self._ensure_channel_exists()
        
        return int(self._read('period'))
        
    def get_duty_cycle(self) -> int:
        """Get the current duty cycle of the PWM channel."""
        self._ensure_channel_exists()
        
        return int(self._read('duty_cycle'))
        
    def get_polarity(self) -> str:
        """Get the polarity of the PWM channel."""
        self._ensure_channel_exists()
        
        return self._read('polarity')
        
    def is_enabled(self) -> bool:
        """Check if the PWM channel is enabled."""
        self._ensure_channel_exists()
        
        return self._read('enable') == '1'
    
    def release(self) -> None:
        """Release the PWM channel."""
        self._unexport_channel()
            
    def _ensure_channel_exists(self) -> None:
        if not os.path.exists(self._channel_path):
            self._export_channel()
        
    def _export_channel(self) -> None:
        try:
            with open(f'{self._pwmchip_path}/export', 'w') as f:
                f.write(str(self._channel))
        except IOError as e:
            raise SysPWMError(f'PWM chip {self._pwmchip} does not exist on the system. Did you enable it in kernel?') from e
        
    def _unexport_channel(self) -> None:
        if os.path.exists(self._channel_path):
            try:
                with open(f'{self._pwmchip_path}/unexport', 'w') as f:
                    f.write(str(self._channel))
            except IOError as e:
                raise SysPWMError(f'Failed to release PWM channel {self._channel} on chip {self._pwmchip}: {e}') from e
        else:
            raise SysPWMError(f'PWM channel {self._channel} does not exist on chip {self._pwmchip}.')  
            
    def _read(self, filename: str) -> str:
        path = f'{self._channel_path}/{filename}'
        
        try:
            with open(path, 'r') as f:
                return f.read().strip()
        except IOError as e:
            raise SysPWMError(f'Failed to read from {path}: {e}') from e
            
    def _write(self, filename: str, value: str) -> None:
        path = f'{self._channel_path}/{filename}'
        
        try:
            with open(path, 'w') as f:
                f.write(value)
        except IOError as e:
            raise SysPWMError(f'Failed to write to {path}: {e}') from e