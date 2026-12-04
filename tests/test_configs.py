"""Auto-aim settings files (docs/specs/configs.md, CFG): the four shipped files in configs/ and the script's map."""
import xml.etree.ElementTree as ET

from harness import ROOT, check, new_game, test

FILES = {
    "h21d_7000c.xml": "configs/h21D_7000C.xml",
    "h21d_7000c_6w.xml": "configs/h21D_7000C_6W.xml",
    "h21d_706.xml": "configs/h21D_706.xml",
    "h21d_706_6w.xml": "configs/h21D_706_6W.xml",
}
V706 = ("configs/h21D_706.xml", "configs/h21D_706_6W.xml")
V7000 = ("configs/h21D_7000C.xml", "configs/h21D_7000C_6W.xml")


def block(rel):
    root = ET.parse(ROOT / rel).getroot()
    blocks = root.findall("automaticArmControlHarvester")
    check(root.tag == "vehicle" and len(blocks) == 1, f"CFG-002 {rel} has one vehicle.automaticArmControlHarvester block")
    return blocks[0]


def as_tuples(b):
    """The block as a comparable value: (tag, attributes) of the block and every child, in order."""
    return [(b.tag, dict(b.attrib))] + [(c.tag, dict(c.attrib)) for c in b]


@test
def script_maps_the_four_rottne_files():
    game = new_game()
    got = {k: game.atf.CONFIGS[k] for k in game.atf.CONFIGS.keys()}
    check(got == FILES, f"CFG-001 the script maps exactly the four Rottne H21D files: {got}")


@test
def block_header():
    for rel in FILES.values():
        b = block(rel)
        check(b.get("requiresEasyArmControl") == "false" and b.get("foldMinLimit") == "0"
              and b.get("foldMaxLimit") == "0",
              f"CFG-002 {rel}: requiresEasyArmControl false, foldMinLimit 0, foldMaxLimit 0: {b.attrib}")


@test
def six_wheel_files_equal_their_base_version():
    for base, six in (V706, V7000):
        check(as_tuples(block(base)) == as_tuples(block(six)), f"CFG-003 {six} has the same block as {base}")


@test
def file_comments_name_the_source():
    for key, rel in FILES.items():
        text = (ROOT / rel).read_text(encoding="utf-8")
        comment = text[text.index("<!--"):text.index("-->")]
        stem = rel.split("/")[1]
        check(f"{stem} in FS25_Rottne_Pack" in comment, f"CFG-004 {rel}: the comment names {stem}")
        check("John Deere 1270G" in comment and "harvester1270G.xml" in comment,
              f"CFG-004 {rel}: the comment gives the John Deere 1270G as the source of the values")
        check("Taken from the block" not in comment, f"CFG-004 {rel}: the comment doesn't say the values come from "
              "the Rottne Pack's commented-out block")
        if rel in V7000:
            check("Logmax" in comment, f"CFG-004 {rel}: the comment says the joint names are the Logmax head's")


@test
def values_in_all_four_files():
    for rel in FILES.values():
        b = block(rel)
        t = b.find("treeDetectionNode").attrib
        check(t == {"node": "treeAutoDetectionNode", "minRadius": "4.5", "maxRadius": "8", "maxAngle": "75",
                    "cutHeight": "0"}, f"CFG-010 {rel} tree detection: {t}")
        x = b.find("xAlignment").attrib
        check(x.get("movingToolNode") == "craneYRotDummy" and x.get("speedScale") == "1",
              f"CFG-011 {rel} swing: {x}")
        y = b.find("yAlignment").attrib
        check(y == {"movingToolNode": "heightControlArmDummy", "speedScale": "-0.5",
                    "referenceNode": "treeAutoYReferenceNode"}, f"CFG-012 {rel} height: {y}")
        z = b.find("zAlignment").attrib
        check(z == {"movingToolNode": "mainArmDummy", "speedScale": "0.25", "referenceNode": "treeAutoZReferenceNode",
                    "moveBackDistance": "2.0"}, f"CFG-013 {rel} reach: {z}")
        nodes = [n.attrib for n in b.findall("alignmentNode")]
        check(len(nodes) == 2, f"CFG-014 {rel} has two alignment nodes")
        check(all(n.get("speedScale") == "10" and n.get("isPrerequisite") == "true" for n in nodes),
              f"CFG-014 {rel} both alignment nodes are prerequisites with speedScale 10: {nodes}")
        check(nodes[0].get("rotation") == "0" and "translation" not in nodes[0],
              f"CFG-014 {rel} first the head turn joint to rotation 0: {nodes[0]}")
        check(nodes[1].get("movingToolNode") == "translateArmDummy" and nodes[1].get("translation") == "0"
              and "rotation" not in nodes[1], f"CFG-014 {rel} then the telescope to translation 0: {nodes[1]}")
        m = b.find("treeMarker").attrib
        check(m == {"width": "0.3", "offset": "0.04", "color": "0 2 0", "targetColor": "2 2 0"},
              f"CFG-015 {rel} tree marker: {m}")
        tags = [c.tag for c in b]
        check(tags == ["treeDetectionNode", "xAlignment", "yAlignment", "zAlignment", "alignmentNode", "alignmentNode",
                       "treeMarker"], f"CFG-010 {rel} has exactly these entries: {tags}")


@test
def head_joint_names_per_version():
    for rel in V706:
        b = block(rel)
        check(b.find("xAlignment").get("referenceNode") == "cutterHolderColJoint",
              f"CFG-020 {rel} swing reference node cutterHolderColJoint")
        check(b.findall("alignmentNode")[0].get("movingToolNode") == "cutterRotJoint",
              f"CFG-020 {rel} head turn joint cutterRotJoint")
    for rel in V7000:
        b = block(rel)
        check(b.find("xAlignment").get("referenceNode") == "componentJointCutterMount",
              f"CFG-021 {rel} swing reference node componentJointCutterMount")
        check(b.findall("alignmentNode")[0].get("movingToolNode") == "componentJointCutterMountActor1",
              f"CFG-021 {rel} head turn joint componentJointCutterMountActor1")
    a, c = as_tuples(block(V706[0])), as_tuples(block(V7000[0]))
    names = {"cutterHolderColJoint": "X", "componentJointCutterMount": "X", "cutterRotJoint": "H",
             "componentJointCutterMountActor1": "H"}
    norm = lambda t: [(tag, {k: names.get(v, v) for k, v in attrs.items()}) for tag, attrs in t]  # noqa: E731
    check(norm(a) == norm(c), "CFG-022 apart from the two head names the 706 and 7000C blocks are the same")
