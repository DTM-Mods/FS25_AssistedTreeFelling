"""Aim (docs/specs/aim.md, AIM): the mod's aim step on top of the game's, its stop rules, swing and half speed."""
import math

from harness import check, near, new_game, test

ST = {"NONE": 0, "MOVE_BACK": 1, "ALIGN_X": 2, "ALIGN_Z": 3, "FINISHED": 4}

# a 706 Rottne with the mod on, the tree at (0, 0, 6), the head high above the ground and far from the tree
SETUP = """
v = rottne(); S = v.spec_automaticArmControlHarvester; T = v.tools; W = v.spec_woodHarvester
XR, YR, ZR = S.xAlignment.referenceNode, S.yAlignment.referenceNode, S.zAlignment.referenceNode
TX, TY, TZ = 0, 0, 6
pos[YR] = {0, 5, 0}
function aim(dir) AutomaticArmControlHarvester.doTreeArmAlignment(v, TX, TY, TZ, dir or 1) end
-- the swing joint turns about its local Z axis, which points up in the world
axes[T.swing.node] = {X = {1, 0, 0}, Y = {0, 0, -1}, Z = {0, 1, 0}}
function swingCalcs()
    local t = {}
    for _, c in ipairs(calls.calc) do if c.tool == T.swing then t[#t + 1] = c.target end end
    return t
end
"""


def aim_game(extra=""):
    game = new_game()
    game.run(SETUP + extra)
    return game


def moves(game):
    return {k: game.ev(f"T.{k}.externalMove") for k in ("swing", "lift", "reach", "head", "tele")}


# ---------------------------------------------------------------------------------------------------------------
# Before the aim step
# ---------------------------------------------------------------------------------------------------------------

@test
def mod_off_runs_the_game_step_unchanged():
    game = new_game()
    game.run("v = rottne({noTreeNode = true}); T = v.tools; v.atfReturnActive = true; "
             "gameStep = function(self, spec) T.lift.externalMove = 0.9; T.swing.externalMove = 0.8 end; "
             "AutomaticArmControlHarvester.doTreeArmAlignment(v, 1, 2, 3, -1)")
    check(game.ev("v.assistedTreeFellingActive") is None, "AIM-001 (the mod is off on this vehicle)")
    got = game.ev("calls.align[1]")
    check(game.ev("#calls.align") == 1 and (got.tx, got.ty, got.tz, got.direction) == (1, 2, 3, -1),
          "AIM-001 the game's step runs once with the same tree position and direction")
    check(game.ev("calls.align[1].swing == T.swing"), "AIM-001 with the swing joint")
    check(game.ev("T.lift.externalMove") == 0.9 and game.ev("T.swing.externalMove") == 0.8,
          "AIM-001 its moves are not capped")
    check(game.ev("v.atfReturnActive") is True, "AIM-001 centering is not stopped")
    check(game.ev("v.spec_automaticArmControlHarvester.atfStartTilt") is None, "AIM-001 no tilt guard")


@test
def an_aim_step_stops_centering():
    game = aim_game("v.atfReturnActive = true; aim()")
    check(game.ev("v.atfReturnActive") is False, "AIM-002 CTR-031 an aim step stops centering the crane")
    game.run("v.atfReturnActive = true; S.state = 4; aim()")
    check(game.ev("v.atfReturnActive") is False, "AIM-002 also when the aim has finished")


@test
def nothing_while_the_tree_is_in_the_head():
    for phase in ("cut", "lift", "done"):
        game = aim_game(f"v.atfFellHeld = true; v.atfFellPhase = '{phase}'; S.state = 3; aim()")
        check(game.ev("#calls.align") == 0 and game.ev("S.state") == 3 and game.ev("S.atfStartTilt") is None,
              f"AIM-003 Q held in phase {phase}: the aim step does nothing")
    game = aim_game("v.atfFellHeld = true; v.atfFellPhase = 'aim'; aim()")
    check(game.ev("#calls.align") == 1, "AIM-003 in the aim phase the aim goes on")
    game = aim_game("v.atfFellHeld = false; v.atfFellPhase = 'cut'; aim()")
    check(game.ev("#calls.align") == 1, "AIM-003 once Q is let go the aim goes on")


@test
def nothing_after_the_aim_finished():
    game = aim_game("S.state = 4; setTilt(v, 30); before = #logs; aim()")
    check(game.ev("#calls.align") == 0 and game.ev("S.state") == 4, "AIM-004 a finished aim does nothing more")
    check(game.ev("#logs == before") and game.ev("S.atfStartTilt") is None, "AIM-004 not even the tilt guard")


# ---------------------------------------------------------------------------------------------------------------
# Tilt guard
# ---------------------------------------------------------------------------------------------------------------

@test
def tilt_in_degrees():
    game = aim_game()
    for deg in (0, 3.5, 30, 120):
        game.run(f"setTilt(v, {deg})")
        check(near(game.ev("AssistedTreeFelling.getTilt(v)"), deg, 1e-9), f"AIM-010 a machine tilted {deg} deg")
    game.run("axes[v.rootNode] = {X = {1, 0, 0}, Y = {0, 1.0000001, 0}, Z = {0, 0, 1}}")
    check(game.ev("AssistedTreeFelling.getTilt(v)") == 0, "AIM-010 an up value just over 1 counts as level")


@test
def start_tilt_per_aim():
    game = aim_game("S.atfBestToTrunk = 9; S.atfStopReason = 'x'; g_time = 1000; setTilt(v, 2); aim()")
    check(near(game.ev("S.atfStartTilt"), 2), "AIM-011 a new aim takes the current tilt as its start")
    check(game.ev("S.atfStopReason") is None, "AIM-011 and clears the stop reason")
    check(game.ev("S.atfBestToTrunk") is None, "AIM-011 and the progress record")
    game.run("g_time = 1500; setTilt(v, 1); aim()")
    check(near(game.ev("S.atfStartTilt"), 1), "AIM-011 during an aim the start tilt goes down to the lowest seen")
    game.run("g_time = 2500; setTilt(v, 3); S.atfBestToTrunk = 9; aim()")
    check(near(game.ev("S.atfStartTilt"), 1) and game.ev("S.atfBestToTrunk") == 9,
          "AIM-011 1,000 ms after the last step it is still the same aim; the start tilt doesn't go up")
    game.run("g_time = 3501; S.atfStopReason = 'y'; aim()")
    check(near(game.ev("S.atfStartTilt"), 3) and game.ev("S.atfBestToTrunk") is None
          and game.ev("S.atfStopReason") is None, "AIM-011 more than 1,000 ms later a new aim starts")


def tilt_case(start, now):
    """An aim that starts at tilt `start`, then a step at tilt `now`; returns the game."""
    game = aim_game(f"g_time = 1000; setTilt(v, {start}); aim(); g_time = 1200; setTilt(v, {now}); "
                    "calls.align = {}; T.lift.externalMove = 0.3; aim()")
    return game


@test
def tilt_guard_stops_the_aim():
    for start, now, stops in ((2, 5.99, False), (2, 6.01, True), (7.5, 8.4, False), (7.5, 8.6, True), (7, 7.99, False),
                              (8.5, 9.4, False), (8.5, 9.6, True), (20, 20.99, False), (20, 21.01, True), (5, 8.5, True)):
        game = tilt_case(start, now)
        stopped = game.ev("S.state") == ST["FINISHED"] and game.ev("S.atfStopReason") == "tilt"
        check(stopped == stops, f"AIM-012 start tilt {start}, tilt {now}: stops {stops}")
        if stops:
            check(game.logged(f"WARNING [AssistedTreeFelling] Auto-aim stopped: machine tilted {now:.1f} deg "
                              f"(started at {start:.1f})"), f"AIM-012 the warning: {game.logs()}")
            check(game.ev("#calls.align") == 0, "AIM-012 AIM-024 the game's step doesn't run")


@test
def stopping_resets_every_joint():
    game = aim_game("g_time = 1000; aim(); for _, t in pairs(T) do t.externalMove = 0.3 end; S.atfStuckX = 1; "
                    "S.state = 3; g_time = 1100; setTilt(v, 5); aim()")
    check(game.ev("S.state") == ST["FINISHED"] and game.ev("S.atfStopReason") == "tilt",
          "AIM-013 the state is FINISHED and the reason remembered")
    check(game.ev("S.atfStuckX") is None, "AIM-013 the stuck record is forgotten")
    check(all(m == 0 for m in moves(game).values()), f"AIM-013 every aim joint's move is 0: {moves(game)}")


# ---------------------------------------------------------------------------------------------------------------
# Stop rules
# ---------------------------------------------------------------------------------------------------------------

@test
def aimed_tree_cuttable():
    game = aim_game()
    cut = lambda: game.ev("AssistedTreeFelling.isAimedTreeCuttable(v, TX, TZ)")  # noqa: E731
    check(cut() is False, "AIM-021 no tree in the cut area: not cuttable")
    game.run("s = headAtTree(v, 0, 7.5)")
    check(cut() is True, "AIM-021 a tree 1.5 m from the aimed tree counts")
    game.run("pos[s] = {0, 40, 7.5}")
    check(cut() is True, "AIM-021 seen from above (height ignored)")
    game.run("pos[s] = {0, 0, 7.5001}")
    check(cut() is False, "AIM-021 more than 1.5 m away: not cuttable")
    game.run("pos[s] = {1.0, 0, 7.0}")
    check(cut() is True, "AIM-021 1.41 m away, diagonally: cuttable")
    game.run("existing[s] = false")
    check(cut() is False, "AIM-021 a tree that no longer exists: not cuttable")
    game.run("v.spec_woodHarvester = nil")
    check(cut() is False, "AIM-021 no wood harvester: not cuttable")


@test
def ground_contact():
    for rise, cuttable, stops in ((1.01, True, True), (0.99, True, False), (3, False, False)):
        game = aim_game(f"g_time = 1000; setTilt(v, 2); aim(); {'headAtTree(v, TX, TZ)' if cuttable else 'headAtTree(v, 0, 8)'}; "
                        f"calls.align = {{}}; g_time = 1200; setTilt(v, {2 + rise}); aim()")
        stopped = game.ev("S.atfStopReason") == "ground"
        check(stopped == stops, f"AIM-020 tilt {rise} above the start, aimed tree cuttable {cuttable}: stops {stops}")
        if stops:
            check(game.ev("S.state") == ST["FINISHED"] and game.ev("#calls.align") == 0,
                  "AIM-020 the aim stops before the game's step")
            check(game.logged("INFO [AssistedTreeFelling] Auto-aim done: head on the ground at the tree (tilt 3.0, "
                              "started at 2.0)"), f"AIM-020 the log: {game.logs()}")


@test
def cut_height():
    game = aim_game("headAtTree(v, TX, TZ)")
    on = lambda: game.ev("AssistedTreeFelling.isHeadOnTargetTree(v, TX, TY, TZ)")  # noqa: E731
    # ground 0, tree at 0: target = max(0 - 0.5, 0 + 0) = 0
    for y, want in ((0.05, True), (-0.05, True), (0.0501, False), (-0.0501, False), (0, True)):
        game.run(f"pos[YR] = {{0, {y}, 5}}")
        check(on() is want, f"AIM-022 head at {y} m, target 0 m: {want}")
    # the tree's position minus the safety offset is higher than the ground
    game.run("pos[YR] = {0, 2.5, 5}")
    check(on() is False, "AIM-022 (tree at 0) a head at 2.5 m is not at the cut height")
    check(game.ev("AssistedTreeFelling.isHeadOnTargetTree(v, TX, 3, TZ)") is True,
          "AIM-022 tree at 3 m: the target is 3 - 0.5 = 2.5 m")
    # the ground under the node plus the cut height
    game.run("terrainHeight = function(x, z) if x == 0 and z == 5 then return 1 end return 0 end; "
             "S.treeDetectionNodeCutHeight = 0.3; pos[YR] = {0, 1.3, 5}")
    check(on() is True, "AIM-022 ground under the node 1 m + cut height 0.3 m")
    game.run("pos[YR] = {0, 1.0, 5}")
    check(on() is False, "AIM-022 the cut height counts")
    game.run("S.yAlignment.referenceNode = nil")
    check(on() is True, "AIM-022 without a height reference node a cuttable tree is enough")
    game.run("W.curSplitShape = nil")
    check(on() is False, "AIM-022 not cuttable: not at the tree")
    game.run("S.yAlignment.referenceNode = YR; pos[YR] = {0, 0, 5}; headAtTree(v, 0, 7.6)")
    check(on() is False, "AIM-022 a tree more than 1.5 m from the aimed one: not at the tree")
    # in the aim step
    game = aim_game("headAtTree(v, TX, TZ); pos[YR] = {0, 0.02, 5.5}; aim()")
    check(game.ev("S.atfStopReason") == "height" and game.ev("S.state") == ST["FINISHED"]
          and game.ev("#calls.align") == 0, "AIM-022 the aim stops with the reason height")
    check(game.logged("INFO [AssistedTreeFelling] Auto-aim done: head at cut height on the tree"),
          f"AIM-022 the log: {game.logs()}")


def stuck_game(state, extra=""):
    return aim_game(f"S.state = {ST[state]}; pos[YR] = {{0, 1, 0}}; {extra}")


@test
def stuck_head():
    for state in ("MOVE_BACK", "ALIGN_X", "ALIGN_Z"):
        game = stuck_game(state, f"g_time = 0; aim(); g_time = 1000; S.state = {ST[state]}; aim(); "
                                 f"g_time = 1500; S.state = {ST[state]}; aim()")
        check(game.ev("S.atfStopReason") is None, f"AIM-023 {state}: 1,500 ms without a move is not yet stuck")
        game.run(f"g_time = 1501; S.state = {ST[state]}; aim()")
        check(game.ev("S.atfStopReason") == "stuck" and game.ev("S.state") == ST["FINISHED"],
              f"AIM-023 {state}: more than 1,500 ms without a move: stuck")
        check(game.logged("INFO [AssistedTreeFelling] Auto-aim stopped: head stuck"), "AIM-023 the log says stuck")
    # a move of exactly 2 cm doesn't restart the clock, a move of more does
    game = stuck_game("ALIGN_Z", "g_time = 0; aim(); g_time = 1000; pos[YR] = {0, 1.0199, 0}; aim(); "
                                 "g_time = 1501; aim()")
    check(game.ev("S.atfStopReason") == "stuck", "AIM-023 up to 2 cm is no move")
    game = stuck_game("ALIGN_Z", "g_time = 0; aim(); g_time = 1000; pos[YR] = {0, 1, 0.0201}; aim(); "
                                 "g_time = 1501; aim(); g_time = 2500; aim()")
    check(game.ev("S.atfStopReason") is None and game.ev("S.atfStuckTime") == 1000,
          "AIM-023 more than 2 cm restarts the clock from the new place")
    game.run("g_time = 2501; aim()")
    check(game.ev("S.atfStopReason") == "stuck", "AIM-023 and 1,500 ms after that it is stuck")
    # without the height reference node the reach reference node is the head
    game = stuck_game("ALIGN_Z", "S.yAlignment.referenceNode = nil; pos[ZR] = {0, 1, 0}; g_time = 0; aim(); "
                                 "g_time = 1000; pos[YR] = {5, 5, 5}; aim(); g_time = 1501; aim()")
    check(game.ev("S.atfStopReason") == "stuck", "AIM-023 the reach reference node when there is no height node")
    game = stuck_game("ALIGN_Z", "S.yAlignment.referenceNode = nil; S.zAlignment.referenceNode = nil; "
                                 "S.atfStuckX = 1; g_time = 0; aim(); g_time = 1000; aim(); g_time = 1501; aim()")
    check(game.ev("S.atfStopReason") is None and game.ev("S.atfStuckX") is None,
          "AIM-023 without either node the head is never stuck")
    # any other step forgets the record
    game = stuck_game("ALIGN_Z", "g_time = 0; aim(); S.state = 0; g_time = 1000; aim()")
    check(game.ev("S.atfStuckX") is None, "AIM-023 another step forgets the record")
    game.run("S.state = 3; g_time = 1600; aim(); g_time = 2000; aim()")
    check(game.ev("S.atfStopReason") is None, "AIM-023 so the clock starts again")


@test
def rule_order():
    everything = ("g_time = 1000; setTilt(v, 2); aim(); headAtTree(v, TX, TZ); pos[YR] = {0, 0, 5.5}; "
                  "S.state = 3; S.atfStuckX, S.atfStuckY, S.atfStuckZ, S.atfStuckTime = 0, 0, 5.5, -5000; "
                  "calls.align = {}; g_time = 1200; ")
    for tilt, want in ((6.5, "tilt"), (3.5, "ground"), (2, "height")):
        game = aim_game(everything + f"setTilt(v, {tilt}); aim()")
        check(game.ev("S.atfStopReason") == want and game.ev("#calls.align") == 0,
              f"AIM-024 with tilt {tilt} and every other rule true, the first that applies is {want}")
    game = aim_game(everything + "W.curSplitShape = nil; aim()")
    check(game.ev("S.atfStopReason") == "stuck" and game.ev("#calls.align") == 0, "AIM-024 then stuck")


# ---------------------------------------------------------------------------------------------------------------
# The game's step
# ---------------------------------------------------------------------------------------------------------------

@test
def the_game_step_without_the_swing():
    game = aim_game("TX, TY, TZ = 1, 2, 3; aim(-1)")
    got = game.ev("calls.align[1]")
    check(game.ev("#calls.align") == 1 and (got.tx, got.ty, got.tz, got.direction) == (1, 2, 3, -1),
          "AIM-030 the game's step runs once with the same tree and direction")
    check(game.ev("calls.align[1].swing") is None, "AIM-030 without the swing joint")
    check(game.ev("S.xAlignment.movingTool == T.swing"), "AIM-030 the swing joint is put back afterward")


@test
def a_finish_of_the_game_goes_back_to_reaching():
    game = aim_game("S.state = 3; gameStep = function(self, spec) spec.state = 4 end; aim()")
    check(game.ev("S.state") == ST["ALIGN_Z"], "AIM-031 the game's own finish goes back to the reach step")
    game = aim_game("g_time = 1000; aim(); S.state = 3; S.atfStopReason = 'x'; "
                    "gameStep = function(self, spec) spec.state = 4 end; g_time = 1100; aim()")
    check(game.ev("S.state") == ST["FINISHED"], "AIM-031 not when the mod has a stop reason")


@test
def pull_back_at_the_end_stop():
    game = aim_game("S.state = 1; pos[XR] = {0, 3, -5}; S.atfStuckX = 0; S.atfStuckY = 1; S.atfStuckZ = 0; S.atfStuckTime = g_time; "
                    "gameStep = function(self, spec) T.reach.curRot[1] = T.reach.rotMin; T.reach.externalMove = -0.3 end; "
                    "aim()")
    check(game.ev("T.reach.externalMove") == 0, "AIM-032 the reach joint's move is set to 0")
    check(game.ev("S.atfStuckX") is None, "AIM-032 the stuck record is forgotten")
    check(game.ev("S.state") == ST["ALIGN_X"], "AIM-032 the aim goes on to the game's next step")
    game = aim_game("S.state = 1; gameStep = function(self, spec) T.reach.curRot[1] = T.reach.rotMin + math.rad(1); "
                    "T.reach.externalMove = -0.3 end; aim()")
    check(game.ev("S.state") == ST["MOVE_BACK"] and near(game.ev("T.reach.externalMove"), -0.3),
          "AIM-032 not at the end stop: the pull-back goes on")
    game = aim_game("S.state = 1; gameStep = function(self, spec) T.reach.curRot[1] = T.reach.rotMin; "
                    "T.reach.externalMove = -0.3 end; aim(-1)")
    check(game.ev("S.state") == ST["FINISHED"], "AIM-032 the next step for the direction (-1 from MOVE_BACK)")


@test
def tool_at_limit():
    game = aim_game()
    cases = [
        # rotating joint, min -80 deg, max 80 deg
        ("T.reach.externalMove = 0", False),
        ("T.reach.externalMove = nil; T.reach.curRot[1] = T.reach.rotMin", False),
        ("T.reach.externalMove = -0.1; T.reach.curRot[1] = T.reach.rotMin + math.rad(0.5)", True),
        ("T.reach.externalMove = -0.1; T.reach.curRot[1] = T.reach.rotMin + math.rad(0.6)", False),
        ("T.reach.externalMove = 0.1; T.reach.curRot[1] = T.reach.rotMin", False),
        ("T.reach.externalMove = 0.1; T.reach.curRot[1] = T.reach.rotMax - math.rad(0.5)", True),
        ("T.reach.externalMove = 0.1; T.reach.curRot[1] = T.reach.rotMax - math.rad(0.6)", False),
        ("T.reach.externalMove = -0.1; T.reach.curRot[1] = T.reach.rotMax", False),
        ("T.reach.externalMove = -0.1; T.reach.curRot[1] = -3; T.reach.rotMin = nil", False),
    ]
    for code, want in cases:
        game.run("T.reach.rotMin, T.reach.rotMax = math.rad(-80), math.rad(80); " + code)
        check(game.ev("AssistedTreeFelling.isToolAtLimit(T.reach)") is want, f"AIM-033 {code}: {want}")
    tcases = [
        ("T.tele.externalMove = -1; T.tele.curTrans[3] = T.tele.transMin + 0.01", True),
        ("T.tele.externalMove = -1; T.tele.curTrans[3] = T.tele.transMin + 0.011", False),
        ("T.tele.externalMove = 1; T.tele.curTrans[3] = T.tele.transMax - 0.01", True),
        ("T.tele.externalMove = 1; T.tele.curTrans[3] = T.tele.transMax - 0.011", False),
        ("T.tele.externalMove = 1; T.tele.curTrans[3] = T.tele.transMin", False),
        ("T.tele.externalMove = 1; T.tele.curTrans[3] = 5; T.tele.transMax = nil", False),
    ]
    for code, want in tcases:
        game.run("T.tele.transMin, T.tele.transMax = -2, 2; " + code)
        check(game.ev("AssistedTreeFelling.isToolAtLimit(T.tele)") is want, f"AIM-033 {code}: {want}")
    check(game.ev("AssistedTreeFelling.isToolAtLimit(nil)") is False, "AIM-033 no joint: not at a limit")


# ---------------------------------------------------------------------------------------------------------------
# Approach (reach step)
# ---------------------------------------------------------------------------------------------------------------

def approach(head, radius="nil", extra=""):
    """One reach step with the height reference node at `head` (x, y, z); the tree at (0, 0, 6)."""
    x, y, z = head
    return aim_game(f"S.state = 3; S.lastRadius = {radius}; pos[YR] = {{{x}, {y}, {z}}}; "
                    f"gameStep = function(self, spec) T.lift.externalMove = 0.123 end; {extra} aim()")


@test
def approach_height():
    # 0.65 m from the tree, no radius: 0.65 m from the trunk -> hold 0.8 m above the ground
    for hy, want in ((0.9, 0.3), (0.7, -0.3), (0.84, 0.27), (0.825, 0), (0.775, 0), (1.5, 0.5)):
        game = approach((0, hy, 5.35))
        got = game.ev("T.lift.externalMove")
        check(near(got, want, 1e-9), f"AIM-043 head {hy} m above the ground, 0.65 m from the trunk: move {want}: {got}")
    game = approach((0, 1.9, 5.35), extra="terrainHeight = function(x, z) if x == 0 and z == 5.35 then return 1 end "
                                          "return 0 end;")
    check(near(game.ev("T.lift.externalMove"), 0.3), "AIM-043 80 cm above the ground under the head")
    game = approach((0, 0.9, 5.35), extra="S.yAlignment.speedScale = 0.25;")
    check(near(game.ev("T.lift.externalMove"), -0.15), "AIM-043 times the height speedScale")
    game = approach((0, 0.9, 5.45))
    check(near(game.ev("T.lift.externalMove"), 0.123), "AIM-043 within 60 cm the game's own lowering stays")
    game = approach((0, 0.9, 5.4))
    check(near(game.ev("T.lift.externalMove"), 0.123), "AIM-043 exactly 60 cm: the game's own lowering stays")


@test
def distance_to_the_trunk():
    game = approach((0, 0.9, 5.25), radius="0.2")
    check(near(game.ev("T.lift.externalMove"), 0.123), "AIM-040 0.75 m from the tree minus radius 0.2 m is within 60 cm")
    game = approach((0, 0.9, 5.25), radius="0.1")
    check(near(game.ev("T.lift.externalMove"), 0.3), "AIM-040 0.75 m minus radius 0.1 m is more than 60 cm")
    game = approach((0.65, 40, 6))
    check(game.ev("T.lift.externalMove") != 0.123, "AIM-040 the distance is seen from above")
    check(near(game.ev("S.atfBestToTrunk"), 0.65), "AIM-040 0.65 m from the trunk, height ignored")
    game = approach((0, 0.9, 5.35), extra="S.yAlignment.movingTool = nil; S.atfBestToTrunk = 0.1; "
                                          "S.atfBestToTrunkTime = -10000; g_time = 0; S.atfStartTilt = 0; "
                                          "S.atfLastAimTime = 0;")
    check(game.ev("S.atfStopReason") is None, "AIM-040 without a height joint the approach rules don't run")
    game = approach((0, 0.9, 5.35), extra="S.yAlignment.referenceNode = nil; S.atfBestToTrunk = 0.1; "
                                          "S.atfBestToTrunkTime = -10000; g_time = 0; S.atfStartTilt = 0; "
                                          "S.atfLastAimTime = 0;")
    check(game.ev("S.atfStopReason") is None and near(game.ev("T.lift.externalMove"), 0.123),
          "AIM-040 without a height reference node the approach rules don't run")
    game = approach((0, 0.9, 5.35), extra="S.atfBestToTrunk = 0.1; S.atfBestToTrunkTime = -10000; g_time = 0; "
                                          "S.atfStartTilt = 0; S.atfLastAimTime = 0;")
    check(game.ev("S.atfStopReason") == "noprogress", "AIM-040 (with both, the same set-up stops for no progress)")


def progress_game():
    """A reach step every 500 ms with the head 2 m from the trunk, bobbing 3 cm so it never counts as stuck."""
    return aim_game("S.state = 3; S.lastRadius = 0; dz = 0; "
                    "function stepAt(t, z) g_time = t; S.state = 3; dz = z or dz; "
                    "pos[YR] = {0, (t / 500) % 2 * 0.03 + 0.8, 4 + dz}; aim() end; stepAt(0)")


def steps(game, start, stop, closer=None):
    """Steps every 500 ms from `start` to `stop` (ms); at `start` the head moves `closer` m toward the tree."""
    for t in range(start, stop + 1, 500):
        game.run(f"stepAt({t}{', ' + str(closer) if closer is not None and t == start else ''})")


@test
def no_progress_stops_the_aim():
    game = progress_game()
    steps(game, 500, 3000)
    check(game.ev("S.atfStopReason") is None, "AIM-041 3,000 ms without getting closer: not yet")
    game.run("stepAt(3001)")
    check(game.ev("S.atfStopReason") == "noprogress" and game.ev("S.state") == ST["FINISHED"],
          "AIM-041 more than 3,000 ms without getting closer stops the aim")
    check(game.logged("INFO [AssistedTreeFelling] Auto-aim stopped: head got no closer to the tree (2.00 m from the trunk)"),
          f"AIM-041 the log: {game.logs()}")
    # 4 cm closer is no progress, 6 cm is
    game = progress_game()
    steps(game, 1000, 3000, closer=0.04)
    game.run("stepAt(3001)")
    check(game.ev("S.atfStopReason") == "noprogress", "AIM-041 4 cm closer is no progress")
    game = progress_game()
    steps(game, 1000, 4000, closer=0.06)
    check(game.ev("S.atfStopReason") is None and near(game.ev("S.atfBestToTrunk"), 1.94),
          "AIM-041 6 cm closer is progress: the clock starts again")
    game.run("stepAt(4001)")
    check(game.ev("S.atfStopReason") == "noprogress", "AIM-041 3,000 ms after the last progress it stops")


def reach_end_game(extra="", head_z=3):
    """Reach step, head 3 m from the trunk, the reach joint driven into its end stop by the game's step."""
    return aim_game(f"S.state = 3; S.lastRadius = 0; pos[YR] = {{0, 0.8, {head_z}}}; "
                    "gameStep = function(self, spec) T.reach.curRot[1] = T.reach.rotMax; T.reach.externalMove = 0.2 end; "
                    + extra + " aim()")


@test
def telescope_out_at_the_end_stop():
    game = reach_end_game()
    check(near(game.ev("T.tele.externalMove"), 0.5), "AIM-042 the telescope is driven out (full move, capped to 0.5)")
    check(game.ev("S.atfStopReason") is None, "AIM-042 and the aim goes on")
    game = reach_end_game("T.tele.curTrans[3] = T.tele.transMax - 0.011;")
    check(near(game.ev("T.tele.externalMove"), 0.5), "AIM-042 more than 1 cm short of its maximum: still out")
    game = reach_end_game("T.tele.curTrans[3] = T.tele.transMax - 0.01;")
    check(game.ev("S.atfStopReason") == "reach" and game.ev("S.state") == ST["FINISHED"],
          "AIM-042 at its maximum the aim stops with the reason reach")
    check(game.logged("INFO [AssistedTreeFelling] Auto-aim stopped: tree out of reach (arm and telescope at their "
                      "limits, head 3.00 m from the trunk)"), f"AIM-042 the log: {game.logs()}")
    game = reach_end_game("S.alignmentNodes[2].movingTool = nil;")
    check(game.ev("S.atfStopReason") == "reach", "AIM-042 without a telescope the aim stops with the reason reach")
    game = reach_end_game("T.tele.transMax = nil;")
    check(game.ev("S.atfStopReason") == "reach", "AIM-042 a telescope without a maximum: reach")
    game = reach_end_game(head_z=5.4)
    check(game.ev("T.tele.externalMove") == 0 and game.ev("S.atfStopReason") is None,
          "AIM-042 within 60 cm of the trunk the telescope isn't used")
    game = aim_game("S.state = 3; S.lastRadius = 0; pos[YR] = {0, 0.8, 3}; "
                    "gameStep = function(self, spec) T.reach.externalMove = 0.2 end; aim()")
    check(game.ev("T.tele.externalMove") == 0 and game.ev("S.atfStopReason") is None,
          "AIM-042 the reach joint not at its end stop: no telescope")
    # the first sliding alignment joint is the telescope
    game = reach_end_game("T2 = newTool('trans', {axis = 3}); table.insert(S.alignmentNodes, 1, {movingTool = T2, "
                          "isPrerequisite = false});")
    check(near(game.ev("T2.externalMove"), 0.5) and game.ev("T.tele.externalMove") == 0,
          "AIM-042 the first sliding alignment joint is driven")


# ---------------------------------------------------------------------------------------------------------------
# Swing
# ---------------------------------------------------------------------------------------------------------------

def swing_game(extra=""):
    """Swing step: the crane tip north of the swing joint, the tree east of it (a quarter turn)."""
    return aim_game("TX, TY, TZ = 5, 0, 0; pos[XR] = {0, 3, 5}; pos[YR] = {0, 3, 5}; T.swing.curRot[3] = 0.1; "
                    "S.state = 2; " + extra)


@test
def swing_in_which_steps():
    for state, swings in (("ALIGN_X", True), ("ALIGN_Z", True), ("NONE", False), ("MOVE_BACK", False)):
        game = swing_game(f"S.state = {ST[state]}; aim()")
        check((len(game.table("swingCalcs()")) == 1) == swings, f"AIM-050 in step {state} the mod swings: {swings}")
    game = swing_game("gameStep = function(self, spec) spec.state = 4 end; g_time = 0; aim(); S.state = 2; "
                      "S.atfStopReason = 'x'; calls.calc = {}; g_time = 100; aim()")
    check(game.table("swingCalcs()") == [], "AIM-050 no swing when finished")
    game = swing_game("gameStep = function(self, spec) T.head.externalMove = 0.2 end; aim()")
    check(game.table("swingCalcs()") == [], "AIM-050 no swing while a prerequisite joint moves")
    game = swing_game("gameStep = function(self, spec) T.tele.externalMove = -0.2 end; aim()")
    check(game.table("swingCalcs()") == [], "AIM-050 no swing while the telescope (a prerequisite) moves")
    game = swing_game("S.alignmentNodes[1].isPrerequisite = false; "
                      "gameStep = function(self, spec) T.head.externalMove = 0.2 end; aim()")
    check(len(game.table("swingCalcs()")) == 1, "AIM-050 a joint that is no prerequisite doesn't hold the swing")


@test
def a_prerequisite_without_moving_tool():
    game = swing_game("table.insert(S.alignmentNodes, {isPrerequisite = true}); aim()")
    check(len(game.table("swingCalcs()")) == 1,
          "AIM-055 a prerequisite node whose moving tool wasn't found doesn't hold the swing, and no error")
    game = swing_game("table.insert(S.alignmentNodes, 1, {isPrerequisite = true}); "
                      "gameStep = function(self, spec) T.head.externalMove = 0.2 end; aim()")
    check(game.table("swingCalcs()") == [], "AIM-055 the other prerequisites still hold the swing")


@test
def swing_lines_up_the_crane_tip():
    game = swing_game("aim()")
    got = game.table("swingCalcs()")
    check(len(got) == 1 and near(got[0], 0.1 + math.pi / 2, 1e-9),
          f"AIM-051 the target is the current rotation plus the angle tip -> tree seen from above: {got}")
    check(near(game.ev("T.swing.externalMove"), 0.5), "AIM-051 AIM-060 the move from the game's function, capped")
    game = swing_game("pos[XR] = {0, 3, -5}; aim()")
    got = game.table("swingCalcs()")
    check(near(got[0], 0.1 - math.pi / 2, 1e-9), f"AIM-051 the other way around: {got}")
    game = swing_game("pos[T.swing.node] = {1, 0, 1}; pos[XR] = {1, 3, 6}; TX, TZ = 6, 1; aim()")
    check(near(game.table("swingCalcs()")[0], 0.1 + math.pi / 2, 1e-9), "AIM-051 seen from the swing joint")
    game = swing_game("S.xAlignment.referenceNode = nil; pos[YR] = {0, 3, -5}; aim()")
    check(near(game.table("swingCalcs()")[0], 0.1 - math.pi / 2, 1e-9),
          "AIM-051 without the swing reference node: the height reference node")
    game = swing_game("S.xAlignment.referenceNode = nil; S.yAlignment.referenceNode = nil; pos[ZR] = {0, 3, -5}; aim()")
    check(near(game.table("swingCalcs()")[0], 0.1 - math.pi / 2, 1e-9), "AIM-051 or else the reach reference node")
    game = swing_game("S.xAlignment.referenceNode = nil; S.yAlignment.referenceNode = nil; "
                      "S.zAlignment.referenceNode = nil; aim()")
    check(game.table("swingCalcs()") == [], "AIM-051 without any reference node there is no swing")


@test
def swing_direction_from_the_axis():
    game = swing_game("axes[T.swing.node] = {X = {1, 0, 0}, Y = {0, 0, 1}, Z = {0, -1, 0}}; aim()")
    check(near(game.table("swingCalcs()")[0], 0.1 - math.pi / 2, 1e-9), "AIM-052 an axis pointing down turns the sign")
    game = swing_game("T.swing.rotationAxis = nil; T.swing.curRot[2] = 0.2; axes[T.swing.node] = nil; "
                      "calcFn = function() return 0.3 end; aim()")
    check(near(game.table("swingCalcs()")[0], 0.2 + math.pi / 2, 1e-9), "AIM-052 no axis set: Y")
    game = swing_game("T.swing.rotationAxis = 1; T.swing.curRot[1] = 0.3; "
                      "axes[T.swing.node] = {X = {0, 1, 0}, Y = {1, 0, 0}, Z = {0, 0, 1}}; aim()")
    check(near(game.table("swingCalcs()")[0], 0.3 + math.pi / 2, 1e-9), "AIM-052 axis X")
    game = swing_game("axes[T.swing.node] = {X = {1, 0, 0}, Y = {0, 0, 1}, Z = {0.995, 0.099, 0}}; aim()")
    check(game.table("swingCalcs()") == [], "AIM-052 an axis lying flat (up part under 0.1) gives no swing")
    game = swing_game("axes[T.swing.node] = {X = {1, 0, 0}, Y = {0, 0, 1}, Z = {0.994, 0.101, 0}}; aim()")
    check(len(game.table("swingCalcs()")) == 1, "AIM-052 an up part of 0.101 swings")
    game = swing_game("axes[T.swing.node] = {X = {1, 0, 0}, Y = {0, 0, 1}, Z = {0.994, -0.101, 0}}; aim()")
    check(near(game.table("swingCalcs()")[0], 0.1 - math.pi / 2, 1e-9), "AIM-052 an up part of -0.101 swings the other way")


@test
def swing_done_goes_to_the_next_step():
    # tip at (0, 5), tree at (0.05, 5): about 0.57 deg off, under the 1 deg threshold
    small = "TX, TZ = 0.05, 5; calcFn = function() return 0 end; "
    game = swing_game(small + "aim()")
    check(game.ev("S.state") == ST["ALIGN_Z"], "AIM-053 no move and under the threshold: the next step")
    game = swing_game(small + "aim(-1)")
    check(game.ev("S.state") == ST["MOVE_BACK"], "AIM-053 the next step for the direction (-1 from ALIGN_X)")
    game = swing_game("TX, TZ = 0.1, 5; calcFn = function() return 0 end; aim()")
    check(game.ev("S.state") == ST["ALIGN_X"], "AIM-053 about 1.15 deg off: the swing step stays")
    game = swing_game("TX, TZ = 0.05, 5; calcFn = function() return 0.01 end; aim()")
    check(game.ev("S.state") == ST["ALIGN_X"] and near(game.ev("T.swing.externalMove"), 0.01),
          "AIM-053 while the swing still moves, the step stays")
    game = swing_game(small + "S.state = 3; S.lastRadius = 0; pos[YR] = {0, 0.8, 5.7}; aim()")
    check(game.ev("S.state") == ST["ALIGN_Z"], "AIM-053 only in the swing step")


@test
def no_swing_without_a_swing_joint():
    for state in ("ALIGN_X", "ALIGN_Z"):
        game = swing_game(f"S.xAlignment.movingTool = nil; S.state = {ST[state]}; "
                          "gameStep = function(self, spec) T.lift.externalMove = 0.9; T.reach.externalMove = -0.8 end; aim()")
        check(game.table("swingCalcs()") == [] and game.ev("T.swing.externalMove") == 0,
              f"AIM-054 {state}: without a swing joint the mod doesn't swing")
        check(game.ev("#calls.align") == 1 and game.ev("S.xAlignment.movingTool") is None,
              f"AIM-054 {state}: the game's step still runs, and the swing joint stays missing")
        check(game.ev("T.lift.externalMove") == 0.5 and game.ev("T.reach.externalMove") == -0.5,
              f"AIM-054 {state}: the other moves are still capped to half speed")


# ---------------------------------------------------------------------------------------------------------------
# Speed
# ---------------------------------------------------------------------------------------------------------------

@test
def half_speed():
    game = aim_game("S.state = 1; gameStep = function(self, spec) T.swing.externalMove = 0.8; T.lift.externalMove = 0.9; "
                    "T.reach.externalMove = -0.7; T.head.externalMove = 0.3; T.tele.externalMove = -2 end; aim()")
    got = moves(game)
    check(got == {"swing": 0.5, "lift": 0.5, "reach": -0.5, "head": 0.3, "tele": -0.5},
          f"AIM-060 every joint move is capped to -0.5..0.5; smaller ones stay: {got}")
    game = aim_game("S.state = 1; gameStep = function(self, spec) T.lift.externalMove = 0.5; T.reach.externalMove = -0.5;"
                    " T.head.externalMove = -0.49 end; aim()")
    got = moves(game)
    check(got["lift"] == 0.5 and got["reach"] == -0.5 and got["head"] == -0.49, f"AIM-060 0.5 stays 0.5: {got}")
