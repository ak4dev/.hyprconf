"""bin/hyprconf-monitor-preset: the chosen preset is copied into Omarchy's
Hyprland toggles directory (default/hypr/toggles.lua:4,11 require_all()s it
after monitors.lua) and the layout reloaded, which is where Omarchy re-homes
the workspaces itself (default/hypr/monitor-workspaces.lua:695-697). The copy
opens with Omarchy's off switch for the display panel's saved settings
(default/hypr/monitor-settings.lua:16-17), which would otherwise outrank it."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

MODULE = Path(__file__).parent
SCRIPT = MODULE / "bin" / "hyprconf-monitor-preset"
INSTALL = MODULE / "install"
TOGGLE = Path(".local/state/omarchy/toggles/hypr/hyprconf-monitor-preset.lua")
PRESET = 'hl.monitor({ output = "HDMI-A-1", mode = "preferred" })\n'
PANEL_OFF = "_G.omarchy_monitor_panel_settings = false\n"
# Faithful to bin/omarchy-hyprland-toggle:17,30-32,54, because `stock` hands
# its whole job over: off() is `rm -f $HOME/.local/state/omarchy/toggles/hypr/
# $1.lua`, and `hyprctl reload` follows every action.
TOGGLE_OFF = (
    '[[ ${2:-toggle} == off ]] || { echo "fake: only off" >&2; exit 1; }\n'
    'rm -f "$HOME/.local/state/omarchy/toggles/hypr/$1.lua"\n'
    "hyprctl reload >/dev/null\n"
)


def _cfg(box, **files: str) -> Path:
    """Presets where the tool reads them: the box's own ~/.config/hypr."""
    cfg = box.home / ".config" / "hypr"
    cfg.mkdir(parents=True, exist_ok=True)
    for name, body in files.items():
        (cfg / name).write_text(body)
    return cfg


def _run(box, *args: str):
    box.stub("omarchy-hyprland-toggle", TOGGLE_OFF)
    return box.run(SCRIPT, *args)


def test_a_preset_is_copied_to_the_toggle_and_monitors_lua_is_untouched(box) -> None:
    """A copy behind the panel's off switch, never a link; an edit to the preset is what the next switch applies."""
    _cfg(box, **{"pcMonitors.bedroom.lua": PRESET, "monitors.lua": "-- omarchy auto\n"})
    res = _run(box, "bedroom")
    assert res.returncode == 0, res.stderr
    toggle = box.home / TOGGLE
    assert toggle.is_file() and not toggle.is_symlink() and toggle.read_text() == PANEL_OFF + PRESET
    monitors = box.home / ".config" / "hypr" / "monitors.lua"
    assert not monitors.is_symlink() and monitors.read_text() == "-- omarchy auto\n"
    assert ["hyprctl", "reload"] in box.calls_of("hyprctl")
    assert any("bedroom" in " ".join(c) for c in box.calls_of("omarchy-osd"))

    edited = PRESET + "-- edited on this desk\n"
    (box.home / ".config" / "hypr" / "pcMonitors.bedroom.lua").write_text(edited)
    assert _run(box, "bedroom").returncode == 0
    assert toggle.read_text() == PANEL_OFF + edited


def test_every_seeded_preset_is_reachable_by_its_short_name(box) -> None:
    """Labels come from the seeded files: pcMonitors.<label>.lua and <label>Monitors.lua both resolve."""
    assert box.run(INSTALL).returncode == 0
    shipped = {
        p.name.removeprefix("pcMonitors.").removesuffix("Monitors.lua").removesuffix(".lua"): p
        for p in sorted(MODULE.glob("*Monitors*.lua"))
    }
    assert shipped, "the module ships no monitor presets"
    for label, preset in shipped.items():
        assert _run(box, label).returncode == 0, label
        assert (box.home / TOGGLE).read_bytes() == PANEL_OFF.encode() + preset.read_bytes(), label
    assert _run(box, "stock").returncode == 0
    assert not (box.home / TOGGLE).exists()


@pytest.mark.parametrize("flag,code", [("-h", 0), ("", 1)], ids=["help", "no-argument"])
def test_usage_lists_the_presets_that_are_there(box, flag: str, code: int) -> None:
    """Derived from ~/.config/hypr, so a new preset needs no edit to the tool; -h exits 0."""
    _cfg(box, **{"pcMonitors.bedroom.lua": PRESET, "laptopMonitors.lua": PRESET})
    res = _run(box, *([flag] if flag else []))
    assert res.returncode == code, res.stderr
    listed = re.search(r"Presets: (.*)", res.stderr)
    assert listed and set(listed.group(1).split()) == {"bedroom", "laptop", "stock"}, res.stderr
    assert not box.calls_of("omarchy-notification-send")


@pytest.mark.parametrize("name", ["nonexistent", "../evil"], ids=["unknown", "traversal"])
def test_an_unknown_preset_exits_nonzero_notifies_and_writes_no_toggle(box, name: str) -> None:
    """No terminal on the hotkey path, so the failure is a notification; a label is never pasted into a path."""
    _cfg(box, **{"pcMonitors.bedroom.lua": PRESET})
    # ~/.config/evilMonitors.lua is where "$CONFIG_DIR/${1}Monitors.lua" with ../evil would land.
    (box.home / ".config" / "evilMonitors.lua").write_text('hl.monitor({ output = "" })\n')
    res = _run(box, name)
    assert res.returncode != 0
    assert f"Preset not found: {name}" in res.stderr
    assert any(name in " ".join(c) for c in box.calls_of("omarchy-notification-send"))
    assert not box.calls_of("hyprctl")
    assert not (box.home / TOGGLE).exists()


def test_a_reload_and_one_dpms_wake_are_all_hyprland_is_asked_for(box) -> None:
    """Every monitor keeps a block of ten workspaces that Omarchy reconciles on the reload, so
    nothing is moved by hand; the wake is for an output that came back dark
    (bin/omarchy-hyprland-monitor-internal:12-14,22)."""
    _cfg(box, **{"pcMonitors.kitchen.lua": PRESET})
    assert _run(box, "kitchen").returncode == 0
    assert box.calls_of("hyprctl") == [
        ["hyprctl", "reload"],
        ["hyprctl", "dispatch", 'hl.dsp.dpms({ action = "enable" })'],
    ]


def test_stock_hands_over_to_omarchys_own_toggle(box) -> None:
    """`stock` IS this toggle's off (rule 1), and a second one with nothing to remove still delegates."""
    _cfg(box, **{"pcMonitors.bedroom.lua": PRESET, "monitors.lua": "-- omarchy auto\n"})
    assert _run(box, "bedroom").returncode == 0
    assert (box.home / TOGGLE).exists()
    box.reset()

    res = _run(box, "stock")
    assert res.returncode == 0, res.stderr
    assert not (box.home / TOGGLE).exists()
    assert (box.home / ".config" / "hypr" / "monitors.lua").read_text() == "-- omarchy auto\n"
    assert box.calls_of("omarchy-hyprland-toggle") == [
        ["omarchy-hyprland-toggle", "hyprconf-monitor-preset", "off"]
    ]
    assert box.calls_of("hyprctl") == [["hyprctl", "reload"]]  # the toggle's own
    assert any("stock" in " ".join(c) for c in box.calls_of("omarchy-osd"))

    box.reset()
    assert _run(box, "stock").returncode == 0
    assert len(box.calls_of("omarchy-hyprland-toggle")) == 1
