"""Keys (docs/specs/input.md, KEY): Q and Left Shift + Q, registration, when Q shows, what the keys do."""
from harness import check, new_game, test

# a stand-in for the game's onUpdate that records whether Q was still held while the game's own update ran
SEE_HELD = ("local o = AutomaticArmControlHarvester.onUpdate "
            "AutomaticArmControlHarvester.onUpdate = function(self, ...) heldSeen = self.atfFellHeld; o(self, ...) end")


def registered(game):
    return sorted(game.ev("(function() local t = {} for k in pairs(v.registered) do t[#t + 1] = k end "
                          "table.sort(t) return table.concat(t, ',') end)()").split(",")) if game.ev(
        "next(v.registered) ~= nil") else []


@test
def keys_are_added_after_the_game_keys():
    game = new_game()
    game.run("v = rottne(); AutomaticArmControlHarvester.onRegisterActionEvents(v, true, true)")
    check(registered(game) == ["ATF_AUTO_FELL", "ATF_RETURN"], "KEY-001 both keys are added on a Rottne with the mod on")
    check(game.table("trace") == ["game.onRegisterActionEvents", "mod.add ATF_AUTO_FELL", "mod.add ATF_RETURN"],
          f"KEY-001 after the game's own keys: {game.table('trace')}")
    check(game.ev("v.spec_automaticArmControlHarvester.actionEvents.ATF_AUTO_FELL ~= nil"),
          "KEY-001 into the game's auto-aim action events")


@test
def keys_are_not_added_without_player_mod_or_input():
    cases = {
        "a server without a player (isClient false)": ("rottne({client = false})", "true, true"),
        "a vehicle where the mod is off": ("rottne({file = 'C:/mods/other/h21D_706.xml'})", "true, true"),
        "a vehicle that doesn't take input while not selected": ("rottne()", "true, false"),
    }
    for what, (make, args) in cases.items():
        game = new_game()
        game.run(f"v = {make}; AutomaticArmControlHarvester.onRegisterActionEvents(v, {args})")
        check(registered(game) == [], f"KEY-001 no keys on {what}")
        check(game.ev("#calls.register") == 1, f"KEY-001 the game's own keys are still registered on {what}")


@test
def q_is_a_powered_hold_key_that_starts_hidden():
    game = new_game()
    game.run("v = rottne(); AutomaticArmControlHarvester.onRegisterActionEvents(v, true, true); "
             "q = v.registered.ATF_AUTO_FELL")
    check(game.ev("q.kind") == "powered", "KEY-002 Q is a powered action event")
    check(game.ev("q.target == v and q.callback == AssistedTreeFelling.actionEventAutoFell"),
          "KEY-002 Q calls the mod's Q function on the vehicle")
    flags = (game.ev("q.triggerUp"), game.ev("q.triggerDown"), game.ev("q.triggerAlways"), game.ev("q.startActive"))
    check(flags == (True, False, True, True), f"KEY-002 triggerUp, not triggerDown, triggerAlways, startActive: {flags}")
    check(game.ev("q.callbackState") is None, "KEY-002 no callback state")
    check(game.ev("g_inputBinding.priority[q.id]") == "VERY_HIGH", "KEY-002 very high text priority")
    check(game.ev("g_inputBinding.active[q.id]") is False, "KEY-002 Q starts hidden")


@test
def left_shift_q_is_a_press_key_always_shown():
    game = new_game()
    game.run("v = rottne(); AutomaticArmControlHarvester.onRegisterActionEvents(v, true, true); "
             "r = v.registered.ATF_RETURN")
    check(game.ev("r.kind") == "plain", "KEY-003 Left Shift + Q is a plain action event")
    check(game.ev("r.target == v and r.callback == AssistedTreeFelling.actionEventReturn"),
          "KEY-003 it calls the mod's centering function on the vehicle")
    flags = (game.ev("r.triggerUp"), game.ev("r.triggerDown"), game.ev("r.triggerAlways"), game.ev("r.startActive"))
    check(flags == (False, True, False, True), f"KEY-003 triggerDown once, startActive: {flags}")
    check(game.ev("g_inputBinding.priority[r.id]") == "NORMAL", "KEY-003 normal text priority")
    check(game.ev("g_inputBinding.active[r.id]") is None, "KEY-003 never hidden")


@test
def a_key_without_an_action_event_id():
    # the game adds neither key (no id): nothing is set for them, and nothing fails
    game = new_game()
    game.run("v = rottne(); asked = {}; "
             "function v:addPoweredActionEvent(tbl, action) asked[#asked + 1] = action; return false, nil end; "
             "function v:addActionEvent(tbl, action) asked[#asked + 1] = action; return false, nil end; "
             "g_inputBinding.activeCalls = {}; AutomaticArmControlHarvester.onRegisterActionEvents(v, true, true)")
    check(game.table("asked") == ["ATF_AUTO_FELL", "ATF_RETURN"], "KEY-005 both keys are still asked for")
    check(game.ev("next(g_inputBinding.priority)") is None and game.ev("#g_inputBinding.activeCalls") == 0,
          "KEY-005 no text priority and no show/hide for a key without an id")
    # only Q has no id: Left Shift + Q is still added with its priority
    game = new_game()
    game.run("v = rottne(); function v:addPoweredActionEvent(tbl, action) return false, nil end; "
             "g_inputBinding.activeCalls = {}; AutomaticArmControlHarvester.onRegisterActionEvents(v, true, true)")
    check(game.ev("v.registered.ATF_RETURN ~= nil") and game.ev("g_inputBinding.priority.id_ATF_RETURN") == "NORMAL",
          "KEY-005 the other key is still added, with its priority")
    check(game.ev("#g_inputBinding.activeCalls") == 0 and game.ev("g_inputBinding.priority[1]") is None,
          "KEY-005 nothing is set for Q")


@test
def q_shows_with_the_game_key():
    game = new_game()
    game.run("v = rottne(); AutomaticArmControlHarvester.onRegisterActionEvents(v, true, true); trace = {}; "
             "g_inputBinding.activeCalls = {}")
    for state in (True, False, True):
        game.run(f"AutomaticArmControlHarvester.updateActionEvents(v, {str(state).lower()})")
        check(game.ev("g_inputBinding.active['id_ATF_AUTO_FELL']") is state, f"KEY-004 Q is set active {state}")
    check(game.table("calls.updateActionEvents") == [True, False, True], "KEY-004 the game's own update runs each time")
    check(game.ev("#g_inputBinding.activeCalls") == 3 and game.ev("g_inputBinding.activeCalls[1].id") == "id_ATF_AUTO_FELL",
          "KEY-004 only Q is set, once per update")
    check(game.ev("g_inputBinding.active['id_ATF_RETURN']") is None, "KEY-004 Left Shift + Q is not touched")
    game.run("local o = g_inputBinding.setActionEventActive; "
             "function g_inputBinding:setActionEventActive(id, a) trace[#trace + 1] = 'set ' .. id; o(self, id, a) end; "
             "trace = {}; AutomaticArmControlHarvester.updateActionEvents(v, false)")
    check(game.table("trace") == ["game.updateActionEvents", "set id_ATF_AUTO_FELL"],
          f"KEY-004 the game's own update first, then Q: {game.table('trace')}")
    # without action events, or without Q among them
    game.run("w = rottne(); g_inputBinding.activeCalls = {}; w.spec_automaticArmControlHarvester.actionEvents = nil; "
             "AutomaticArmControlHarvester.updateActionEvents(w, true); "
             "w.spec_automaticArmControlHarvester.actionEvents = {}; AutomaticArmControlHarvester.updateActionEvents(w, true)")
    check(game.ev("#g_inputBinding.activeCalls") == 0 and game.ev("#calls.updateActionEvents") == 6,
          "KEY-004 without action events or without Q: the game's update runs and nothing more happens")


@test
def q_aims_like_o_and_sets_q_held():
    game = new_game()
    game.run("v = rottne(); g_time = 1234; AssistedTreeFelling.actionEventAutoFell(v, 'ATF_AUTO_FELL', 1, nil, false)")
    check(game.table("v.alignInputs") == [1], "KEY-010 Q passes its value to the game's aim input")
    check(game.ev("v.atfFellHeld") is True and game.ev("v.atfFellLastInput") == 1234,
          "KEY-011 Q above 0 sets Q held and remembers the time")
    game.run("g_time = 1300; AssistedTreeFelling.actionEventAutoFell(v, 'ATF_AUTO_FELL', 0.5, nil, true)")
    check(game.table("v.alignInputs") == [1, 0.5] and game.ev("v.atfFellLastInput") == 1300,
          "KEY-010 KEY-011 any value above 0 is passed on and counts as input")
    game.run("g_time = 1400; AssistedTreeFelling.actionEventAutoFell(v, 'ATF_AUTO_FELL', 0, nil, false)")
    check(game.table("v.alignInputs") == [1, 0.5, 0], "KEY-010 Q let go passes 0 to the game's aim input")
    check(game.ev("v.atfFellHeld") is False, "KEY-011 Q at 0 clears Q held")
    check(game.ev("v.atfFellLastInput") == 1300, "KEY-011 a value of 0 is not remembered as input")


@test
def q_counts_as_let_go_after_300_ms():
    game = new_game(setup=SEE_HELD)
    game.run("v = rottne(); g_time = 1000; AssistedTreeFelling.actionEventAutoFell(v, 'ATF_AUTO_FELL', 1, nil, false)")
    game.run("g_time = 1300; AutomaticArmControlHarvester.onUpdate(v, 16, true, true, true)")
    check(game.ev("v.atfFellHeld") is True, "KEY-012 300 ms after the last input Q is still held")
    game.run("g_time = 1301; AutomaticArmControlHarvester.onUpdate(v, 16, true, true, true)")
    check(game.ev("v.atfFellHeld") is False and game.ev("v.atfFellLastInput") is None,
          "KEY-012 more than 300 ms without input: Q counts as let go")
    check(game.ev("heldSeen") is True, "KEY-012 after the game's own update")
    # on a client it runs too and tells the server
    game.run("c = rottne({server = false}); g_time = 5000; "
             "AssistedTreeFelling.actionEventAutoFell(c, 'ATF_AUTO_FELL', 1, nil, false); "
             "g_time = 5400; AutomaticArmControlHarvester.onUpdate(c, 16, true, true, true)")
    sent = game.ev("#serverConnection.sent")
    check(sent == 2 and game.ev("serverConnection.sent[2].held") is False and game.ev("c.atfFellLastInput") is None,
          f"KEY-012 a client lets go too and sends it on ({sent} events)")


@test
def left_shift_q_starts_centering():
    game = new_game()
    game.run("v = rottne(); g_time = 777; AssistedTreeFelling.actionEventReturn(v, 'ATF_RETURN', 1, nil, false)")
    check(game.ev("v.atfReturnActive") is True and game.ev("v.atfReturnStartTime") == 777,
          "KEY-020 Left Shift + Q starts centering the crane")
