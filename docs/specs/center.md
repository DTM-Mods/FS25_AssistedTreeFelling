# Centering the crane (CTR)
Left Shift + Q puts the crane back: first the height, reach and head joints (head turn and telescope) go to their
targets, then the swing turns the crane straight ahead. It runs on the server at full speed and ends by itself.

## Starting
- **CTR-001** On the server, centering starts: it is marked active, remembers the start time, counts no idle
  updates yet and stops any aim (state NONE).
- **CTR-002** Centering runs on the server, after the game's own update, every update while it is active.

## Targets
- **CTR-010** Each joint goes to its center pose value when the vehicle has one (LOAD-021), or else to its start
  position from the vehicle XML: the start rotation (0 when not set) or the start translation.
- **CTR-011** The `h21d_706.xml` center pose: swing 0 degrees, height (lift) 4.285936 degrees, reach -37.29129
  degrees, telescope -1.95 m, head turn 0 degrees.
- **CTR-012** Of the alignment nodes, the sliding one gets the telescope value and the turning one the head turn
  value.

## Moving
- **CTR-020** The height, reach and alignment joints move every update until each is there; the swing moves only in
  an update where none of them has to move.
- **CTR-021** A turning joint is there within half a degree. Otherwise its move comes from the game's moving-tool
  function toward the target; when that gives 0 while the joint is not there yet (the game is braking), the joint
  still counts as moving and gets no new move.
- **CTR-022** A sliding joint is there within 1 cm. Otherwise its move is 4 x the distance left, between -1 and 1:
  full speed, easing off over the last 25 cm. A sliding joint with neither a center value nor a start translation
  is left alone.
- **CTR-023** Centering moves are full speed: they are not capped to half speed.
- **CTR-024** A missing joint is skipped.

## Ending
- **CTR-030** Centering ends after 10 updates in a row in which no joint had to move, or more than 30,000 ms after
  it started.
- **CTR-031** Any aim step stops it (AIM-002).

## In the game
- **CTR-040** The crane folds back and swings straight ahead without sweeping around stretched out. [manual]
