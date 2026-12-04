# Aim (AIM)
The mod takes over the game's aim step (`doTreeArmAlignment`) on a Rottne where it is on. The game still moves
the reach, the height and the head joints; the mod adds its own stop rules, a tilt guard, a pull-back fix, an
approach height, the telescope, its own swing and half speed. The same aim runs for Q and for the game's O key.
Distances "seen from above" ignore the height.

## Before the aim step
- **AIM-001** On a vehicle where the mod is off, the game's own aim step runs unchanged with the same tree
  position and direction, and nothing else happens.
- **AIM-002** Every aim step on a vehicle where the mod is on stops centering the crane (center.md).
- **AIM-003** While Q is held and the felling is past its aim phase (cut, lift or done, fell.md), the aim step does
  nothing until Q is let go: the tree is in the head.
- **AIM-004** Once the aim has finished (state FINISHED), further aim steps do nothing.

## Tilt guard
- **AIM-010** The tilt is the angle in degrees between the machine's up direction and the world's up direction.
- **AIM-011** A new aim (the first, or the first aim step more than 1,000 ms after the last one) takes the current
  tilt as its start tilt and clears the stop reason and the progress record (AIM-041); during an aim the start tilt
  only goes down, to the lowest tilt seen.
- **AIM-012** The aim stops with the reason "tilt" and a warning `Auto-aim stopped: machine tilted <tilt> deg
  (started at <start>)` when the tilt is more than 4 degrees above the start tilt, or above 8 degrees while more
  than 1 degree above the start tilt.
- **AIM-013** Stopping an aim sets the state to FINISHED, remembers the reason, forgets the stuck record (AIM-023)
  and sets the move of every aim joint (swing, height, reach and every alignment node) to 0.

## Stop rules
- **AIM-020** Ground contact: when the tilt is more than 1 degree above the start tilt and the aimed tree is
  cuttable (AIM-021), the aim stops with the reason "ground" and the log says the head is on the ground at the tree.
- **AIM-021** The aimed tree is cuttable (green ring) when the head has a tree in its cut area that still exists and
  stands within 1.5 m of the aimed tree, seen from above. No wood harvester, no tree in the cut area or a tree that
  no longer exists: not cuttable.
- **AIM-022** Cut height: when the aimed tree is cuttable and the height reference node is within 5 cm (up or down)
  of the game's target height, the higher of the tree's position minus the game's safety offset and the ground
  under the node plus the cut height, the aim stops with the reason "height". Without a height reference node a
  cuttable aimed tree is enough.
- **AIM-023** Stuck: in the pull-back, swing and reach steps (MOVE_BACK, ALIGN_X, ALIGN_Z), when the head (the
  height reference node, or else the reach reference node) has moved no more than 2 cm from where it was for more
  than 1,500 ms, the aim stops with the reason "stuck". A move of more than 2 cm restarts the clock from the new
  place; any other step forgets the record. Without either reference node the head is never stuck.
- **AIM-024** The rules are checked in the order tilt, ground contact, cut height, stuck, before the game's step;
  the first that applies ends the aim step.

## The game's step
- **AIM-030** Otherwise the game's own aim step runs with the same tree and direction but without the swing joint
  (the game must not swing); the swing joint is put back afterward.
- **AIM-031** When the game's step finishes the aim on its own (no stop reason of the mod), the aim goes back to the
  reach step (ALIGN_Z) and keeps lowering until one of the mod's rules ends it.
- **AIM-032** Pull-back: in the pull-back step (MOVE_BACK), once the reach joint is driven into its end stop, its
  move is set to 0, the stuck record is forgotten and the aim goes on to the game's next step.
- **AIM-033** A joint is driven into its end stop when it moves toward a limit and is within half a degree (a
  turning joint) or 1 cm (a sliding joint) of it; a joint without a move, moving away from its limit, or without
  that limit set, is not.

## Approach (reach step)
- **AIM-040** The approach rules (AIM-041 to AIM-043) run in the reach step (ALIGN_Z) when there is a height joint
  and a height reference node. The distance to the trunk is then the distance from the height reference node to the
  tree, seen from above, minus the tree's radius (0 when unknown).
- **AIM-041** No progress: when that distance hasn't dropped more than 5 cm below the best so far for more than
  3,000 ms, the aim stops with the reason "noprogress" and the log says the head got no closer.
- **AIM-042** Telescope: more than 60 cm from the trunk with the reach joint at its end stop, the telescope (the
  first sliding alignment joint) is driven out at full move (then capped, AIM-060) while it is more than 1 cm short
  of its maximum; at its maximum, or without a telescope, the aim stops with the reason "reach" and the log says the
  tree is out of reach.
- **AIM-043** Approach height: more than 60 cm from the trunk the height joint holds the head 80 cm above the ground
  under it, with the game's formula, move = (offset + 0.5 x sign of offset) x the height speedScale, and no move
  within 3 cm of that height. Within 60 cm the game's own lowering stays.

## Swing
- **AIM-050** The mod swings in every step except none, finished and pull-back, and only once every prerequisite
  alignment joint has stopped (move 0).
- **AIM-055** A prerequisite alignment node whose moving tool wasn't found doesn't hold the swing back and raises no
  error; the other prerequisites still do (AIM-050).
- **AIM-051** The swing turns the crane so that the crane tip (the swing reference node, or else the height, or else
  the reach reference node) lines up with the tree as seen from above from the swing joint; the target is the
  joint's current rotation plus that angle, and the move comes from the game's moving-tool function. Without any
  reference node there is no swing.
- **AIM-052** The angle's sign follows whether the swing joint's rotation axis (Y when not set) points up or down in
  the world; an axis that lies within about 6 degrees of flat (up part under 0.1) gives no swing.
- **AIM-053** When the swing needs no move and the angle is under the swing threshold during the swing step
  (ALIGN_X), the aim goes on to the game's next step.
- **AIM-054** Without a swing joint (the swing's moving tool not found) the mod doesn't swing; the rest of the aim
  step (the game's step, the approach rules and half speed) runs as usual.

## Speed
- **AIM-060** At the end of each aim step every joint move (swing, height, reach, every alignment node) is capped to
  half speed, -0.5 to 0.5; smaller moves stay as they are.

## In the game
- **AIM-070** Holding Q or O, the crane swings to the marked tree, reaches in and sets the head on the trunk at the
  ground without rocking the machine over. [manual]
