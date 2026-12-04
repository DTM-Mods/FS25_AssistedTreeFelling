"""Felling with Q (docs/specs/fell.md, FELL): the cut, the lift, the head-to-ground scan and the message."""
from harness import check, mod_texts, near, new_game, test

FINISHED = 4

# a 706 Rottne with the mod on, the aimed tree at (0, 0, 6) with the head on it (green ring), Q held (aim phase)
SETUP = """
v = rottne(); S = v.spec_automaticArmControlHarvester; T = v.tools; W = v.spec_woodHarvester
S.lastTargetTrans = {0, 0, 6}
pos[v.headPart] = {0, 1, 6}
pos[S.yAlignment.referenceNode] = {0, 5, 0}
headAtTree(v, 0, 6)
-- a part of the head (its own component) whose bottom is `bottom` m above the ground at the head
function headBottom(bottom)
    local id = newNodeAt(0, 0, 0)
    v.parents[id] = v.headPart
    boxes[#boxes + 1] = {id = id, minX = -0.8, maxX = 0.8, minZ = 5.2, maxZ = 6.8, bottom = bottom}
end
AssistedTreeFelling.setFellHeld(v, true)
function fell() AssistedTreeFelling.updateFell(v) end
"""


def fell_game(extra=""):
    game = new_game()
    game.run(SETUP + extra)
    return game


# ---------------------------------------------------------------------------------------------------------------
# Q held
# ---------------------------------------------------------------------------------------------------------------

@test
def q_held_on_the_server():
    game = new_game()
    game.run("v = rottne(); AssistedTreeFelling.setFellHeld(v, true)")
    check(game.ev("v.atfFellHeld") is True and game.ev("v.atfFellPhase") == "aim",
          "FELL-001 Q pressed sets Q held and starts the aim phase")
    game.run("v.atfFellPhase = 'lift'; AssistedTreeFelling.setFellHeld(v, true)")
    check(game.ev("v.atfFellPhase") == "lift", "FELL-001 setting held again doesn't restart the phase")
    game.run("AssistedTreeFelling.setFellHeld(v, false)")
    check(game.ev("v.atfFellHeld") is False and game.ev("v.atfFellPhase") is None,
          "FELL-001 Q let go clears Q held and the phase")
    game.run("v.atfFellPhase = 'x'; AssistedTreeFelling.setFellHeld(v, false)")
    check(game.ev("v.atfFellPhase") == "x", "FELL-001 let go again changes nothing")
    check(game.ev("#serverConnection.sent") == 0, "FELL-001 the server sends nothing")


@test
def felling_runs_on_the_server_after_the_game_update():
    setup = ("local o = AutomaticArmControlHarvester.onUpdate "
             "AutomaticArmControlHarvester.onUpdate = function(self, ...) "
             "cutsSeen = self.cuts ~= nil and #self.cuts or nil; o(self, ...) end")
    game = new_game(setup=setup)
    game.run(SETUP + "headBottom(0.01); update(v)")
    check(game.table("v.cuts") == [0], "FELL-002 the server fells while Q is held")
    check(game.ev("cutsSeen") == 0, "FELL-002 after the game's own update")
    for what, code in (("a client", "v.isServer = false"), ("Q not held", "v.atfFellHeld = false"),
                       ("the mod off", "v.assistedTreeFellingActive = false")):
        game = fell_game(f"headBottom(0.01); {code}; update(v)")
        check(game.table("v.cuts") == [], f"FELL-002 nothing with {what}")


@test
def nothing_without_harvester_or_phase():
    game = fell_game("headBottom(0.01); v.spec_woodHarvester = nil; fell()")
    check(game.table("v.cuts") == [] and game.ev("v.atfFellPhase") == "aim", "FELL-003 without a wood harvester nothing")
    for phase in ("nil", "'done'"):
        game = fell_game(f"headBottom(0.01); v.atfFellPhase = {phase}; S.state = 4; S.atfStopReason = 'stuck'; fell()")
        check(game.table("v.cuts") == [] and game.ev("#notifications") == 0, f"FELL-003 in phase {phase} nothing")


@test
def o_aims_but_never_cuts():
    game = new_game()
    game.run(SETUP.replace("AssistedTreeFelling.setFellHeld(v, true)", "") + "headBottom(0.01); "
             "AutomaticArmControlHarvester.doTreeArmAlignment(v, 0, 0, 6, 1); update(v); "
             "AutomaticArmControlHarvester.doTreeArmAlignment(v, 0, 0, 6, 1); update(v)")
    check(game.ev("#calls.align") >= 1, "FELL-004 (the aim runs)")
    check(game.ev("v.atfFellHeld") is None and game.table("v.cuts") == [], "FELL-004 aiming alone never cuts")


# ---------------------------------------------------------------------------------------------------------------
# Aim phase
# ---------------------------------------------------------------------------------------------------------------

@test
def cut_as_soon_as_the_head_is_down():
    game = fell_game("S.state = 3; headBottom(0.012); g_time = 4444; fell()")
    check(game.table("v.cuts") == [0], "FELL-010 the tree is cut with length 0, whatever the aim is doing")
    check(game.ev("v.atfFellPhase") == "cut" and game.ev("v.atfFellTime") == 4444, "FELL-010 the phase becomes cut")
    check(game.ev("S.state") == FINISHED and game.ev("S.atfStopReason") == "ground", "FELL-010 the aim stops as ground")
    check(game.logged("INFO [AssistedTreeFelling] Cutting the tree: head 0.01 m above the ground, ring green"),
          f"FELL-010 the log gives the gap: {game.logs()}")
    game = fell_game("S.state = 3; headBottom(-0.1); fell()")
    check(game.table("v.cuts") == [0], "FELL-010 a head pressed into the ground cuts too")
    conditions = {
        "the head 2.5 cm up": "headBottom(0.025)",
        "no gap": "boxes = {}",
        "a tree in the head": "headBottom(0.01); W.hasAttachedSplitShape = true",
        "the cut timer running": "headBottom(0.01); W.cutTimer = 200",
        "the harvester off": "headBottom(0.01); v.turnedOn = false",
        "the tree in the cut area 1.6 m from the aimed one": "headBottom(0.01); headAtTree(v, 0, 7.6)",
    }
    for what, code in conditions.items():
        game = fell_game(f"S.state = 3; {code}; fell()")
        check(game.table("v.cuts") == [] and game.ev("v.atfFellPhase") == "aim" and game.ev("S.state") == 3,
              f"FELL-010 FELL-013 no cut with {what}: the aim phase goes on")
    game = fell_game("S.state = 3; headBottom(0.01); S.lastTargetTrans = {0, 0, 9}; fell()")
    check(game.table("v.cuts") == [], "FELL-010 the aimed tree is the game's last target position")


@test
def aim_stopped_elsewhere_doesnt_cut():
    for reason in ("stuck", "noprogress", "reach", "tilt", None):
        lua = "nil" if reason is None else f"'{reason}'"
        game = fell_game(f"S.state = 4; S.atfStopReason = {lua}; fell()")
        check(game.table("v.cuts") == [] and game.ev("v.atfFellPhase") == "done",
              f"FELL-011 aim stopped as {reason}: no cut, the phase is done")
        check(game.logged("INFO [AssistedTreeFelling] Not cutting: aim stopped before the head was down at the tree "
                          f"({reason if reason else 'nil'})"), f"FELL-011 the log says why: {game.logs()}")
        check(game.ev("#notifications") == 1 and game.ev("notifications[1].text") ==
              "Assisted felling: head didn't get down to the tree, not cutting. Let go of Q and try again, or cut with X.",
              "FELL-011 the player gets the message (the English text of atf_message_notDown)")
    # a player on a dedicated server: the message goes to them, the server shows nothing
    game = fell_game("remote = newConnection(false); v.getOwnerConnection = function() return remote end; "
                     "S.state = 4; S.atfStopReason = 'stuck'; fell()")
    check(game.ev("#notifications") == 0 and game.ev("#remote.sent") == 1
          and game.ev("remote.sent[1].key") == "atf_message_notDown",
          "FELL-011 FELL-051 the player operating the vehicle from another machine gets the message")
    game = fell_game("S.state = 4; S.atfStopReason = 'stuck'; headBottom(0.01); fell()")
    check(game.table("v.cuts") == [0], "FELL-010 FELL-011 a head on the ground still cuts after a stuck stop")


@test
def aim_finished_at_the_tree_cuts():
    for reason in ("ground", "height"):
        game = fell_game(f"S.state = 4; S.atfStopReason = '{reason}'; g_time = 999; fell()")
        check(game.table("v.cuts") == [0] and game.ev("v.atfFellPhase") == "cut" and game.ev("v.atfFellTime") == 999,
              f"FELL-012 aim finished as {reason}: cut with length 0, phase cut")
        check(game.logged("INFO [AssistedTreeFelling] Cutting the tree") and game.ev("#notifications") == 0,
              "FELL-012 the log says it cuts")
    for what, code in (("a tree in the head", "W.hasAttachedSplitShape = true"), ("the cut timer running", "W.cutTimer = 0"),
                       ("the harvester off", "v.turnedOn = false"), ("the ring not green", "W.curSplitShape = nil")):
        game = fell_game(f"S.state = 4; S.atfStopReason = 'height'; {code}; fell()")
        check(game.table("v.cuts") == [] and game.ev("v.atfFellPhase") == "aim",
              f"FELL-012 no cut with {what}; the aim phase goes on")


@test
def aim_phase_goes_on():
    for state in (0, 1, 2, 3):
        game = fell_game(f"S.state = {state}; fell()")
        check(game.table("v.cuts") == [] and game.ev("v.atfFellPhase") == "aim" and game.ev("#notifications") == 0,
              f"FELL-013 aim in step {state}, head not down: the aim phase goes on")


# ---------------------------------------------------------------------------------------------------------------
# Cut and lift phases
# ---------------------------------------------------------------------------------------------------------------

@test
def cut_phase():
    game = fell_game("v.atfFellPhase = 'cut'; v.atfFellTime = 1000; g_time = 1500; fell()")
    check(game.ev("v.atfFellPhase") == "cut", "FELL-020 waits while the tree isn't in the head")
    game.run("W.hasAttachedSplitShape = true; setTilt(v, 3); g_time = 1600; fell()")
    check(game.ev("v.atfFellPhase") == "lift" and game.ev("v.atfFellTime") == 1600, "FELL-020 the lift starts at once")
    check(near(game.ev("v.atfLiftStartTilt"), 3, 1e-9), "FELL-020 and remembers the tilt")
    game = fell_game("v.atfFellPhase = 'cut'; v.atfFellTime = 1000; g_time = 6000; fell()")
    check(game.ev("v.atfFellPhase") == "cut", "FELL-021 5,000 ms after the cut it still waits")
    game.run("g_time = 6001; fell()")
    check(game.ev("v.atfFellPhase") == "done", "FELL-021 more than 5,000 ms: done")
    check(game.logged("INFO [AssistedTreeFelling] Cut did not take the tree into the head, stopping"),
          f"FELL-021 the log says so: {game.logs()}")


def lift_game(saw_y, extra=""):
    return fell_game(f"v.atfFellPhase = 'lift'; v.atfFellTime = 1000; v.atfLiftStartTilt = 0; g_time = 1500; "
                     f"pos[W.cutNode] = {{0, {saw_y}, 6}}; T.lift.externalMove = 0\n{extra}\nfell()")


@test
def lift_needs_a_height_joint_and_cut_node():
    game = lift_game(0, "S.yAlignment.movingTool = nil")
    check(game.ev("v.atfFellPhase") == "done", "FELL-030 without a height joint: done")
    game = lift_game(0, "W.cutNode = nil")
    check(game.ev("v.atfFellPhase") == "done" and game.ev("T.lift.externalMove") == 0,
          "FELL-030 without a cut node: done")


@test
def lift_tilt_guard():
    game = lift_game(0, "v.atfLiftStartTilt = 2; setTilt(v, 5.99)")
    check(game.ev("v.atfFellPhase") == "lift" and game.ev("T.lift.externalMove") == -1,
          "FELL-031 a tilt rise up to 4 degrees: the lift goes on")
    game = lift_game(0, "v.atfLiftStartTilt = 2; setTilt(v, 6.01)")
    check(game.ev("v.atfFellPhase") == "done" and game.ev("T.lift.externalMove") == 0,
          "FELL-031 more than 4 degrees above the lift's start: the lift stops")
    check(game.logged("WARNING [AssistedTreeFelling] Lift stopped: machine tilted 6.0 deg (lift started at 2.0)"),
          f"FELL-031 with a warning: {game.logs()}")


@test
def lift_speed():
    # target: the saw 2.25 m above the ground; speedScale -0.5 (negative move = up)
    for y, want in ((0, -1), (1.75, -1), (2.0, -0.5), (2.15, -0.2), (2.2, -0.15), (2.21, -0.15)):
        game = lift_game(y)
        got = game.ev("T.lift.externalMove")
        check(near(got, want, 1e-9) and game.ev("v.atfFellPhase") == "lift",
              f"FELL-032 saw {y} m above the ground: move {want}: {got}")
    game = lift_game(1.9, "terrainHeight = function(x, z) if x == 0 and z == 6 then return 1 end return 0 end")
    check(near(game.ev("T.lift.externalMove"), -1), "FELL-032 above the ground under the saw (1 m ground)")
    game = lift_game(3.0, "terrainHeight = function(x, z) if x == 0 and z == 6 then return 1 end return 0 end")
    check(near(game.ev("T.lift.externalMove"), -0.5), "FELL-032 0.25 m short over 1 m ground: half")
    game = lift_game(2.0, "S.yAlignment.speedScale = 0.5")
    check(near(game.ev("T.lift.externalMove"), 0.5), "FELL-032 in the direction of the speedScale's sign")
    game = lift_game(0, "g_time = 10999")
    check(game.ev("T.lift.externalMove") == -1, "FELL-032 just under 10,000 ms after the lift started it still lifts")


@test
def lift_ends():
    game = lift_game(2.226)
    check(game.ev("v.atfFellPhase") == "done" and game.ev("T.lift.externalMove") == 0,
          "FELL-033 within 3 cm of the height the phase is done, no move")
    check(game.logged("INFO [AssistedTreeFelling] Tree lifted: saw 2.23 m above the ground"),
          f"FELL-033 the log gives the height: {game.logs()}")
    game = lift_game(0.5, "g_time = 11000")
    check(game.ev("v.atfFellPhase") == "done" and game.ev("T.lift.externalMove") == 0,
          "FELL-033 after 10,000 ms the phase is done")
    check(game.logged("Tree lifted: saw 0.50 m above the ground"), "FELL-033 the log gives the height")
    game.run("pos[W.cutNode] = {0, 0, 6}; g_time = 11100; fell(); update(v)")
    check(game.ev("T.lift.externalMove") == 0, "FELL-033 no further lift move once done")


# ---------------------------------------------------------------------------------------------------------------
# Head above the ground
# ---------------------------------------------------------------------------------------------------------------

def gap(game):
    return game.ev("AssistedTreeFelling.getHeadGroundGap(v)")


@test
def head_scan_grid():
    game = fell_game("pos[v.headPart] = {10, 3, 20}; terrainHeight = function(x, z) return 0.1 * x end; "
                     "rays = {}; g = AssistedTreeFelling.getHeadGroundGap(v)")
    n = game.ev("#rays")
    check(n == 49, f"FELL-040 a 7 x 7 grid of rays: {n}")
    xs = sorted({round(game.ev(f"rays[{i}].x"), 6) for i in range(1, n + 1)})
    zs = sorted({round(game.ev(f"rays[{i}].z"), 6) for i in range(1, n + 1)})
    want_x = [round(10 + d, 6) for d in (-0.75, -0.5, -0.25, 0, 0.25, 0.5, 0.75)]
    want_z = [round(20 + d, 6) for d in (-0.75, -0.5, -0.25, 0, 0.25, 0.5, 0.75)]
    check(xs == want_x and zs == want_z, f"FELL-040 0.25 m apart, 0.75 m each way around the head's part: {xs} {zs}")
    for i in range(1, n + 1):
        r = game.ev(f"rays[{i}]")
        check(near(r.y, 0.1 * r.x - 0.2, 1e-9), f"FELL-040 ray {i} starts 0.2 m below the ground at its point")
        check((r.dx, r.dy, r.dz) == (0, 1, 0) and near(r.length, 0.7), f"FELL-040 ray {i} goes 0.7 m straight up")
        check(r.flags == "VEHICLE" and r.callback == "atfHeadScanCallback" and game.ev(f"rays[{i}].target == v"),
              f"FELL-040 ray {i} looks for vehicles")
    check(game.ev("g") is None, "FELL-040 no hit gives no gap")


@test
def head_scan_gap():
    game = fell_game("headBottom(0.3)")
    check(near(gap(game), 0.3, 1e-9), "FELL-040 the gap is the hit distance minus 0.2 m")
    game.run("boxes[#boxes + 1] = {id = boxes[1].id, minX = 0.7, maxX = 0.8, minZ = 6.7, maxZ = 6.8, bottom = 0.12}")
    check(near(gap(game), 0.12, 1e-9), "FELL-040 the smallest gap wins, out to the grid's corner")
    game = fell_game("headBottom(-0.15)")
    check(near(gap(game), -0.15, 1e-9), "FELL-040 a head pressed into the ground gives less than 0")
    game = fell_game("headBottom(0.49)")
    check(near(gap(game), 0.49, 1e-9), "FELL-040 0.49 m above the ground is in reach of the rays")
    game = fell_game("headBottom(0.51)")
    check(gap(game) is None, "FELL-040 0.51 m is beyond the 0.7 m rays: no gap")
    game = fell_game("headBottom(0.1); boxes[1].minX = 0.76; boxes[1].maxX = 2")
    check(gap(game) is None, "FELL-040 nothing beyond 0.75 m from the head")
    game = fell_game("local id = newNodeAt(0, 0, 0); v.parents[id] = newNodeAt(0, 0, 0); "
                     "boxes[1] = {id = id, minX = -1, maxX = 1, minZ = 5, maxZ = 7, bottom = 0.1}")
    check(gap(game) is None, "FELL-040 another part of the machine doesn't count")
    game = fell_game("boxes[1] = {id = 0, minX = -1, maxX = 1, minZ = 5, maxZ = 7, bottom = 0.1}")
    check(gap(game) is None, "FELL-040 a hit on nothing (id 0) doesn't count")


@test
def no_gap_without_head():
    cases = {
        "no wood harvester": "v.spec_woodHarvester = nil",
        "no cut node": "W.cutNode = nil",
        "no part lookup": "v.getParentComponent = nil",
        "part 0": "v.parents[W.cutNode] = nil",
        "part nil": "v.getParentComponent = function() return nil end",
    }
    for what, code in cases.items():
        game = fell_game(f"headBottom(0.01); {code}; rays = {{}}")
        check(gap(game) is None and game.ev("#rays") == 0, f"FELL-041 {what}: no gap")


# ---------------------------------------------------------------------------------------------------------------
# Message
# ---------------------------------------------------------------------------------------------------------------

@test
def on_screen_message():
    game = new_game()
    game.run("AssistedTreeFelling.showNotification('hello')")
    check(game.ev("#notifications") == 1 and game.ev("notifications[1].kind") == "CRITICAL"
          and game.ev("notifications[1].text") == "hello", "FELL-052 a critical in-game notification")
    game.run("g_currentMission.addIngameNotification = nil; AssistedTreeFelling.showNotification('x')")
    check(game.ev("#notifications") == 1, "FELL-052 nothing when the mission can't show notifications")
    game.run("g_currentMission = nil; AssistedTreeFelling.showNotification('x')")
    check(game.ev("#notifications") == 1, "FELL-052 nothing without a mission")


@test
def message_goes_to_the_player_operating_the_vehicle():
    en = mod_texts("en")["atf_message_notDown"]
    game = new_game()
    game.run("v = rottne(); remote = newConnection(false); v.getOwnerConnection = function() return remote end; "
             "AssistedTreeFelling.showMessage(v, 'atf_message_notDown')")
    check(game.ev("#remote.sent") == 1 and game.ev("getmetatable(remote.sent[1]).__index == ATFMessageEvent")
          and game.ev("remote.sent[1].key") == "atf_message_notDown" and game.ev("#notifications") == 0,
          "FELL-051 on the server, a player on another machine gets an ATFMessageEvent with the key; nothing shows here")
    cases = {
        "the host's own vehicle (local connection)": "loc = newConnection(false, true); "
                                                    "v.getOwnerConnection = function() return loc end",
        "no owner connection": "v.getOwnerConnection = function() return nil end",
        "no getOwnerConnection": "v.getOwnerConnection = nil",
        "not the server": "v.isServer = false; v.getOwnerConnection = function() return remote end",
    }
    for what, code in cases.items():
        game.run("notifications = {}; remote.sent = {}; " + code + "; AssistedTreeFelling.showMessage(v, 'atf_message_notDown')")
        check(game.ev("#notifications") == 1 and game.ev("notifications[1].text") == en and game.ev("#remote.sent") == 0,
              f"FELL-051 {what}: the message shows on this machine, as the key's text: {game.ev('notifications[1] and notifications[1].text')}")
    game.run("loc.sent = loc.sent or {}")
    check(game.ev("#loc.sent") == 0, "FELL-051 nothing is sent to the local connection")
    de = new_game(language="de")
    de.run("AssistedTreeFelling.showMessage(nil, 'atf_message_notDown')")
    check(de.ev("notifications[1].text") == mod_texts("de")["atf_message_notDown"] != en,
          "FELL-051 in this game's language (German)")
