-- hyprconf input overlay for Omarchy: ~/.config/hypr/input.lua, require'd
-- after Omarchy's defaults (config/hypr/hyprland.lua:23), so only the deltas
-- are stated. The keyboard layout logic (kb_* from /etc/vconsole.conf, compose
-- on Shift+CapsLock, a Latin fallback layout) is Omarchy's on purpose — but for
-- CapsLock on a laptop's built-in keyboard, below.

hl.config({
  input = {
    -- Natural (inverted) scrolling for the mouse and the touchpad (Omarchy: off).
    natural_scroll = true,

    touchpad = {
      natural_scroll = true,
    },
  },
})

-- A 3-finger swipe that drags the workspaces under the fingers; the gestures.*
-- keys below tune it. Omarchy's own 3-finger left/right switch only once the
-- swipe ends (default/hypr/gestures.lua:11-12) and, declared first, would take
-- the swipe ("Previous LEFT shadows new LEFT"), so those two are unset first — only
-- when Omarchy loaded them (default/hypr/omarchy.lua:22-23): unsetting one that
-- is not there is an error too. Its up/down and 4-finger gestures stay.
if _G.omarchy_default_gestures ~= false then
  hl.gesture({ fingers = 3, direction = "left", action = "unset" })
  hl.gesture({ fingers = 3, direction = "right", action = "unset" })
end
hl.gesture({ fingers = 3, direction = "horizontal", action = "workspace" })

hl.config({
  gestures = {
    -- A quick flick commits the switch (Hyprland: 30 px per timepoint).
    workspace_swipe_min_speed_to_force = 15,
    -- Keep swiping past the neighbouring workspace (Hyprland clamps to it).
    workspace_swipe_forever = true,
  },
})

-- CapsLock is one more Return on a laptop's built-in keyboard: the i8042 one,
-- which is every such laptop's, and no external keyboard's. A device's kb_*
-- fall back to input's (Hyprland's getDeviceString), so the layout stays
-- Omarchy's; kb_options does not merge, so Omarchy's Shift+CapsLock compose
-- (default/hypr/input.lua:24-26) stays on external keyboards only.
hl.device({ name = "at-translated-set-2-keyboard", kb_options = "caps:return" })
