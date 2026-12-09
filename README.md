# pwmfanctrl-sys

Sets a fixed PWM fan speed through the Linux sysfs PWM interface (`/sys/class/pwm`), and can read the fan's tachometer through sysfs GPIO.

## Install

On Debian or Ubuntu: `apt install python3-venv`. Then:

```bash
python3 -m venv /opt/pwmfanctrl-sys
/opt/pwmfanctrl-sys/bin/pip install git+https://github.com/septi0/pwmfanctrl-sys.git@v1.2.0
ln -s /opt/pwmfanctrl-sys/bin/pwmfanctrl-sys /usr/local/bin/pwmfanctrl-sys
```

To apply the saved settings at boot, copy [pwmfanctrl-sys.sample.service](pwmfanctrl-sys.sample.service) to `/etc/systemd/system/pwmfanctrl-sys.service`, then:

```bash
systemctl daemon-reload
systemctl enable --now pwmfanctrl-sys
```

## Usage

Run as root, since it writes to sysfs.

```bash
pwmfanctrl-sys set --fan-speed 60 # save and apply, other values stay as they were
pwmfanctrl-sys set --pwm-chip pwmchip0 --pwm-channel 0 --fan-frequency 25000
pwmfanctrl-sys initialize # apply the saved settings (what the service runs)
pwmfanctrl-sys read-pwm # show the current speed and frequency
pwmfanctrl-sys read-tach --gpio-pin 17 # measure RPM for 3 seconds
pwmfanctrl-sys reset # back to the defaults and apply them
pwmfanctrl-sys release # disable the channel and clear the settings, stays released after a reboot until set or reset
```

Defaults: 100% speed, 25 kHz, `pwmchip0`, channel 0.

Settings are saved in `/var/opt/pwmfanctrl-sys/data.db` when run as root, otherwise in `~/.pwmfanctrl-sys/data.db`.

Commands exit with 1 when they fail, so a failed `initialize` shows up as a failed service.

## Disclaimer

This software is provided as is, without any warranty. Use at your own risk. The author is not responsible for any damage caused by this software.

## License

This software is licensed under the GNU GPL v3 or later. See the LICENSE file for more information.
