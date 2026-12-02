# Specs

What Assisted Tree Felling must do, as numbered requirements. The offline tests in `tests/` name the IDs they check
(`python tests/run_all.py`); `spec_coverage.py` lists the requirements no test covers (DTM-Mods/.github,
`ci/README.md`, section "Specs"), and the CI build runs it with `spec-check: strict`.

New work starts here: change the spec first, then the code and the tests. A requirement that is dropped is
struck through and stays (`~~**AIM-012**~~ Retired in 1.3.0.0, replaced by AIM-031.`); its number is never used again.

| File | Area | IDs |
|------|------|-----|
| [package.md](package.md) | modDesc.xml, the shipped files, keys, texts, the numbers in the docs, the hooks the script sets | `PKG-` |
| [configs.md](configs.md) | The four auto-aim settings files in `configs/`, one per Rottne H21D version | `CFG-` |
| [load.md](load.md) | Which vehicles get auto-aim and how the settings file is loaded in place of the vehicle XML | `LOAD-` |
| [input.md](input.md) | The Q and Left Shift + Q keys: registration, when they show, what they send on | `KEY-` |
| [aim.md](aim.md) | The aim: stop rules, tilt guard, pull-back, approach height, telescope, swing, half speed | `AIM-` |
| [fell.md](fell.md) | Q held: the cut, the lift after the cut, the head-to-ground scan, the on-screen message | `FELL-` |
| [center.md](center.md) | Left Shift + Q: centering the crane, its targets, order, speed and end | `CTR-` |
| [multiplayer.md](multiplayer.md) | The two network events, client to server | `MP-` |

Tags at the end of a requirement: `[manual]` only checkable in the game (no test needed), `[todo]` planned, not built.

Written in American English, like everything the player reads (color, center, meter; cover crop, not `catch crop`):
the spec check reports British spellings and terms. Lua names that hold a British spelling (`CENTRE`, `atfCentre`)
stay as they are.
