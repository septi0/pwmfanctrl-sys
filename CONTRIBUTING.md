# Contributing

Bug reports and ideas are welcome as [GitHub issues](https://github.com/septi0/pwmfanctrl-sys/issues). Small fixes can go straight to a pull request. For anything bigger, open an issue first to agree on the approach.

## Overview

pwmfanctrl-sys drives a fan through the kernel's sysfs PWM interface: it exports a PWM channel, sets its period from the fan frequency and its duty cycle from the fan speed, and enables it. The settings are saved in a small datastore, and `initialize`, run by the systemd service at boot, applies them again. `read-tach` counts the tachometer's pulses on a sysfs GPIO pin to measure the RPM. The [README](README.md) covers installation and use.

## Principles

- **Useful.** Every feature solves a real problem for someone controlling a fan from Linux. One whose value isn't clear isn't added.
- **Small.** Only the standard library, and only sysfs. No daemon, no config file: the command line sets everything.
- **Safe by default.** Without saved settings the fan runs at 100%, never slower, and a failed command exits with 1 so the service shows it.
- **Not over-engineered.** The simplest correct design. No options, layers or guards for needs or cases a single board computer won't have.
- **Reuse first.** Find the existing helper or pattern before writing one. One rule lives in one place.

## Releasing

1. Set the new version in `pwmfanctrl_sys/info.py`, the only place it lives.
2. Add the release to `CHANGELOG.md`, with "Upgrading" notes for anything to do before or after updating.
3. Push a `vX.Y.Z` tag.
