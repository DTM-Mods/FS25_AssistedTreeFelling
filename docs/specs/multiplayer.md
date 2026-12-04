# Multiplayer (MP)
The server does all the work (aim rules, cut, lift, centering); a client only tells it when Q is held or let go
and when Left Shift + Q is pressed, with two events. A third event brings the server's messages to the player.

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

## Messages
- **MP-020** `ATFMessageEvent` is written as the message's l10n key (string) and nothing else.
- **MP-021** A player's game, receiving it from the server, shows the text of that key in its own language
  (FELL-052).
- **MP-022** The event shows nothing when it comes from a client (on the server) or when its key is not one of the
  mod's own (`atf_...`).
