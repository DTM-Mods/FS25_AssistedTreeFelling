# Felling with Q (FELL)
Holding Q aims like O (aim.md) and also fells: once the head is down on the aimed tree the server cuts it, keeping
the tree in the head, lifts it until the saw is 2.25 m above the ground and holds it there, so the player can back
out. It goes through the phases aim, cut, lift and done; letting go of Q ends it at any time.

## Q held
- **FELL-001** On the server, Q pressed sets "Q held" and starts the aim phase; Q let go clears it and the phase.
  Setting the value it already has changes nothing (the phase is not restarted).
- **FELL-002** The felling runs on the server, after the game's own update, every update while the mod is on for
  the vehicle and Q is held; never on a client.
- **FELL-003** Without a wood harvester, without a phase, or in the phase done, it does nothing.
- **FELL-004** The game's own key O aims (aim.md) but never cuts: it doesn't set "Q held".

## Aim phase
- **FELL-010** The tree is cut as soon as the head holds no tree, the cut timer is idle (-1), the harvester is
  turned on, the aimed tree (the game's last target position) is cuttable (AIM-021) and the bottom of the head is at
  most 2 cm above the ground (FELL-040), whatever the aim is doing: the aim stops with the reason "ground", the
  game cuts with length 0 (the tree stays in the head), the phase becomes cut and the log gives the gap.
- **FELL-011** When the aim has finished for any other reason than "ground" or "height" (stuck, no progress, out of
  reach, tilt, none), the phase becomes done without a cut, the log says why, and the player gets the on-screen
  message `atf_message_notDown` (FELL-051), in English "Assisted felling: head didn't get down to the tree, not
  cutting. Let go of Q and try again, or cut with X." (German in modDesc, PKG-012).
- **FELL-012** When the aim has finished with "ground" or "height", the tree is cut (length 0, phase cut) under the
  same conditions as FELL-010 except the head gap: no tree held, cut timer idle, turned on, aimed tree cuttable.
- **FELL-013** Otherwise the aim phase goes on.

## Cut phase
- **FELL-020** As soon as the tree is in the head, the lift phase starts and remembers the time and the tilt.
- **FELL-021** When the tree isn't in the head more than 5,000 ms after the cut, the log says so and the phase
  becomes done.

## Lift phase
- **FELL-030** Without a height joint or a cut node the phase becomes done.
- **FELL-031** When the machine tilts more than 4 degrees above the tilt at the start of the lift, the lift stops
  with a warning and the phase becomes done.
- **FELL-032** The height joint lifts until the saw (the cut node) is 2.25 m above the ground under it: while it is
  more than 3 cm short, for at most 10,000 ms from the start of the lift, the move is the distance left divided by
  0.5 m, between 0.15 and 1 (full speed, not capped to half speed), in the direction of the height speedScale's sign.
- **FELL-033** At the height, or after 10,000 ms, the log says `Tree lifted: saw <height> m above the ground` and
  the phase becomes done; the mod sets no further lift move.

## Head above the ground
- **FELL-040** The gap between the bottom of the head and the ground is measured with rays straight up against
  vehicles, on a 7 x 7 grid 0.25 m apart reaching 0.75 m each way around the head's part (the part of the machine
  the cut node belongs to). Each ray starts 0.2 m below the ground at its point and is 0.7 m long. Only hits on the
  head's own part count; the gap is the hit distance minus 0.2 m, so a head pressed into the ground gives 0 or less.
  The smallest gap wins; no hit gives no gap, and no cut.
- **FELL-041** Without a wood harvester, a cut node, the part lookup, or with no part found (nil or 0), there is no
  gap.

## Message
- ~~**FELL-050**~~ Retired in 1.2.6.4, replaced by FELL-051 and FELL-052 (the message only showed on the server
  or host, so a player on a dedicated server never saw it).
- **FELL-051** A message goes to the player operating the vehicle: on the server, when the vehicle's owner
  connection is a player on another machine (not the local one), it is sent to that connection as an
  `ATFMessageEvent` (MP-020) and nothing shows on the server; otherwise (single player, the host's own vehicle, no
  owner connection, no `getOwnerConnection`) it shows on this machine, as the text of its key in this game's
  language.
- **FELL-052** Showing a message is a critical in-game notification, and only when the mission can show
  notifications.

## In the game
- **FELL-060** The cut keeps the tree in the head, and the lifted tree hangs clear of the ground so the machine can
  back out with it. [manual]
