"""Loading the auto-aim (docs/specs/load.md, LOAD): which vehicles get the settings file, how it is loaded."""
from harness import MOD_DIR, Files, check, new_game, test

PACK = "C:/mods/FS25_Rottne_Pack/xml/"


def load(game, file, extra=""):
    """Loads a vehicle with XML path `file` (a Lua expression) through the mod's onLoad, with a savegame table."""
    game.run(f"SAVE = {{}}; v = newVehicle({{file = {file}{extra}}}); AutomaticArmControlHarvester.onLoad(v, SAVE)")


def loaded_from_config(game):
    return game.ev("#calls.onLoad == 1 and calls.onLoad[1].xml.own == nil")


@test
def which_vehicles_get_the_settings_file():
    game = new_game()
    for name, cfg in (("h21D_706.xml", "configs/h21D_706.xml"), ("h21D_706_6W.xml", "configs/h21D_706_6W.xml"),
                      ("h21D_7000C.xml", "configs/h21D_7000C.xml"), ("h21D_7000C_6W.xml", "configs/h21D_7000C_6W.xml")):
        got = game.ev(f"AssistedTreeFelling.getConfigFilename({{configFileName = '{PACK}{name}'}})")
        check(got == MOD_DIR + cfg, f"LOAD-001 {name} gets {cfg} from the mod's own folder: {got}")
    cases = {
        "C:\\\\MODS\\\\FS25_ROTTNE_PACK\\\\XML\\\\H21D_706.XML": MOD_DIR + "configs/h21D_706.xml",
        "C:/Mods/Rottne/sub\\\\h21d_7000c.xml": MOD_DIR + "configs/h21D_7000C.xml",
        "C:/mods/FS25_JohnDeere/xml/h21D_706.xml": None,
        PACK + "h21D_800.xml": None,
        PACK + "h21D_706.xml.bak": None,
        "C:/mods/rottne_h21D_706.xml/other.xml": None,
    }
    for path, want in cases.items():
        got = game.ev(f"AssistedTreeFelling.getConfigFilename({{configFileName = '{path}'}})")
        check(got == want, f"LOAD-001 '{path}' gives {want}: {got}")
    check(game.ev("AssistedTreeFelling.getConfigFilename({})") is None, "LOAD-002 no XML path: no settings file")


@test
def a_rottne_h21d_loads_the_settings_file():
    game = new_game()
    load(game, f"'{PACK}h21D_706.xml'")
    check(game.ev("#calls.onLoad") == 1, "LOAD-010 the game's auto-aim loading runs once")
    check(game.ev("calls.onLoad[1].savegame == SAVE"), "LOAD-010 with the same savegame")
    check(game.ev("calls.onLoad[1].xml.filename") == MOD_DIR + "configs/h21D_706.xml",
          "LOAD-010 with the settings file in place of the vehicle XML")
    check(game.ev("XMLFile.opened[1].name") == "assistedTreeFellingConfig"
          and game.ev("XMLFile.opened[1].schema") == "vehicleSchema",
          "LOAD-010 the settings file is opened with the vehicle XML schema")
    check(game.ev("v.xmlFile.own") is True, "LOAD-010 afterwards the vehicle's own XML is back in place")
    check(game.ev("XMLFile.opened[1].deleted") is True, "LOAD-010 the settings file is closed")
    check(game.ev("v.assistedTreeFellingActive") is True, "LOAD-020 the mod is on for the vehicle")
    check(game.logged(f"INFO [AssistedTreeFelling] Auto-aim switched on for '{PACK}h21D_706.xml'"),
          f"LOAD-020 the log says auto-aim is switched on: {game.logs()}")
    check(game.ev("v.spec_automaticArmControlHarvester.treeDetectionNode == v.i3dMappings.treeAutoDetectionNode"),
          "LOAD-010 the game's loading read the settings file's values")


@test
def center_pose_only_for_the_706():
    game = new_game()
    load(game, "'C:/MODS/ROTTNE/H21D_706.XML'")
    check(game.ev("v.atfCentre == AssistedTreeFelling.CENTRE['h21d_706.xml'] and v.atfCentre ~= nil"),
          "LOAD-021 h21d_706.xml (any case) gets the 706 center pose")
    for name in ("h21D_706_6W.xml", "h21D_7000C.xml", "h21D_7000C_6W.xml"):
        g = new_game()
        load(g, f"'{PACK}{name}'")
        check(g.ev("v.assistedTreeFellingActive") is True and g.ev("v.atfCentre") is None,
              f"LOAD-021 {name} is on but has no center pose")
    keys = list(game.atf.CENTRE.keys())
    check(keys == ["h21d_706.xml"], f"LOAD-021 only h21d_706.xml has a center pose: {keys}")


@test
def other_vehicles_load_as_without_the_mod():
    for file in ("nil", "'C:/mods/FS25_JohnDeere/xml/h21D_706.xml'", f"'{PACK}h21D_800.xml'"):
        game = new_game()
        load(game, file)
        check(game.ev("#calls.onLoad") == 1 and game.ev("calls.onLoad[1].savegame == SAVE"),
              f"LOAD-002 {file}: the game's loading runs once with the same savegame")
        check(game.ev("calls.onLoad[1].xml.own") is True, f"LOAD-002 {file}: on the vehicle's own XML")
        check(game.ev("#XMLFile.opened") == 0, f"LOAD-002 {file}: no settings file is opened")
        check(game.ev("v.assistedTreeFellingActive") is None, f"LOAD-002 {file}: the mod stays off")


@test
def a_vehicle_with_its_own_block_keeps_it():
    game = new_game()
    load(game, f"'{PACK}h21D_706.xml'", ", ownBlock = true")
    check(game.ev("#calls.onLoad") == 1 and game.ev("calls.onLoad[1].xml.own") is True
          and game.ev("calls.onLoad[1].savegame == SAVE"), "LOAD-003 the game loads the block from the vehicle XML")
    check(game.ev("#XMLFile.opened") == 0, "LOAD-003 the mod's settings file is not read")
    check(game.ev("v.assistedTreeFellingActive") is None, "LOAD-003 the mod stays off")


@test
def a_settings_file_that_cant_be_opened():
    game = new_game(setup="")
    game.run("AssistedTreeFelling.CONFIGS['h21d_706.xml'] = 'configs/missing.xml'")
    load(game, f"'{PACK}h21D_706.xml'")
    check(game.logged(f"WARNING [AssistedTreeFelling] Could not load '{MOD_DIR}configs/missing.xml'"),
          f"LOAD-011 the warning names the file: {game.logs()}")
    check(game.ev("#calls.onLoad") == 1 and game.ev("calls.onLoad[1].xml.own") is True
          and game.ev("calls.onLoad[1].savegame == SAVE"), "LOAD-011 the game's loading runs on the vehicle XML")
    check(game.ev("v.assistedTreeFellingActive") is None, "LOAD-011 the mod stays off")


@test
def a_settings_file_without_the_block():
    files = Files()
    files.vfs[MOD_DIR + "configs/empty.xml"] = "<vehicle><other/></vehicle>"
    game = new_game(files=files)
    game.run("AssistedTreeFelling.CONFIGS['h21d_706.xml'] = 'configs/empty.xml'")
    load(game, f"'{PACK}h21D_706.xml'")
    check(game.logged(f"WARNING [AssistedTreeFelling] '{MOD_DIR}configs/empty.xml' has no automaticArmControlHarvester "
                      "block, auto-aim stays off"), f"LOAD-012 the warning: {game.logs()}")
    check(game.ev("XMLFile.opened[1].deleted") is True, "LOAD-012 the settings file is closed")
    check(game.ev("#calls.onLoad") == 1 and game.ev("calls.onLoad[1].xml.own") is True
          and game.ev("calls.onLoad[1].savegame == SAVE"), "LOAD-012 the game's loading runs on the vehicle XML")
    check(game.ev("v.assistedTreeFellingActive") is None, "LOAD-012 the mod stays off")


@test
def no_tree_detection_node():
    game = new_game()
    load(game, f"'{PACK}h21D_7000C.xml'", ", noTreeNode = true")
    check(game.ev("v.assistedTreeFellingActive") is None, "LOAD-022 without the tree detection node the mod stays off")
    check(game.logged(f"WARNING [AssistedTreeFelling] Tree detection node not found on '{PACK}h21D_7000C.xml', "
                      "auto-aim stays off"), f"LOAD-022 the log warns: {game.logs()}")
    check(game.ev("v.xmlFile.own") is True and game.ev("XMLFile.opened[1].deleted") is True,
          "LOAD-010 the vehicle XML is back and the settings file closed also when the mod stays off")
