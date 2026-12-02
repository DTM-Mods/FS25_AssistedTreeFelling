# Loading the auto-aim (LOAD)
When a vehicle loads, the mod decides whether it is one of the four Rottne H21D versions. For those it runs the
game's own auto-aim loading on its settings file (configs.md) instead of the vehicle XML, and switches its own
features (Q, Left Shift + Q, the aim rules) on only when that worked. Every other vehicle loads exactly as without
the mod.

## Which vehicles
- **LOAD-001** A vehicle gets the mod's settings file only when its XML path contains "rottne" (any case) and the
  file name after the last `/` or `\` is one of the four names in CFG-001 (any case). The file is looked up in the
  mod's own folder.
- **LOAD-002** A vehicle without an XML path, without "rottne" in it, or with another file name loads through the
  game's own auto-aim loading on its own XML, once, with the same savegame, and the mod stays off on it.
- **LOAD-003** A Rottne H21D whose own XML has an `automaticArmControlHarvester` block keeps that block: the game
  loads it from the vehicle XML, the mod's settings file is not read and the mod stays off on it.

## Loading the settings file
- **LOAD-010** Otherwise the settings file is opened with the vehicle XML schema, and the game's auto-aim loading
  runs once with it in place of the vehicle XML and the same savegame; afterward the vehicle's own XML is back in
  place and the settings file is closed.
- **LOAD-011** A settings file that can't be opened logs the warning `[AssistedTreeFelling] Could not load '<file>'`;
  the game's loading then runs on the vehicle XML and the mod stays off.
- **LOAD-012** A settings file without the block logs the warning `... has no automaticArmControlHarvester block,
  auto-aim stays off`, is closed, and the game's loading runs on the vehicle XML; the mod stays off.

## Switching on
- **LOAD-020** When the loaded auto-aim has its tree detection node, the mod is on for the vehicle and the log says
  `[AssistedTreeFelling] Auto-aim switched on for '<vehicle XML>'`.
- **LOAD-021** The vehicle then gets its center pose (center.md) by its file name in lower case: only
  `h21d_706.xml` has one; the other three have none.
- **LOAD-022** Without the tree detection node the log warns `Tree detection node not found on '<vehicle XML>',
  auto-aim stays off` and the mod stays off on the vehicle.
