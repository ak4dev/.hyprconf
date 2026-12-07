# hypr — Hyprland deltas for Omarchy

## What
Copies `bindings.lua`, `input.lua` and `looknfeel.lua` into `~/.config/hypr/`, `require`d after Omarchy's own defaults
(`config/hypr/hyprland.lua:23-25`) and stating only deltas over `$OMARCHY_PATH/default/hypr/`. Edit in the checkout,
then `hyprconf hypr` (`bash ~/.hyprconf/install.sh hypr`): an `omarchy refresh` or a migration lands on the copy, and
the next run — the post-update hook's included — puts it back. A file of your own at one of those paths, or a
dotfiles link, is kept once as `<file>.lua.stock` (said in one line; Omarchy's own template is not, nor hyprconf's own
earlier copy — undo puts Omarchy's back anyway); a different one of yours found there later is kept too, as
`<file>.lua.bak.<epoch>` (`omarchy-refresh-config`'s name), and stays yours — undo restores `.stock`. Seeds the
`*Monitors*.lua` presets and links `hyprconf-gaps` and `hyprconf-monitor-preset` into `~/.local/bin`, bound by name
in `bindings.lua`. A shipped `.lua` that fails `luac -p` fails the run before anything is written; where `luac` is
absent the copy proceeds.

- `o.bind(keys, description, …)`, never `hl.bind`: only `o.bind` records the description the `SUPER+K` menu lists
  (`default/hypr/helpers.lua:179`); `{ omarchy = "terminal" }` becomes `omarchy-launch-terminal` (`:106,111-112`), and
  `{ menu = "root" }` / `{ panel = "omarchy.clipboard" }` a shortcut the shell registers, with no process per keypress
  (`:97-104,113-116`, `default/omarchy/shortcuts`).
- A repeat of the same combo does not replace a bind — both fire — so `rebind()` unbinds first: Omarchy's `o.rebind`
  (`:195-198`) for the keysym, and the **keycode** form itself, since Omarchy declares digits and `-`/`=` as
  `SUPER + SHIFT + code:20` (`bindings/tiling.lua:25-30,67-70`).
- Every monitor has workspaces 1–10 of its own, a block of ten Hyprland ids each (`default/hypr/monitor-workspaces.lua`):
  a workspace key goes through `o.workspaces.focus(slot)` / `o.workspaces.move_window(slot)`, never a bare id.
- `output = "desc:<make> <model>"` prefix-matches `"<make> <model> <serial>"` — make plus model is enough, so no
  serial reaches a tracked file — and the same selector works in `hl.workspace_rule` and `hl.dsp.workspace.move`.
  Never a connector: `DP-N`/`HDMI-A-N` numbering follows the GPU the session drives the displays through, so a cable
  moved between two GPUs renumbers every connector and a connector-keyed preset lights nothing. A named rule beats the
  `output = ""` catch-all whatever the order, disables included; `laptop` stays connector-keyed — it describes no
  particular hardware.
- A dotted filename cannot be `require`d (Lua maps dots to path separators): hence the copy in under
  `hyprconf-monitor-preset.lua`. `hyprctl keyword` is a no-op under the Lua parser (prints "use eval", exits 0):
  the live forms are `hyprctl eval 'hl.config({ … })'` (exit 7 on error) and `hyprctl dispatch 'hl.dsp.…({ … })'`.
- Syntax beyond these notes: `/usr/share/hypr/stubs/hl.meta.lua`, `/usr/share/hypr/hyprland.lua`, Omarchy's skill at
  `$OMARCHY_PATH/default/agents/skills/omarchy/hyprland.md` and <https://wiki.hypr.land> — link, never copy.

## Requires
Omarchy, plus `jq` (`hyprconf-gaps`) and `hyprctl`, both always present. No packages, no sudo, no prompt.

## Install alone
```bash
git clone --depth 1 --filter=blob:none --sparse -b stable https://github.com/ak4dev/.hyprconf ~/.hyprconf \
  && git -C ~/.hyprconf sparse-checkout set modules/hypr && bash ~/.hyprconf/modules/hypr/install
```

## Keybindings
`mainMod` is `SUPER`; every key below goes through `rebind()` (What, above). `SUPER+K` lists what is live and
`/usr/share/omarchy/default/hypr/bindings/` what was displaced — the ones worth knowing are under the table and
beside their binds in `bindings.lua`.

| Key | Action |
|---|---|
| `SUPER+T` / `F` / `C` / `E` | Terminal / browser / editor / file manager — Omarchy's launchers, following `omarchy default …` |
| `SUPER+D` | Omarchy menu (Omarchy's own menu key, `SUPER+SPACE`, stays) |
| `SUPER+SHIFT+Q` | Log out |
| `SUPER+V` / `SUPER+SHIFT+SPACE` | Toggle window floating |
| `SUPER+SHIFT+F` | Full screen |
| `SUPER+SHIFT+← → ↑ ↓` | Shrink / expand window (repeating) |
| `SUPER+SHIFT+A / D / W / S` | Move window left / right / up / down — onto the neighbouring monitor when no window is that way |
| `SUPER+SHIFT+=` / `SUPER+SHIFT+-` | Increase / decrease window gaps (`hyprconf-gaps`, runtime only — a reload restores the configured values; a gap it cannot read changes nothing) |
| `SUPER+F1` / `SUPER+F2` (+ `SHIFT`) | Switch to / move window to workspace 3 / 4 of the focused monitor — a second key beside Omarchy's digits, since `SUPER+SHIFT+4` is the screenshot |
| `SUPER+M` / `SUPER+SHIFT+M` | Toggle magic scratchpad / move window to it |
| `SUPER+L` / `SUPER+SHIFT+Escape` | Lock system |
| `SUPER+SHIFT+4` | Screenshot region |
| `SUPER+SHIFT+V` | Clipboard history |
| `SUPER+SHIFT+BACKSPACE` | Toggle laptop display |
| `SUPER+SHIFT+B` / `SUPER+SHIFT+K` | Monitor preset bedroom / kitchen |

**Displaced:** `SUPER+C` and `SUPER+V` were Omarchy's universal copy and paste (`bindings/clipboard.lua:45,48`, whose
`SUPER+A` select-all and `SUPER+X` cut stay), `SUPER+SHIFT+B` its second browser key (`bindings/applications.lua:5,8` —
`SUPER+SHIFT+RETURN` stays, and the browser is `SUPER+F` here), `SUPER+SHIFT+Q` its calculator (`:16`, whose
`XF86Calculator` stays) and `SUPER+M` its minimize-to-the-dock (`bindings/tiling.lua:35`). `SUPER+SHIFT+K` displaces
nothing: Omarchy binds `SUPER+K` alone (`bindings/utilities.lua:12`).

**Left to Omarchy on purpose:** volume, brightness and media keys (Omarchy's drive its OSD and media service), `SUPER+K`,
`SUPER+SPACE`, the digits — `SUPER+1`–`0` and `SUPER+SHIFT+1`–`0` but the `4`, each monitor's own ten workspaces — and
its own `SUPER+Q`/`W` (close), `SUPER+← → ↑ ↓` (focus), `SUPER+scroll` (workspace scroll) and
`SUPER+LMB`/`RMB` drag (move/resize), which hyprconf does not restate (`default/hypr/bindings/tiling.lua`).

## Look'n'feel and input deltas
Tighter gaps (3/3), hairline rounding, translucent unfocused windows — `inactive_opacity` 0.8; Omarchy opts terminals
and a few apps in to `opacity = "0.985 0.96"` (`default/hypr/windows.lua:22-26`, `helpers.lua:412-414`), so those come
out at ~0.77 unfocused and every other window at exactly 0.8 — blur and shadow on, an easeOutQuint window animation with fading workspaces, cursor-driven dwindle splits,
natural scroll, a 3-finger workspace swipe that tracks the fingers (in place of Omarchy's own 3-finger left/right, which
switch on release — its up/down and 4-finger gestures stay; Omarchy 4.6's migration 1793179949 turned them all off
for this swipe, and the run takes its three lines back out of `hyprland.lua`, a flag of your own staying), CapsLock as one more Return on a laptop's built-in keyboard (external keyboards keep
Omarchy's CapsLock and its Shift+CapsLock compose). Steam is Omarchy's since 4.6: its main window tiles, the rest float
(`default/hypr/apps/steam.lua:1-6`).
Only deltas from `$OMARCHY_PATH/default/hypr/`: each value and its reason are commented where it is set, in
`looknfeel.lua` and `input.lua`. Border and shadow colours stay with the active Omarchy theme; keyboard layout stays with
Omarchy's `input.lua` logic.

## Monitor presets
| Preset | File | Hotkey |
|---|---|---|
| `bedroom` | `~/.config/hypr/pcMonitors.bedroom.lua` | `SUPER+SHIFT+B` |
| `kitchen` | `~/.config/hypr/pcMonitors.kitchen.lua` | `SUPER+SHIFT+K` |
| `laptop` | `~/.config/hypr/laptopMonitors.lua` | — |
| `stock` | — (`omarchy-hyprland-toggle hyprconf-monitor-preset off` removes the toggle file; Omarchy's `monitors.lua` alone speaks) | — |

`hyprconf-monitor-preset <preset>` copies the preset — one machine's desk, never a link — into
`~/.local/state/omarchy/toggles/hypr/`, loaded after `monitors.lua` (`default/hypr/toggles.lua:4,11`), so its
`hl.monitor` lines win and `monitors.lua` is never touched. The copy opens with
`_G.omarchy_monitor_panel_settings = false`, Omarchy's own off switch (`default/hypr/monitor-settings.lua:16-17`) for
the display panel's saved choices, which load after it (`toggles.lua:27`) by connector name and would outrank the
preset's `desc:` rules — keep a monitor on that the preset disables, or drop its mode, bitdepth and `cm`. While a preset
is active the panel's saves therefore wait; `stock` hands them back. It then reloads — where Omarchy itself puts every workspace
back on its monitor's own block of ten (`default/hypr/monitor-workspaces.lua:695-697`), so the tool moves none — and
issues one `dpms` wake; `-h` lists the presets it finds, and the tool's header carries the seam with its citations. Without the tool: copy one
there and reload. A preset belongs to the machine: an edit survives re-selecting it.

## Settings
Nothing here is a one-time choice. A seeded preset is yours to edit and is never overwritten; delete it to re-seed —
so a preset improved in this folder would otherwise stop at the checkout in silence. The one marker,
`${HYPRCONF_STATE:-~/.local/state/hyprconf}/<preset>.shipped`, is the preset as this checkout last shipped it: when a
run finds yours differs *and* the shipped one has moved since, it says so in one line and leaves your file alone —
once per shipped version, so an edit of your own never nags. A new preset is one more `*Monitors*.lua` file in this
folder: the seed and the tool's `-h` line both derive from the glob. The two `pcMonitors.*` presets are the author's
desks: on another machine delete both, here and the seeded copies in `~/.config/hypr/` — pressed against unknown
displays, `SUPER+SHIFT+B`/`K` would bring every output up at its preferred mode for the session and point
Hyprland workspaces 1–6 at panels that are not there.

## Undo
`bash modules/hypr/install undo` — `hyprconf-monitor-preset stock`, then each override goes back: a
`<file>.lua.stock` is moved into place — the file of your own the first run set aside, or the one a hyprconf 7.x
install left, which was Omarchy's template of that day (delete it first for the current one) — and where there is
none, `omarchy-refresh-config` puts Omarchy's own template back (the copy is removed first, so no `.bak` is left).
A `.stock` that is hyprconf's own earlier copy, which 8.0–8.2 kept by mistake, is dropped rather than moved back.
The seeded presets, their `.shipped` markers and the two `~/.local/bin` links go, `hyprctl reload`. Safe on a machine
that never installed: exit 0, and a file at those paths that is not hyprconf's is left as it is.

## Verified against
Omarchy 4.6.0-1 (Hyprland 0.57.2). Every `file:line` above was read from `/usr/share/omarchy` at that version.
