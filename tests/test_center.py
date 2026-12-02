"""Centering the crane (docs/specs/center.md, CTR): Left Shift + Q, targets, order, speed and end."""
import math

from harness import check, near, new_game, test

# the 706 Rottne with every joint at its center pose
AT_706_POSE = """
v = rottne(); T = v.tools; S = v.spec_automaticArmControlHarvester
T.lift.curRot[1] = math.rad(4.285936); T.reach.curRot[1] = math.rad(-37.29129)
T.head.curRot[2] = 0; T.tele.curTrans[3] = -1.95; T.swing.curRot[3] = 0
"""
# a 7000C Rottne (no center pose) with every joint at its start position
AT_7000_START = """
v = rottne({file = 'C:/mods/FS25_Rottne_Pack/xml/h21D_7000C.xml'}); T = v.tools; S = v.spec_automaticArmControlHarvester
"""


def calc_targets(game, tool):
    """Targets the game's moving-tool function was asked for, for one tool (a Lua expression)."""
    return game.table(f"(function() local t = {{}} for _, c in ipairs(calls.calc) do if c.tool == {tool} then "
                      f"t[#t + 1] = c.target end end return t end)()")


@test
def starting_on_the_server():
    game = new_game()
    game.run(AT_706_POSE + "S.state = AutomaticArmControlHarvester.STATE_ALIGN_Z; g_time = 4321; "
                           "v.atfReturnIdleFrames = 7; AssistedTreeFelling.startReturn(v)")
    check(game.ev("v.atfReturnActive") is True, "CTR-001 centering is marked active")
    check(game.ev("v.atfReturnStartTime") == 4321, "CTR-001 it remembers the start time")
    check(game.ev("v.atfReturnIdleFrames") == 0, "CTR-001 no idle updates yet")
    check(game.ev("S.state") == game.ev("AutomaticArmControlHarvester.STATE_NONE"), "CTR-001 any aim stops (state NONE)")
    check(game.ev("#serverConnection.sent") == 0, "CTR-001 the server sends no event")


@test
def runs_on_the_server_after_the_game_update():
    setup = ("local o = AutomaticArmControlHarvester.onUpdate "
             "AutomaticArmControlHarvester.onUpdate = function(self, ...) "
             "if self.tools ~= nil then self.tools.tele.externalMove = 0.123 end o(self, ...) end")
    game = new_game(setup=setup)
    game.run(AT_706_POSE + "T.tele.curTrans[3] = 0; AssistedTreeFelling.startReturn(v); update(v)")
    check(near(game.ev("T.tele.externalMove"), -1), "CTR-002 centering moves the joints after the game's own update")
    game.run("c = rottne({server = false}); c.atfReturnActive = true; c.atfReturnStartTime = g_time; "
             "c.atfReturnIdleFrames = 0; c.tools.tele.curTrans[3] = 1; update(c)")
    check(near(game.ev("c.tools.tele.externalMove"), 0.123), "CTR-002 never on a client")
    game.run("w = rottne(); w.tools.tele.curTrans[3] = 1; update(w)")
    check(near(game.ev("w.tools.tele.externalMove"), 0.123), "CTR-002 only while centering is active")


@test
def the_706_center_pose():
    game = new_game()
    c = game.atf.CENTRE["h21d_706.xml"]
    got = (c.swing, c.lift, c.reach, c.telescope, c.head)
    check(got == (0, 4.285936, -37.29129, -1.95, 0), f"CTR-011 the h21d_706.xml center pose: {got}")
    # every joint away from it: the height, reach and head joints aim at their pose values
    game.run("v = rottne(); T = v.tools; T.lift.curRot[1] = 0.5; T.reach.curRot[1] = 0.5; T.head.curRot[2] = 0.5; "
             "T.tele.curTrans[3] = -1.95; T.swing.curRot[3] = 0.5; AssistedTreeFelling.startReturn(v); update(v)")
    check(near(calc_targets(game, "T.lift")[0], math.radians(4.285936)), "CTR-010 CTR-011 the height goes to 4.285936 deg")
    check(near(calc_targets(game, "T.reach")[0], math.radians(-37.29129)), "CTR-010 CTR-011 the reach goes to -37.29129 deg")
    check(near(calc_targets(game, "T.head")[0], 0), "CTR-010 CTR-011 the head turn goes to 0 deg")
    check(calc_targets(game, "T.swing") == [], "CTR-020 the swing waits while the others move")
    game.run("T.tele.curTrans[3] = 0; update(v)")
    check(near(game.ev("T.tele.externalMove"), -1), "CTR-011 the telescope goes to -1.95 m")
    game.run("T.lift.curRot[1] = math.rad(4.285936); T.reach.curRot[1] = math.rad(-37.29129); T.head.curRot[2] = 0; "
             "T.tele.curTrans[3] = -1.95; calls.calc = {}; update(v)")
    check(near(calc_targets(game, "T.swing")[0], 0), "CTR-011 CTR-020 then the swing goes to 0 deg")


@test
def start_positions_without_a_center_pose():
    game = new_game()
    game.run(AT_7000_START + "T.lift.startRot = math.rad(3); T.lift.curRot[1] = math.rad(10); "
             "T.reach.curRot[1] = math.rad(10); T.tele.startTrans = 0.5; AssistedTreeFelling.startReturn(v); update(v)")
    check(near(calc_targets(game, "T.lift")[0], math.radians(3)), "CTR-010 a turning joint goes to its start rotation")
    check(near(calc_targets(game, "T.reach")[0], 0), "CTR-010 without a start rotation: to 0")
    check(near(game.ev("T.tele.externalMove"), 1), "CTR-010 a sliding joint goes to its start translation (0.5 m)")


@test
def head_and_telescope_values_by_joint_kind():
    game = new_game()
    game.run(AT_706_POSE + "v.atfCentre = {head = 10, telescope = 0.1}; T.lift.curRot[1] = 0; T.reach.curRot[1] = 0; "
             "T.tele.curTrans[3] = 0; T.head.curRot[2] = 0; AssistedTreeFelling.startReturn(v); update(v)")
    check(near(calc_targets(game, "T.head")[0], math.radians(10)), "CTR-012 the turning alignment joint gets the head value")
    check(near(game.ev("T.tele.externalMove"), 0.4), "CTR-012 the sliding alignment joint gets the telescope value")


@test
def turning_joints_within_half_a_degree():
    game = new_game()
    game.run(AT_7000_START + "T.lift.curRot[1] = math.rad(0.49); AssistedTreeFelling.startReturn(v); update(v)")
    check(calc_targets(game, "T.lift") == [] and game.ev("T.lift.externalMove") == 0,
          "CTR-021 within half a degree a turning joint is there")
    game.run("T.lift.curRot[1] = math.rad(-0.51); update(v)")
    check(len(calc_targets(game, "T.lift")) == 1 and game.ev("T.lift.externalMove") > 0,
          "CTR-021 beyond half a degree it moves, with the game's moving-tool function")
    check(game.ev("v.atfReturnIdleFrames") == 0, "CTR-021 a moving joint is busy")
    # the game says brake (0) although the joint isn't there yet: busy, no new move
    game.run("calcFn = function(tool, target) return 0 end; T.lift.externalMove = 0.7; v.atfReturnIdleFrames = 5; update(v)")
    check(near(game.ev("T.lift.externalMove"), 0.7), "CTR-021 a braking joint gets no new move")
    check(game.ev("v.atfReturnIdleFrames") == 0, "CTR-021 a braking joint still counts as moving")
    check(calc_targets(game, "T.swing") == [], "CTR-021 CTR-020 so the swing still waits")


@test
def sliding_joints_ease_off():
    game = new_game()
    game.run(AT_7000_START + "AssistedTreeFelling.startReturn(v)")
    for cur, want in ((0.01, 0), (-0.01, 0), (0.0101, -0.0404), (0.1, -0.4), (-0.1, 0.4), (0.25, -1), (0.3, -1),
                      (-2, 1)):
        game.run(f"T.tele.externalMove = 0; T.tele.curTrans[3] = {cur}; update(v)")
        got = game.ev("T.tele.externalMove")
        check(near(got, want, 1e-9), f"CTR-022 the telescope {cur} m from its target gets move {want}: {got}")
    game.run("T.tele.startTrans = nil; T.tele.curTrans[3] = 1; T.tele.externalMove = 0.33; v.atfReturnIdleFrames = 0; update(v)")
    check(near(game.ev("T.tele.externalMove"), 0.33) and game.ev("v.atfReturnIdleFrames") == 1,
          "CTR-022 without a center value or start translation the telescope is left alone")


@test
def full_speed_and_missing_joints():
    game = new_game()
    game.run(AT_7000_START + "T.lift.curRot[1] = math.rad(40); T.tele.curTrans[3] = 1; AssistedTreeFelling.startReturn(v); update(v)")
    check(game.ev("T.lift.externalMove") == -1 and game.ev("T.tele.externalMove") == -1,
          "CTR-023 centering moves are full speed, not capped to half")
    game.run("S.zAlignment.movingTool = nil; S.alignmentNodes[1].movingTool = nil; update(v)")
    check(game.ev("v.atfReturnActive") is True, "CTR-024 a missing joint is skipped without an error")


@test
def ends_after_ten_idle_updates():
    game = new_game()
    game.run(AT_706_POSE + "AssistedTreeFelling.startReturn(v)")
    for i in range(1, 10):
        game.run("update(v)")
        check(game.ev("v.atfReturnActive") is True and game.ev("v.atfReturnIdleFrames") == i,
              f"CTR-030 after {i} idle updates centering goes on")
    game.run("update(v)")
    check(game.ev("v.atfReturnActive") is False, "CTR-030 after 10 updates in a row without a move it ends")
    # a move in between starts the count again
    game.run("AssistedTreeFelling.startReturn(v); for i = 1, 9 do update(v) end; T.tele.curTrans[3] = 0; update(v); "
             "T.tele.curTrans[3] = -1.95")
    check(game.ev("v.atfReturnIdleFrames") == 0 and game.ev("v.atfReturnActive") is True,
          "CTR-030 a move restarts the count")


@test
def gives_up_after_30_seconds():
    game = new_game()
    game.run(AT_706_POSE + "calcFn = function() return 0 end; T.lift.curRot[1] = 1; g_time = 1000; "
             "AssistedTreeFelling.startReturn(v); g_time = 31000; AutomaticArmControlHarvester.onUpdate(v, 16, true, true, true)")
    check(game.ev("v.atfReturnActive") is True, "CTR-030 30,000 ms after the start it still goes on")
    game.run("g_time = 31001; AutomaticArmControlHarvester.onUpdate(v, 16, true, true, true)")
    check(game.ev("v.atfReturnActive") is False, "CTR-030 more than 30,000 ms after the start it ends")
