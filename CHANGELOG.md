# Changelog

User-visible changes per release. Read the "Upgrading" notes before updating a running setup.

## 1.2.0

Upgrading:

- The settings moved from `/var/lib/pwmfanctrl-sys` to `/var/opt/pwmfanctrl-sys` when running as root. Before updating, move `/var/lib/pwmfanctrl-sys/data.db` to `/var/opt/pwmfanctrl-sys/`, or `initialize` applies the defaults (100% speed) until the settings are set again.
