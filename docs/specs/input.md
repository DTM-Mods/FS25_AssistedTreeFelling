# Keys (KEY)
Q (hold) aims and fells, Left Shift + Q centers the crane. Both keys sit next to the game's own auto-aim key O on a
Rottne where the mod is on (load.md). Q shows only while the game shows O.

## Registration
- **KEY-001** The keys are added after the game's own auto-aim keys, only on a machine with a player (a client or
  the host), only on a vehicle where the mod is on, and only when the vehicle takes input while not selected
  (isActiveForInputIgnoreSelection).
- **KEY-002** Q (`ATF_AUTO_FELL`) is a powered action event (only with the engine on) that reports key down every
  frame and key up (triggerUp true, triggerDown false, triggerAlways true, startActive true), with very high text
  priority, and starts hidden.
- **KEY-003** Left Shift + Q (`ATF_RETURN`) is an action event that reports the key press once (triggerUp false,
  triggerDown true, triggerAlways false, startActive true), with normal text priority; it is always shown.
- **KEY-004** Q is shown exactly when the game shows its own aim key: whenever the game updates its auto-aim action
  events with a state, it does so first, then Q is set active to the same state. Without action events, or without
  Q among them, nothing more happens and nothing fails.
- **KEY-005** When the game gives no action event id for a key (it wasn't added), the mod sets neither its text
  priority nor whether it shows, and the other key is still added.

## Q
- **KEY-010** Q passes its input value to the game's own aim input (setTreeArmAlignmentInput), exactly like O.
- **KEY-011** Q also sets "Q held" (fell.md) to whether the value is above 0, and remembers the time of the last
  input above 0.
- **KEY-012** Q counts as let go when no Q input above 0 came for more than 300 ms (the game hides the key once the
  tree is cut, so the key-up can be missed). This runs on every machine (server and client), after
  the game's own update.

## Left Shift + Q
- **KEY-020** Left Shift + Q starts centering the crane (center.md).
