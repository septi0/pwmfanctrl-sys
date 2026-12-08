import sys
import argparse
from pwmfanctrl_sys.manager import PWMFanCtrlSys
from pwmfanctrl_sys.info import __app_name__, __version__, __description__

def main():
    # get args from command line
    parser = argparse.ArgumentParser(description=__description__)
    
    parser.add_argument('--version', action='version', version=f'{__app_name__} {__version__}')

    subparsers = parser.add_subparsers(title="Commands", dest="command")
    
    set_parser = subparsers.add_parser('set', help='Set the fan data')
    
    set_parser.add_argument('--fan-speed', dest='fan_speed', type=int, help='Set fan speed (0-100%%). If not given, the saved value is kept (default 100%%)')
    set_parser.add_argument('--fan-frequency', dest='fan_frequency', type=int, help='Set fan frequency (Hz). If not given, the saved value is kept (default 25000Hz)')
    set_parser.add_argument('--pwm-chip', dest='pwm_chip', type=str, help='Set the PWM chip to use. If not given, the saved value is kept (default pwmchip0)')
    set_parser.add_argument('--pwm-channel', dest='pwm_channel', type=int, help='Set the PWM channel to use. If not given, the saved value is kept (default 0)')
    
    reset_parser = subparsers.add_parser('reset', help='Reset the fan data to default values')
    
    read_pwm_parser = subparsers.add_parser('read-pwm', help='Read the current PWM values for the fan')
    
    read_tach_parser = subparsers.add_parser('read-tach', help='Read the current tachometer value for the fan')
    
    read_tach_parser.add_argument('--gpio-pin', dest='gpio_pin', type=int, required=True, help='Set the GPIO pin to read the tachometer value from')
    
    initialize_parser = subparsers.add_parser('initialize', help='(re)initialize the fan with the last set data')
    
    release_parser = subparsers.add_parser('release', help='Release the fan control, allowing the system to manage it, until the next set or reset')

    args = parser.parse_args()
    
    pwmfanctrl_sys = PWMFanCtrlSys()
    
    if args.command == 'set':
        data = {}
        
        value_set = False
        params = ['fan_speed', 'fan_frequency', 'pwm_chip', 'pwm_channel']
        
        for arg in params:
            data[arg] = getattr(args, arg)
            
            if data[arg] is not None:
                value_set = True
                
        if not value_set:
            parser.error("At least one of " + ', '.join(params) + " must be set.")
        
        ok = pwmfanctrl_sys.set_data(**data)
    elif args.command == 'initialize':
        ok = pwmfanctrl_sys.initialize()
    elif args.command == 'reset':
        ok = pwmfanctrl_sys.reset_data()
    elif args.command == 'read-pwm':
        ok = pwmfanctrl_sys.read_PWM_values()
    elif args.command == 'read-tach':
        ok = pwmfanctrl_sys.read_tach_value(args.gpio_pin)
    elif args.command == 'release':
        ok = pwmfanctrl_sys.release()
    else:
        parser.print_help()
        ok = True

    sys.exit(0 if ok else 1)