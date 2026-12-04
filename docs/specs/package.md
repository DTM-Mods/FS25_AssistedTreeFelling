# Mod package (PKG)
What the mod ships and declares: modDesc.xml, the files in the zip, the two keys and their texts, and the hooks the
script puts on the game's crane auto-aim (`AutomaticArmControlHarvester`) when it loads. The numbers the README,
the description and the patch notes state are tied to the code here, so the docs can't drift.

## modDesc
- **PKG-001** modDesc.xml has descVersion 116, the author PropaineX, the English title "Assisted Tree Felling", the
  icon `icon_AssistedTreeFelling.dds` and supports multiplayer.
- **PKG-002** It loads one script, `scripts/AssistedTreeFelling.lua`, as an extra source file.
- **PKG-003** It declares one dependency, the mod `FS25_Rottne_Pack`.
- **PKG-004** The zip ships the script, the four settings files in `configs/` and the icon; every settings file the
  script names ships with the mod.
- **PKG-005** The shipped script has no `pcall` or `xpcall`: errors show in the log.

## Keys and texts
- **PKG-010** modDesc declares the actions `ATF_AUTO_FELL` and `ATF_RETURN`, with the keyboard defaults Q and Left
  Shift + Q (`KEY_q`, `KEY_lshift KEY_q`) and no controller default.
- **PKG-011** The English key names are "Auto-aim crane at tree (hold)" for `ATF_AUTO_FELL` and "Center crane" for
  `ATF_RETURN`.
- **PKG-012** The text the player reads in a message is in modDesc's l10n, in English and German, and the script
  only uses keys modDesc defines: `atf_message_notDown` (FELL-011).

## Numbers in the docs
- **PKG-020** The English and German descriptions name the keys Q (hold), Left Shift+Q and O, and the lift height
  after the cut, about 2.25 m (German 2,25 m), which is the script's `LIFT_HEIGHT`.
- **PKG-021** The README names the same keys: hold Q, O, Left Shift + Q.
- **PKG-022** The values the patch notes state that still hold match the code: trees picked up 4.5-8 m from the
  crane, the 2 cm stuck rule over 1.5 seconds, no progress for 3 seconds, more than 60 cm from the trunk the head
  stays about 80 cm above the ground, the 4 degree tilt guard and the hard stop above 8 degrees, half speed while
  aiming and full speed when centering and lifting, centering gives up after 30 seconds, Q counts as let go after
  0.3 s, Q cuts with the head within 2 cm of the ground, and the 706 center pose lift 4.29 / reach -37.29.

## Hooks
- **PKG-030** Loading the script replaces the game's `AutomaticArmControlHarvester.onLoad`, `onRegisterActionEvents`,
  `onUpdate`, `updateActionEvents` and `doTreeArmAlignment` with its own versions, each of which still calls the
  game's original.
- ~~**PKG-031**~~ Retired in 1.2.6.4, replaced by PKG-032 (a third event).
- **PKG-032** It registers three network events, `ATFFellEvent`, `ATFReturnEvent` and `ATFMessageEvent`.
