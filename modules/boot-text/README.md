# boot-text

## What
The scrolling boot log in place of Omarchy's splash: systemd's `[  OK  ] Started …` lines and the kernel's warnings, from the bootloader to the login screen. Omarchy's own `omarchy-boot-cmdline set 00-hyprconf-boot-text …` adds three parameters to the kernel cmdline: on Limine it writes `/etc/limine-entry-tool.d/00-hyprconf-boot-text.conf`, on systemd-boot `/etc/cmdline.d/00-hyprconf-boot-text.conf` (`bin/omarchy-boot-cmdline:9-11`). `omarchy-boot-rebuild` follows, because with UKIs the cmdline is inside the boot image. Omarchy's hardware fixes take the same two steps (`install/hardware/asus/fix-asus-ptl-display-backlight.sh:11`).

Omarchy's `quiet splash loglevel=0 systemd.show_status=false` lives in `omarchy-defaults.conf`, which the `omarchy-settings` package owns and its migrations rewrite. A drop-in can only append (`+=`) or replace the whole cmdline (`=`, which would have to restate the LUKS and resume parameters) (`/etc/limine-entry-tool.conf`, "Operators"). So this module adds its own values for those keys and makes sure they come later on the line. The kernel and systemd take the last value of a key.

**The `00-` prefix is load-bearing on Limine.** (systemd-boot appends every `/etc/cmdline.d/*.conf` after Omarchy's defaults, in name order — `bin/omarchy-boot-sync:186-205` — so any name lands after them there.) `limine-entry-tool` puts what it reads first *last* on the cmdline. A rebuilt `/boot/limine.conf` shows the order: `/etc/default/limine` first, then the drop-ins in reverse alphabetical order, each file's `+=` lines reversed too. A name sorting before `omarchy-defaults.conf` is therefore what places these values after Omarchy's. A `zz-` name, the first one shipped, placed them before Omarchy's, where they lost. Each value then does this:

- `splash=verbose`: plymouthd checks it before `splash`, wherever each sits ("no default splash because kernel command line has option splash=verbose", in `/usr/bin/plymouthd`), so Plymouth stays but runs in its text mode. Omarchy 4.6's own splash, which draws the busybox initramfs's unlock prompt in place of Plymouth, starts only when `splash` is bare (`/etc/initcpio/hooks/omarchy-splash:14`), so it steps aside and the `encrypt` hook asks on the console.
- `loglevel=4`: linux-omarchy's `CONFIG_CONSOLE_LOGLEVEL_DEFAULT`, which is what a boot without `quiet` prints (warnings and errors).
- `systemd.show_status=true`: systemd reads the last assignment of a key (`carries_param`, `migrations/1791581004.sh`).

**Plymouth stays on purpose, not `plymouth.enable=0`.** mkinitcpio's `systemd` install hook adds no console password agent, so in a systemd initramfs Plymouth is what asks for the passphrase or a FIDO2 PIN ([yubikey](../yubikey/README.md)). In text mode it asks in text. The themed unlock screen goes with the splash, and `omarchy plymouth set` shows nothing until undo. Omarchy's other parameters stay as they are. Its `systemd.tty.term.console=dumb`, the fix for a boot that hangs on a black screen 1 in 10, leaves the status lines uncoloured.

## Requires
A boot loader Omarchy manages (`omarchy-boot-backend --managed`: Limine or systemd-boot; on any other the module says so and skips), plus `sudo` and a terminal. No packages. A re-run with the parameters already in place (`omarchy-boot-cmdline get`) asks for nothing. Under `--no-packages` or without a terminal it prints one pointer line and skips. When `omarchy-boot-rebuild` fails, the previous images stay on the ESP (they still boot), and the run says to finish with `sudo omarchy-boot-rebuild`.

## Install alone
```bash
git clone --depth 1 --filter=blob:none --sparse -b stable https://github.com/ak4dev/.hyprconf ~/.hyprconf \
  && git -C ~/.hyprconf sparse-checkout set modules/boot-text && bash ~/.hyprconf/modules/boot-text/install
```

## Settings
To change how much the kernel says, edit `loglevel=` in `params=` in `install` (7 is every kernel message), then re-run: the group is set again and the images are rebuilt.

## Undo
`bash ~/.hyprconf/modules/boot-text/install undo`: `sudo omarchy-boot-cmdline unset 00-hyprconf-boot-text`, then `omarchy-boot-rebuild`. Omarchy's splash and themed unlock screen return from the next boot.

## Verified against Omarchy 4.6.0-1
limine-mkinitcpio-hook 1.41.0-2, plymouth 26.134.222-3, systemd 262.2-1, linux-omarchy 7.3.6-11. The paths and strings above were read from the installed tree. The boot itself needs a reboot, so it is verified by hand, not in the suite.
