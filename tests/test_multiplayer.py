"""Multiplayer (docs/specs/multiplayer.md, MP): the two events a client sends to the server."""
import harness
from harness import check, mod_texts, new_game, test

STREAM = 7


def pair():
    """A client and a server game, each with the same Rottne (network id 1) and a vehicle where the mod is off (2)."""
    client = new_game()
    client.run("v = rottne({server = false, netId = 1}); off = rottne({server = false, netId = 2, "
               "file = 'C:/mods/other/h21D_706.xml'})")
    server = new_game()
    server.run("v = rottne({client = false, netId = 1}); off = rottne({client = false, netId = 2, "
               "file = 'C:/mods/other/h21D_706.xml'})")
    return client, server


def transfer(client, event_expr, server, from_server=False):
    harness.STREAMS.pop(STREAM, None)
    client.run(f"{event_expr}:writeStream({STREAM}, nil)")
    written = list(harness.STREAMS.get(STREAM, []))
    server.run(f"e = {event_expr.split('.')[0]}.emptyNew(); "
               f"e:readStream({STREAM}, newConnection({'true' if from_server else 'false'}))")
    return written


@test
def client_sends_centering_to_the_server():
    client, _ = pair()
    client.run("AssistedTreeFelling.startReturn(v)")
    check(client.ev("#serverConnection.sent") == 1, "MP-001 a client sends one event")
    check(client.ev("getmetatable(serverConnection.sent[1]).__index == ATFReturnEvent"),
          "MP-001 it is an ATFReturnEvent")
    check(client.ev("serverConnection.sent[1].vehicle == v"), "MP-001 with the vehicle")
    check(client.ev("v.atfReturnActive") is None, "MP-001 nothing starts on the client")
    client.run("AssistedTreeFelling.startReturn(v, true)")
    check(client.ev("#serverConnection.sent") == 1, "MP-001 with no event send it sends nothing")


@test
def return_event_on_the_wire_and_on_the_server():
    client, server = pair()
    written = transfer(client, "ATFReturnEvent.new(v)", server)
    check(written == [("node", 1)], f"MP-002 the vehicle as a node object and nothing else: {written}")
    check(server.ev("e.vehicle == v") and server.ev("v.atfReturnActive") is True,
          "MP-003 the server starts centering on the vehicle")
    check(server.ev("v.spec_automaticArmControlHarvester.state") == 0, "MP-003 like CTR-001 (aim state NONE)")
    # from the server connection (on a client), a vehicle where the mod is off, or a vehicle that doesn't exist
    _, s2 = pair()
    transfer(client, "ATFReturnEvent.new(v)", s2, from_server=True)
    check(s2.ev("v.atfReturnActive") is None, "MP-003 from the server connection the event does nothing")
    transfer(client, "ATFReturnEvent.new(off)", s2)
    check(s2.ev("off.atfReturnActive") is None, "MP-003 the mod off on the vehicle: nothing")
    client.run("ghost = {netId = 99}")
    transfer(client, "ATFReturnEvent.new(ghost)", s2)
    check(s2.ev("e.vehicle") is None and s2.ev("v.atfReturnActive") is None,
          "MP-003 a vehicle that doesn't exist: nothing, no error")


@test
def client_sends_q_changes_only():
    client, _ = pair()
    client.run("AssistedTreeFelling.setFellHeld(v, true)")
    check(client.ev("#serverConnection.sent") == 1, "MP-010 Q held on a client sends one event")
    check(client.ev("getmetatable(serverConnection.sent[1]).__index == ATFFellEvent")
          and client.ev("serverConnection.sent[1].vehicle == v") and client.ev("serverConnection.sent[1].held") is True,
          "MP-010 an ATFFellEvent with the vehicle and held true")
    check(client.ev("v.atfFellHeld") is None, "MP-010 the client doesn't set Q held itself")
    client.run("AssistedTreeFelling.setFellHeld(v, true)")
    check(client.ev("#serverConnection.sent") == 1, "MP-010 the same value again sends nothing")
    client.run("AssistedTreeFelling.setFellHeld(v, false, true)")
    check(client.ev("#serverConnection.sent") == 1, "MP-010 with no event send nothing is sent")
    client.run("AssistedTreeFelling.setFellHeld(v, false)")
    check(client.ev("#serverConnection.sent") == 2 and client.ev("serverConnection.sent[2].held") is False,
          "MP-010 Q let go sends held false")
    client.run("AssistedTreeFelling.setFellHeld(v, false)")
    check(client.ev("#serverConnection.sent") == 2, "MP-010 let go again sends nothing")


@test
def fell_event_on_the_wire_and_on_the_server():
    client, server = pair()
    written = transfer(client, "ATFFellEvent.new(v, true)", server)
    check(written == [("node", 1), ("bool", True)], f"MP-011 the vehicle, then held: {written}")
    check(server.ev("v.atfFellHeld") is True and server.ev("v.atfFellPhase") == "aim",
          "MP-012 the server sets Q held on the vehicle (FELL-001)")
    written = transfer(client, "ATFFellEvent.new(v, false)", server)
    check(written == [("node", 1), ("bool", False)], f"MP-011 held false: {written}")
    check(server.ev("v.atfFellHeld") is False and server.ev("v.atfFellPhase") is None, "MP-012 and clears it")
    _, s2 = pair()
    transfer(client, "ATFFellEvent.new(v, true)", s2, from_server=True)
    check(s2.ev("v.atfFellHeld") is None, "MP-012 from the server connection the event does nothing")
    transfer(client, "ATFFellEvent.new(off, true)", s2)
    check(s2.ev("off.atfFellHeld") is None, "MP-012 the mod off on the vehicle: nothing")
    client.run("ghost = {netId = 99}")
    transfer(client, "ATFFellEvent.new(ghost, true)", s2)
    check(s2.ev("e.vehicle") is None and s2.ev("v.atfFellHeld") is None, "MP-012 a vehicle that doesn't exist: nothing")


@test
def message_event_on_the_wire_and_on_the_player_s_game():
    server = new_game()
    client = new_game()
    written = transfer(server, "ATFMessageEvent.new('atf_message_notDown')", client, from_server=True)
    check(written == [("string", "atf_message_notDown")], f"MP-020 the l10n key and nothing else: {written}")
    check(client.ev("#notifications") == 1 and client.ev("notifications[1].kind") == "CRITICAL"
          and client.ev("notifications[1].text") == mod_texts("en")["atf_message_notDown"],
          "MP-021 the player's game shows the key's text")
    german = new_game(language="de")
    transfer(server, "ATFMessageEvent.new('atf_message_notDown')", german, from_server=True)
    check(german.ev("notifications[1].text") == mod_texts("de")["atf_message_notDown"],
          "MP-021 in the player's own language (German)")
    s2 = new_game()
    transfer(server, "ATFMessageEvent.new('atf_message_notDown')", s2, from_server=False)
    check(s2.ev("#notifications") == 0, "MP-022 from a client (on the server) it shows nothing")
    transfer(server, "ATFMessageEvent.new('input_ATF_RETURN')", s2, from_server=True)
    check(s2.ev("#notifications") == 0, "MP-022 a key that is not one of the mod's own atf_ texts shows nothing")
