"""Mod package (docs/specs/package.md, PKG): modDesc.xml, shipped files, keys, texts, numbers in the docs, hooks."""
import math
import re
import xml.etree.ElementTree as ET

from harness import ROOT, SCRIPT, check, near, new_game, test

MODDESC = ET.parse(ROOT / "modDesc.xml").getroot()


@test
def moddesc_basics():
    check(MODDESC.get("descVersion") == "116", "PKG-001 descVersion 116")
    check(MODDESC.findtext("author") == "PropaineX", "PKG-001 the author is PropaineX")
    check(MODDESC.findtext("title/en") == "Assisted Tree Felling", "PKG-001 the English title")
    check(MODDESC.findtext("iconFilename") == "icon_AssistedTreeFelling.dds", "PKG-001 the icon")
    check(MODDESC.find("multiplayer").get("supported") == "true", "PKG-001 multiplayer is supported")
    files = [f.get("filename") for f in MODDESC.find("extraSourceFiles")]
    check(files == [SCRIPT], f"PKG-002 one script, scripts/AssistedTreeFelling.lua: {files}")
    deps = [d.text for d in MODDESC.find("dependencies")]
    check(deps == ["FS25_Rottne_Pack"], f"PKG-003 one dependency, FS25_Rottne_Pack: {deps}")


@test
def shipped_files():
    game = new_game()
    configs = [game.atf.CONFIGS[k] for k in game.atf.CONFIGS.keys()]
    check(len(configs) == 4, "PKG-004 the script names four settings files")
    for rel in [SCRIPT, MODDESC.findtext("iconFilename")] + configs:
        check((ROOT / rel).is_file(), f"PKG-004 {rel} ships with the mod")
    on_disk = sorted(p.relative_to(ROOT).as_posix() for p in (ROOT / "configs").glob("*.xml"))
    check(on_disk == sorted(configs), f"PKG-004 configs/ holds exactly the four settings files: {on_disk}")


@test
def no_pcall():
    src = (ROOT / SCRIPT).read_text(encoding="utf-8")
    check(re.search(r"\b(x?pcall)\b", src) is None, "PKG-005 the shipped script has no pcall or xpcall")


@test
def actions_and_bindings():
    actions = [a.get("name") for a in MODDESC.find("actions")]
    check(actions == ["ATF_AUTO_FELL", "ATF_RETURN"], f"PKG-010 the two actions: {actions}")
    bindings = {}
    for ab in MODDESC.find("inputBinding"):
        bindings[ab.get("action")] = [(b.get("device"), b.get("input")) for b in ab.findall("binding")]
    check(bindings.get("ATF_AUTO_FELL") == [("KB_MOUSE_DEFAULT", "KEY_q")], f"PKG-010 Q by default: {bindings}")
    check(bindings.get("ATF_RETURN") == [("KB_MOUSE_DEFAULT", "KEY_lshift KEY_q")],
          f"PKG-010 Left Shift + Q by default: {bindings}")
    devices = {d for v in bindings.values() for d, _ in v}
    check(devices == {"KB_MOUSE_DEFAULT"}, "PKG-010 no controller default")


@test
def key_texts():
    texts = {t.get("name"): t.findtext("en") for t in MODDESC.find("l10n")}
    check(texts.get("input_ATF_AUTO_FELL") == "Auto-aim crane at tree (hold)", f"PKG-011 Q's name: {texts}")
    check(texts.get("input_ATF_RETURN") == "Center crane", f"PKG-011 Left Shift + Q's name: {texts}")


@test
def descriptions_state_keys_and_lift_height():
    game = new_game()
    lift = game.atf.LIFT_HEIGHT
    check(near(lift, 2.25), "PKG-020 LIFT_HEIGHT is 2.25 m")
    en = MODDESC.findtext("description/en")
    for text in ("Q (hold)", "Left Shift+Q", "O (the game's own auto-aim key) aims only", f"about {lift:.2f} m"):
        check(text in en, f"PKG-020 the English description says {text}")
    de = MODDESC.findtext("description/de")
    for text in ("Q (halten)", "Linke Umschalttaste+Q", "O (die eigene Zielautomatik-Taste des Spiels) zielt nur",
                 f"etwa {lift:.2f} m".replace(".", ",")):
        check(text in de, f"PKG-020 the German description says {text}")


@test
def readme_states_the_keys():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    for text in ("**Hold Q:**", "**O**", "**Left Shift + Q:**"):
        check(text in readme, f"PKG-021 the README names {text}")


@test
def patch_notes_numbers_match_the_code():
    notes = (ROOT / "PATCH_NOTES.md").read_text(encoding="utf-8")
    game = new_game()
    a = game.atf
    cfg = ET.parse(ROOT / "configs/h21D_706.xml").getroot().find("automaticArmControlHarvester/treeDetectionNode")
    pairs = [
        (f"Trees are picked up {float(cfg.get('minRadius')):g}-{float(cfg.get('maxRadius')):g} m from the crane",
         True),
        (f"moves less than {a.STUCK_DISTANCE * 100:g} cm in {a.STUCK_TIME / 1000:g} seconds", True),
        (f"no closer to the trunk for {a.NO_PROGRESS_TIME / 1000:g} seconds", True),
        (f"more than {a.APPROACH_DISTANCE * 100:g} cm from the trunk it stays about {a.APPROACH_HEIGHT * 100:g} cm",
         True),
        (f"tilts more than {a.TILT_LIMIT:g} degrees from where it was", True),
        (f"Lifting stops if the machine tilts more than {a.TILT_LIMIT:g} degrees", True),
        (f"a hard stop above {a.TILT_MAX:g} degrees", True),
        ("Aiming stays at half speed", a.SPEED_FACTOR == 0.5),
        ("Lift after the cut is now full speed", a.LIFT_SPEED == 1.0),
        ("Full speed (auto-aim stays at half speed)", a.SPEED_FACTOR == 0.5),
        (f"or after {a.RETURN_TIMEOUT / 1000:g} seconds", True),
        (f"let go after {a.FELL_RELEASE_TIMEOUT / 1000:g} s", True),
        (f"within {a.HEAD_GROUND_GAP * 100:g} cm of the ground", True),
        (f"lift {a.CENTRE['h21d_706.xml'].lift:.2f}, reach {a.CENTRE['h21d_706.xml'].reach:.2f}", True),
    ]
    for text, holds in pairs:
        check(text in notes and holds, f"PKG-022 the patch notes say '{text}' and the code agrees")


@test
def hooks_replace_the_game_functions_and_call_them():
    names = ("onLoad", "onRegisterActionEvents", "onUpdate", "updateActionEvents", "doTreeArmAlignment")
    before = new_game(setup="ORIG = {} for _, n in ipairs({'onLoad', 'onRegisterActionEvents', 'onUpdate', "
                            "'updateActionEvents', 'doTreeArmAlignment'}) do ORIG[n] = AutomaticArmControlHarvester[n] end")
    for n in names:
        check(before.ev(f"AutomaticArmControlHarvester.{n} ~= ORIG.{n}"), f"PKG-030 {n} is replaced by the mod")
    g = before
    # each replacement still calls the game's original
    g.run('v = rottne()')
    check(g.ev("#calls.onLoad") == 1, "PKG-030 onLoad calls the game's original")
    g.run("AutomaticArmControlHarvester.onRegisterActionEvents(v, true, true)")
    check(g.ev("#calls.register") == 1, "PKG-030 onRegisterActionEvents calls the game's original")
    g.run("update(v)")
    check(g.ev("#calls.update") == 1, "PKG-030 onUpdate calls the game's original")
    g.run("AutomaticArmControlHarvester.updateActionEvents(v, true)")
    check(g.ev("#calls.updateActionEvents") == 1, "PKG-030 updateActionEvents calls the game's original")
    g.run("AutomaticArmControlHarvester.doTreeArmAlignment(v, 0, 0, 6, 1)")
    check(g.ev("#calls.align") == 1, "PKG-030 doTreeArmAlignment calls the game's original")


@test
def network_events_registered():
    g = new_game()
    check(g.table("eventClasses") == ["ATFFellEvent", "ATFReturnEvent", "ATFMessageEvent"],
          "PKG-032 the three events are registered")
    check(g.ev("ATFFellEvent.eventName") == "ATFFellEvent" and g.ev("ATFReturnEvent.eventName") == "ATFReturnEvent"
          and g.ev("ATFMessageEvent.eventName") == "ATFMessageEvent", "PKG-032 under their own names")


@test
def message_texts_in_l10n():
    texts = {t.get("name"): t for t in MODDESC.find("l10n")}
    src = (ROOT / SCRIPT).read_text(encoding="utf-8")
    used = set(re.findall(r'"(atf_[a-z]\w*)"', src))
    check(used == {"atf_message_notDown"}, f"PKG-012 the script's message keys: {used}")
    for key in used:
        t = texts.get(key)
        check(t is not None and (t.findtext("en") or "").strip() and (t.findtext("de") or "").strip(),
              f"PKG-012 {key} is in modDesc's l10n in English and German")
    check("Assisted felling" not in src and "didn't get down" not in src,
          "PKG-012 no message text is hard-coded in the script")
