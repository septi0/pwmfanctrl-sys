import os
from contextlib import contextmanager
from typing import TextIO, Generator

__all__ = ['SysGPIO', 'SysGPIOError']

class SysGPIOError(Exception):
    """Base class for SysPWM exceptions."""
    pass

class SysGPIO:
    def __init__(self, gpio_pin: int) -> None:
        self._gpio_pin: int = gpio_pin
        
        self._gpio_path: str = f'/sys/class/gpio'
        self._pin_path: str = f'{self._gpio_path}/gpio{self._gpio_pin}'
        
    def set_direction(self, direction: str) -> None:
        """Set the direction of the GPIO pin."""
        self._ensure_pin_exists()
        
        if direction not in ['in', 'out']:
            raise ValueError("Direction must be either 'in' or 'out'")
        
        self._write('direction', direction)
        
    def set_value(self, value: int) -> None:
        """Set the value of the GPIO pin."""
        self._ensure_pin_exists()
        
        if value not in [0, 1]:
            raise ValueError("Value must be either 0 or 1")
        
        self._write('value', str(value))
        
    def set_edge(self, edge: str) -> None:
        """Set the edge detection for the GPIO pin."""
        self._ensure_pin_exists()
        
        if edge not in ['none', 'rising', 'falling', 'both']:
            raise ValueError("Edge must be one of: 'none', 'rising', 'falling', 'both'")
        
        self._write('edge', edge)
        
    def get_direction(self) -> str:
        """Get the current direction of the GPIO pin."""
        self._ensure_pin_exists()
        
        return self._read('direction')
        
    def get_value(self) -> int:
        """Get the current value of the GPIO pin."""
        self._ensure_pin_exists()
        
        return int(self._read('value'))
    
    def get_edge(self) -> str:
        """Get the current edge detection setting of the GPIO pin."""
        self._ensure_pin_exists()
        
        return self._read('edge')
        
    def release(self) -> None:
        """Release the GPIO pin."""
        self._unexport_pin()
    
    @contextmanager
    def value_fd(self) -> Generator[TextIO, None, None]:
        """Context manager to read a file from the GPIO pin."""
        self._ensure_pin_exists()
        
        path = f'{self._pin_path}/value'
        
        try:
            f = open(path, 'r+')
            
            yield f
        except IOError as e:
            raise SysGPIOError(f'Failed to read from {path}: {e}') from e
        finally:
            f.close()
    
    def _ensure_pin_exists(self) -> None:
        if not os.path.exists(self._pin_path):
            self._export_pin()
        
    def _export_pin(self) -> None:
        try:
            with open(f'{self._gpio_path}/export', 'w') as f:
                f.write(str(self._gpio_pin))
        except IOError as e:
            raise SysGPIOError(f'GPIO pin {self._gpio_pin} does not exist on the system. Did you enable it in kernel?') from e
        
    def _unexport_pin(self) -> None:
        if os.path.exists(self._pin_path):
            try:
                with open(f'{self._gpio_path}/unexport', 'w') as f:
                    f.write(str(self._gpio_pin))
            except IOError as e:
                raise SysGPIOError(f'Failed to unexport GPIO pin {self._gpio_pin}: {e}') from e
        else:
            raise SysGPIOError(f'GPIO pin {self._gpio_pin} does not exist')
        
    def _read(self, filename: str) -> str:
        path = f'{self._pin_path}/{filename}'
        
        try:
            with open(path, 'r') as f:
                return f.read().strip()
        except IOError as e:
            raise SysGPIOError(f'Failed to read from {path}: {e}') from e
            
    def _write(self, filename: str, value: str) -> None:
        path = f'{self._pin_path}/{filename}'
        
        try:
            with open(path, 'w') as f:
                f.write(value)
        except IOError as e:
            raise SysGPIOError(f'Failed to write to {path}: {e}') from e