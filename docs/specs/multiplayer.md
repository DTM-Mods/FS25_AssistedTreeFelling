# Multiplayer (MP)
The server does all the work (aim rules, cut, lift, centering); a client only tells it when Q is held or let go
and when Left Shift + Q is pressed, with two events.

## Left Shift + Q
- **MP-001** On a client, starting centering sends an `ATFReturnEvent` with the vehicle to the server and starts
  nothing locally; called with "no event send" it sends nothing.
- **MP-002** `ATFReturnEvent` is written as the vehicle (node object) and nothing else.
- **MP-003** The server, receiving it from a client, starts centering on the vehicle (CTR-001) when the vehicle
  exists and the mod is on for it; on a client (from the server connection) the event does nothing.

## Q
- **MP-010** On a client, a change of "Q held" sends an `ATFFellEvent` with the vehicle and the new value to the
  server, only when the value differs from the last one sent; called with "no event send" it sends nothing.
- **MP-011** `ATFFellEvent` is written as the vehicle (node object), then held (bool).
- **MP-012** The server, receiving it from a client, sets "Q held" on the vehicle (FELL-001) when the vehicle exists
  and the mod is on for it; on a client the event does nothing.
