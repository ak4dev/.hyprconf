<p align="center">
  <img src="assets/banner.svg" width="920" alt=".hyprconf" />
</p>

<p align="center">
  <a href="https://hyprconf.sh"><img alt="installer" src="https://img.shields.io/badge/installer-hyprconf.sh-0ea5e9?style=for-the-badge" /></a>
  <img alt="arch linux" src="https://img.shields.io/badge/arch-linux-1793d1?style=for-the-badge&logo=archlinux&logoColor=white" />
  <img alt="hyprland" src="https://img.shields.io/badge/hyprland-wayland-111827?style=for-the-badge&logo=wayland&logoColor=white" />
  <a href="https://omarchy.org"><img alt="omarchy overlay" src="https://img.shields.io/badge/omarchy-overlay-3a7f2e?style=for-the-badge" /></a>
</p>

# .hyprconf

**hyprconf** is an overlay for [Omarchy](https://omarchy.org): one `install.sh` that runs self-contained modules — hotkeys, look'n'feel and monitor presets, the bar kept on the top edge with three widgets of its own and a clock that ticks seconds, kitty with zsh + Powerlevel10k, a Dracula theme and Firefox theming, a Firefox policy, VS Code, the boot log in place of the splash, a FIDO2 boot unlock, a dual-GPU Vulkan fix, a Keychron udev rule, two desktop-portal holes closed, Proton VPN at login — each through Omarchy's own tools and seams, each installable and undoable on its own. Omarchy owns the base system; hyprconf layers one person's preferences on top and disturbs the install as little as possible.
A personal Omarchy overlay, shared as-is, to read and to run — there is deliberately no `LICENSE`, so nothing more is granted; feature requests and issues may not be taken. No warranty either: you run it at your own risk — some modules write under `/etc` with your `sudo`, and `hyprconf-yubikey enroll` wipes every LUKS passphrase slot.

## Requirements

- A running [Omarchy](https://omarchy.org) install — the version each release is verified against is the pin line in [`AGENTS.md`](AGENTS.md). `install.sh` refuses a box with no Omarchy tree at `/usr/share/omarchy` (`$OMARCHY_PATH`), and refuses to run as root.
- `git`, and a terminal for anything that needs `sudo` — the modules that install packages or write outside `$HOME` are marked *sudo* in the table below. `install.sh` itself asks for none.

## Install

```bash
bash <(curl -fsSL --proto '=https' https://hyprconf.sh)
```

`hyprconf.sh` serves `install.sh` itself to curl. Run with no payload beside it, it clones the `stable` branch into `~/.hyprconf` — or uses the checkout already there, without pulling it — and hands over to that checkout's `install.sh` with the same arguments; `HYPRCONF_REPO`, `HYPRCONF_BRANCH` and `HYPRCONF_DIR` override the three. Run it as your regular user — it refuses root; the modules ask for `sudo` themselves. The same by hand:

```bash
git clone --depth 1 -b stable https://github.com/ak4dev/.hyprconf ~/.hyprconf
bash ~/.hyprconf/install.sh
```

That first run makes `~/.local/bin/hyprconf`, the command from then on — `hyprconf -h` is the whole contract:

| Flag | Effect |
|---|---|
| *(none)* | Apply every module once. Idempotent — re-running is how you pick up changes |
| `<module>…` | Only the modules named — the re-apply after an edit, e.g. `hyprconf hypr`. An unknown name is refused before anything runs |
| `--sync` | `git pull --ff-only` the checkout, re-apply, then `omarchy-update` (whose post-update hook re-applies once more, after Omarchy's migrations). What the `hyprsync` alias runs. It applies whatever `stable` now carries, root writes included — the trade-off of a clone-only, https-pinned overlay (AGENTS.md rule 8) |
| `--no-update` | Apply only; never invoke `omarchy-update`. What the post-update hook passes, since it already runs inside an update |
| `--no-packages` | Skip everything that needs `sudo`: exported to the modules as `HYPRCONF_NO_SUDO`, which each honours in one line and carries on. The hook passes this too |
| `--undo` | Every module's `install undo` in reverse order, then the hook and the `~/.local/bin/hyprconf` link. With module names, only those: the hook stays, so the next run re-applies them |

Beyond running the modules, `install.sh` puts two things in `$HOME`: that link (a symlink into the checkout, re-pointed only when wrong) and Omarchy's own post-update hook — `omarchy hook install post-update hooks/10-hyprconf`, which runs `hyprconf --no-update --no-packages` after every `omarchy-update` and bows out when the link is gone. A module that fails does not stop the others: it is named at the end, and with `--sync` it stops `omarchy-update`. Every run also compares `omarchy-version` with the Omarchy this release was verified against and names a difference in one `NOTE:` line.

## Modules

Every row is a directory under `modules/` — its own `install`, `README.md` (what it changes and the Omarchy seam it rides, settings, undo), tests and payload. `install.sh` runs them all, in no particular order; `hyprconf <name>` re-runs one. Each installs alone from a sparse checkout of just that directory, and every `bash modules/…` below is `bash ~/.hyprconf/modules/…`:

```bash
git clone --depth 1 --filter=blob:none --sparse -b stable https://github.com/ak4dev/.hyprconf ~/.hyprconf \
  && git -C ~/.hyprconf sparse-checkout set modules/<name> && bash ~/.hyprconf/modules/<name>/install
```

| Module | What | Install alone | Undo |
|---|---|---|---|
| [`bar`](modules/bar/README.md) | The bar on the top edge, put back on any run that finds it on another — a short hold or drag on an empty stretch moves it | `bash modules/bar/install` | [`bash modules/bar/install undo`](modules/bar/README.md#undo) |
| [`bar-active-window`](modules/bar-active-window/README.md) | The focused window's title on two caption-size lines, as the `hyprconf.active-window` plugin | `bash modules/bar-active-window/install` | [`bash modules/bar-active-window/install undo`](modules/bar-active-window/README.md#undo) |
| [`bar-clock`](modules/bar-clock/README.md) | Omarchy's own clock on a format that prints seconds — `hh:mm:ss AP`, put back on any run that finds none; retires the `hyprconf.clock` plugin releases before 10.0 linked | `bash modules/bar-clock/install` | [`bash modules/bar-clock/install undo`](modules/bar-clock/README.md#undo) |
| [`bar-resources`](modules/bar-resources/README.md) | CPU / temp / RAM / GPU / net on two aligned lines in the bar's right section, as `hyprconf.resources` | `bash modules/bar-resources/install` | [`bash modules/bar-resources/install undo`](modules/bar-resources/README.md#undo) |
| [`bar-workspaces`](modules/bar-workspaces/README.md) | Only its monitor's workspaces that exist, on two lines, Pac-Man on the one in view, as `hyprconf.workspaces` | `bash modules/bar-workspaces/install` | [`bash modules/bar-workspaces/install undo`](modules/bar-workspaces/README.md#undo) |
| [`boot-text`](modules/boot-text/README.md) | The scrolling boot log (systemd's `[ OK ]` lines) in place of Omarchy's splash and themed unlock screen, through three kernel parameters (Omarchy's `omarchy-boot-cmdline`) and a rebuild — *sudo* | `bash modules/boot-text/install` | [`bash modules/boot-text/install undo`](modules/boot-text/README.md#undo) |
| [`fastfetch`](modules/fastfetch/README.md) | The shell greeting's layout at `~/.config/hyprconf/fastfetch.jsonc` — Omarchy's About screen stays stock | `bash modules/fastfetch/install` | [`bash modules/fastfetch/install undo`](modules/fastfetch/README.md#undo) |
| [`firefox`](modules/firefox/README.md) | Firefox through Omarchy's installer, one system policy (Omarchy's prefs merged under hyprconf's), the default browser once — *sudo* | `bash modules/firefox/install` | [`bash modules/firefox/install undo`](modules/firefox/README.md#undo) |
| [`firefox-theme`](modules/firefox-theme/README.md) | Every `omarchy theme set` reaches Firefox: a user template Omarchy renders, a theme-set hook, three `user_pref` lines | `bash modules/firefox-theme/install` | [`bash modules/firefox-theme/install undo`](modules/firefox-theme/README.md#undo) |
| [`font`](modules/font/README.md) | GeistMono Nerd Font as the system monospace, once; installs `otf-geist-mono-nerd` — *sudo* | `bash modules/font/install` | [`bash modules/font/install undo`](modules/font/README.md#undo) |
| [`hypr`](modules/hypr/README.md) | The keymap, the look'n'feel and input deltas (copies in `~/.config/hypr/`), the monitor presets (seeded once, yours to edit — a run says when this checkout's copy has moved since), `hyprconf-gaps` and `hyprconf-monitor-preset` | `bash modules/hypr/install` | [`bash modules/hypr/install undo`](modules/hypr/README.md#undo) |
| [`idle`](modules/idle/README.md) | No screensaver ahead of the 5-min lock (`idle.screensaver` 150 s -> 900 s in `shell.json`), once | `bash modules/idle/install` | [`bash modules/idle/install undo`](modules/idle/README.md#undo) |
| [`keychron`](modules/keychron/README.md) | One udev rule so launcher.keychron.com reaches Keychron and Lemokey boards over WebHID — *sudo* | `bash modules/keychron/install` | [`bash modules/keychron/install undo`](modules/keychron/README.md#undo) |
| [`portals`](modules/portals/README.md) | Two desktop-portal holes closed: input capture off for every app (any app could take keyboard and pointer, no prompt), and a screen share asks every time instead of handing out a token to resume it | `bash modules/portals/install` | [`bash modules/portals/install undo`](modules/portals/README.md#undo) |
| [`proton-vpn`](modules/proton-vpn/README.md) | Proton VPN's app started minimized at every login, through Omarchy's `autostart.lua`, and its Auto connect set once to the fastest server; installs `proton-vpn-gtk-app` and `proton-vpn-cli` — *sudo* | `bash modules/proton-vpn/install` | [`bash modules/proton-vpn/install undo`](modules/proton-vpn/README.md#undo) |
| [`shell-zsh`](modules/shell-zsh/README.md) | zsh + Powerlevel10k inside the terminal, no framework: one `source` line in `~/.zshrc`, a pinned p10k clone; installs `zsh` and two plugins — *sudo* | `bash modules/shell-zsh/install` | [`bash modules/shell-zsh/install undo`](modules/shell-zsh/README.md#undo) |
| [`terminal-kitty`](modules/terminal-kitty/README.md) | kitty as the default terminal, once, plus two preferences as a kitty include; installs `kitty` — *sudo* | `bash modules/terminal-kitty/install` | [`bash modules/terminal-kitty/install undo`](modules/terminal-kitty/README.md#undo) |
| [`themes`](modules/themes/README.md) | The `dracula` user theme in Omarchy's theme menu, never activated, plus extra wallpapers filed per theme | `bash modules/themes/install` | [`bash modules/themes/install undo`](modules/themes/README.md#undo) |
| [`vm`](modules/vm/README.md) | `hyprconf-vm` on PATH: an Omarchy or Windows development VM — half the host's cores and RAM by default, an optional passed-through GPU, SSH and Moonlight without a cable; run by hand, `create` installs QEMU and, for a GPU, binds it to `vfio-pci` at boot | `bash modules/vm/install` | [`bash modules/vm/install undo`](modules/vm/README.md#undo) |
| [`vscode`](modules/vscode/README.md) | VS Code through Omarchy's installer, `code` as the default editor once — *sudo* | `bash modules/vscode/install` | [`bash modules/vscode/install undo`](modules/vscode/README.md#undo) |
| [`vulkan-gpu`](modules/vulkan-gpu/README.md) | `hyprconf-vulkan-gpu` on PATH: pins Vulkan (Steam/Proton) to the display GPU on a two-GPU box, run by hand | `bash modules/vulkan-gpu/install` | [`bash modules/vulkan-gpu/install undo`](modules/vulkan-gpu/README.md#undo) |
| [`yubikey`](modules/yubikey/README.md) | `hyprconf-yubikey` on PATH: FIDO2 unlock of the LUKS root at boot; `enroll`, run by hand, writes the two `/etc` drop-ins and wipes the passphrase, behind a typed-back recovery key | `bash modules/yubikey/install` | [`bash modules/yubikey/install undo`](modules/yubikey/README.md#undo) |

What it deliberately leaves alone: the login shell (no `chsh` — why, in [`shell-zsh`](modules/shell-zsh/README.md)); the body of `~/.config/kitty/kitty.conf`, `~/.bashrc`, `/usr/share/omarchy`, and everything under `/etc` except the Firefox policy (and one `policies.json.bak` of a policy it found there), the Keychron rule, the boot-text kernel-parameter drop-in and — only when you run them — `hyprconf-yubikey enroll`'s two drop-ins and `hyprconf-vm`'s GPU drop-in; installed packages (nothing is removed, ever); the active theme, Omarchy's `monitors.lua`, and every set-once choice (font, default apps, idle, widget enables) after the first run — change them with Omarchy's own commands and hyprconf will not take them back (the two it does take back, the bar off the top edge and a clock with no seconds, are in their rows above); Omarchy's keyboard-layout logic and its volume / brightness / media keys.

## Scripts

`scripts/` holds standalone scripts that are not part of the overlay: generic, run by hand, on this machine or any other — never by `install.sh` or the post-update hook, wired into nothing, and outside `hyprconf --undo`. (`scripts/publish` is the exception: this repository's own release tool, [DEVELOPMENT](docs/DEVELOPMENT.md).) Run one from the checkout hyprconf already has, or, on a machine without it, from a sparse clone of just this folder — in a directory of its own, since `install.sh` takes `~/.hyprconf` for a full checkout:

```bash
bash ~/.hyprconf/scripts/<name>

git clone --depth 1 --filter=blob:none --sparse -b stable https://github.com/ak4dev/.hyprconf ~/hyprconf-scripts \
  && git -C ~/hyprconf-scripts sparse-checkout set scripts && bash ~/hyprconf-scripts/scripts/<name>
```

**`steam-flatpak`** — Omarchy's native Steam runs every game as you, with your whole home in reach; this puts Flathub's Steam beside it — per-user, your home out of its reach, its sandbox tightened past Flathub's own: no mounted drives, each existing library granted and, once that Steam has started and quit, registered in its own list (never Steam's Add drive, which nests a new empty library inside the folder picked) — and prints the steps left to you. It keeps Flathub's access to every device you can open, so Steam Input drives your controllers: it needs their raw HID nodes and `/dev/uinput`, Flatpak has no narrower grant, and a game in it reaches them too — `/dev/uinput` is a virtual keyboard into your session, and a keyboard's raw HID node (`keychron` opens Keychron's) is its keystrokes. It installs `flatpak` (Arch `extra`) and `steam-devices` (Arch `multilib`, which Omarchy's own Steam pulls in, and which opens those nodes to you); Flathub is the one source outside Arch's repos anywhere in the tree. Native Steam stays as the rollback; removing it is `omarchy-remove-gaming-steam`, which also deletes `~/.local/share/Steam`. Undo: `flatpak override --user --reset com.valvesoftware.Steam && flatpak uninstall --user com.valvesoftware.Steam` (`--delete-data` also drops its login and settings; the games stay in their libraries).

**`reskate`** — puts [ReSkate](https://github.com/Dingo-Shenanigans/ReSkate) — the community launcher and runtime that play EA's skate. offline, on community servers and with mods, without EA's launcher or its anti-cheat — in a `ReSkate` folder of its own at the root of whichever Steam library holds skate. (since 2.1 its launcher closes inside Steam's game folder), from one release pinned by version and sha256, and prints the Steam launch option to paste. From then on its launcher updates itself and, the first time, signs in to Steam to install the one skate. build it supports (about 14 GB) beside itself; in the Flatpak Steam above both run inside the game's sandbox. A library path the launch option cannot carry — anything past letters, digits, spaces and `/ . _ + -` — stops it before the download, and a ReSkate left beside `Skate.exe` from before 2.1 is named with the move it needs. It is a fan project, not EA's. Undo: the steps it prints.


## Sync

```bash
hyprsync            # `hyprconf --sync`: pull the checkout, re-apply, omarchy-update
hyprconf            # re-apply everything — after an `omarchy refresh`, or just because
hyprconf hypr       # re-apply one module: edit the checkout's modules/hypr/*.lua, never the copies
```

After `omarchy-update` the post-update hook re-applies the checkout as it stands — it never pulls, that is `hyprsync`'s half — so a migration that rewrites `bindings.lua`, or an `omarchy refresh config kitty/kitty.conf` that drops the `include`, is put back. `omarchy refresh config hypr/<file>` / `omarchy refresh hyprland` land on the copies in `~/.config/hypr/`; the checkout is never touched.

## Reverting to stock

```bash
hyprconf-vulkan-gpu remove  # only if you pinned a GPU — first, while the tool is still on PATH
hyprconf-vm gpu-release    # only if you passed a GPU to a VM — first, while the tool is still on PATH; the card is the host's from the next boot
hyprconf-yubikey remove     # only if you enrolled a key — first, while the tool is still on PATH; sets a passphrase again, both drop-ins go
hyprconf --undo             # everything (the Firefox policy and the udev rule need sudo)
hyprconf --undo <name>      # one module, until the next hyprconf run or omarchy-update re-applies it (the hook stays) — the same as `bash ~/.hyprconf/modules/<name>/install undo`
rm -rf ~/.local/state/hyprconf ~/.config/omarchy/plugins/.hyprconf.*.bak.* ~/.oh-my-zsh ~/.local/bin/hyprconf-{firefox-theme,gpu-info,help,install-service-protonvpn,stats}   # leftovers: the emptied state dir, folders a bar module moved aside, the Oh My Zsh a hyprconf 7.x install left behind, and five tools older releases copied onto PATH
sed -i '/^  \/\/ >>> hyprconf >>>$/,/^  \/\/ <<< hyprconf <<<$/d' ~/.config/omarchy/extensions/omarchy-menu.jsonc   # a 7.x install's Proton VPN menu row, whose installer is gone (8.0 manages no menu block)
```

What each undo puts back is the Undo link in its row above. Then delete `~/.hyprconf`. Do not `omarchy refresh hyprland` instead of the hypr undo — it also overwrites `hyprland.lua`, `autostart.lua` and `monitors.lua` with Omarchy's templates.

## Testing & development

`make check` runs the three CI gates — `make lint`, `make shellcheck` and `make test`. The tree, the test harness, the publish flow and the website upload are in [`docs/DEVELOPMENT.md`](docs/DEVELOPMENT.md); the rules that bind every change are in [`AGENTS.md`](AGENTS.md).
