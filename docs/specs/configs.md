# Auto-aim settings files (CFG)
The Rottne Pack has the game's crane auto-aim block commented out. The mod ships it in four settings files in
`configs/`, one per Rottne H21D version, with the base-game John Deere 1270G values. The 7000C versions use the
Logmax head's joint names.

## Files
- **CFG-001** The script maps each Rottne vehicle XML file name (lower case) to its settings file:
  `h21d_7000c.xml` to `configs/h21D_7000C.xml`, `h21d_7000c_6w.xml` to `configs/h21D_7000C_6W.xml`,
  `h21d_706.xml` to `configs/h21D_706.xml` and `h21d_706_6w.xml` to `configs/h21D_706_6W.xml`; no other names.
- **CFG-002** Each file has one `vehicle.automaticArmControlHarvester` block with requiresEasyArmControl false,
  foldMinLimit 0 and foldMaxLimit 0.
- **CFG-003** A 6W file has the same block as its version without 6W, attribute for attribute.
- **CFG-004** Each file's comment names its Rottne vehicle file and gives the source of its values as this page
  does: the base-game John Deere 1270G (`harvester1270G.xml`); a 7000C file also says its joint names are the Logmax
  head's. None of them says its values were taken from the Rottne Pack's commented-out block (that block differs:
  cutHeight 0.5).

## Values (all four files)
- **CFG-010** Tree detection: node `treeAutoDetectionNode`, trees from 4.5 m (minRadius) to 8 m (maxRadius) from it,
  at most 75 degrees to the side (maxAngle), cutHeight 0.
- **CFG-011** Swing (xAlignment): moving tool `craneYRotDummy`, speedScale 1.
- **CFG-012** Height (yAlignment): moving tool `heightControlArmDummy`, speedScale -0.5, reference node
  `treeAutoYReferenceNode`.
- **CFG-013** Reach (zAlignment): moving tool `mainArmDummy`, speedScale 0.25, reference node
  `treeAutoZReferenceNode`, moveBackDistance 2.0.
- **CFG-014** Two alignment nodes, both prerequisites with speedScale 10: the head turn joint to rotation 0, then the
  telescope `translateArmDummy` to translation 0.
- **CFG-015** Tree marker: width 0.3, offset 0.04, color "0 2 0", targetColor "2 2 0".

## Head joints per version
- **CFG-020** The 706 files use the John Deere joint names: swing reference node `cutterHolderColJoint` and head
  turn joint `cutterRotJoint`.
- **CFG-021** The 7000C files use the Logmax head's names: swing reference node `componentJointCutterMount` and head
  turn joint `componentJointCutterMountActor1`.
- **CFG-022** Apart from those two names the 706 and 7000C blocks are the same.

## In the game
- **CFG-030** The game's ring on the tree in reach shows yellow, green when the head is on the tree and red when the
  tree is too thick or may not be cut. [manual]
