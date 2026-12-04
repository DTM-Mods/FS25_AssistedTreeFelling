"""A small stand-in for Farming Simulator 25, enough to run the mod's real script offline.

The shipped script (scripts/AssistedTreeFelling.lua, the one file modDesc loads) is loaded unchanged into Lua 5.1
(the lupa package) on top of stubs for the engine globals it touches: the game's crane auto-aim class
(AutomaticArmControlHarvester), XML files, nodes and their positions, the terrain, ray casts, input, network
streams and the log. The mod's settings files in configs/ are read from the repository.

A Rottne built with `rottne()` goes through the mod's onLoad hook with the real settings file: the stub of the
game's own onLoad reads that file the way the game does (moving tools by node name, reference nodes, speed
scales), so the tests run on the shipped values.

Tests use `test` to register themselves, `check` to assert, and `new_game()` for a fresh game with the mod loaded.
"""
import pathlib
import re
import xml.etree.ElementTree as ET

try:
    import lupa.lua51 as lupa_lua  # lupa 2.x ships several Lua versions; the game runs 5.1
except ImportError:  # pragma: no cover - older lupa with one embedded Lua
    import lupa as lupa_lua

ROOT = pathlib.Path(__file__).resolve().parent.parent
MOD_DIR = ROOT.as_posix() + "/"
SCRIPT = "scripts/AssistedTreeFelling.lua"

# GIANTS Lua has `continue`, Lua 5.1 doesn't: the copy the tests load turns it into an empty `do end`, the way
# DTM-Mods/.github ci/fs25_mod.py does in its Lua check. The shipped file is never changed.
CONTINUE_RE = re.compile(r"(?<![\w.:'\"])continue(?![\w])")

TESTS = []


def test(fn):
    TESTS.append(fn)
    return fn


def check(condition, message):
    if not condition:
        raise AssertionError(message)


def near(a, b, tol=1e-6):
    return a is not None and b is not None and abs(a - b) <= tol


# ---------------------------------------------------------------------------------------------------------------
# XML: files read from disk (the mod's configs) or from memory (test-only files), GIANTS' path syntax
# ---------------------------------------------------------------------------------------------------------------

class Files:
    def __init__(self):
        self.vfs = {}  # path -> text, for files a test makes up

    def _root(self, path):
        if path in self.vfs:
            return ET.fromstring(self.vfs[path])
        p = pathlib.Path(path)
        if p.is_file():
            return ET.parse(p).getroot()
        return None

    def xmlExists(self, path):
        return path in self.vfs or pathlib.Path(path).is_file()

    def _node(self, path, key):
        root = self._root(path)
        if root is None:
            return None, None
        p, _, attr = key.partition("#")
        parts = p.split(".")
        if parts[0] != root.tag:
            return None, attr
        node = root
        for part in parts[1:]:
            m = re.fullmatch(r"(\w+)(?:\((\d+)\))?", part)
            name, idx = m.group(1), int(m.group(2) or 0)
            children = [c for c in node if c.tag == name]
            if idx >= len(children):
                return None, attr
            node = children[idx]
        return node, attr

    def xmlHas(self, path, key):
        node, attr = self._node(path, key)
        return node is not None and (not attr or node.get(attr) is not None)

    def xmlGet(self, path, key):
        node, attr = self._node(path, key)
        if node is None:
            return None
        return node.get(attr) if attr else node.text


# ---------------------------------------------------------------------------------------------------------------
# Network streams: a shared Python list per stream id, typed, so a reader that reads in another order fails
# ---------------------------------------------------------------------------------------------------------------

STREAMS = {}


def _writer(kind, convert=lambda v: v):
    def write(sid, value, *extra):
        STREAMS.setdefault(int(sid), []).append((kind, convert(value)))
    return write


def _reader(kind):
    def read(sid, *extra):
        items = STREAMS.get(int(sid), [])
        if not items:
            raise AssertionError(f"stream {sid}: read {kind} past the end")
        item = items.pop(0)
        if item[0] != kind:
            raise AssertionError(f"stream {sid}: read {kind} but {item} was written")
        return item[1]
    return read


STREAM_FUNCS = {
    "streamWriteBool": _writer("bool", bool), "streamReadBool": _reader("bool"),
    "streamWriteNodeId": _writer("node", int), "streamReadNodeId": _reader("node"),
    "streamWriteString": _writer("string", str), "streamReadString": _reader("string"),
}


# ---------------------------------------------------------------------------------------------------------------
# The game, as far as the script uses it
# ---------------------------------------------------------------------------------------------------------------

GAME = r"""
logs = {}
Logging = {}
function Logging.info(fmt, ...) logs[#logs + 1] = "INFO " .. string.format(fmt, ...) end
function Logging.warning(fmt, ...) logs[#logs + 1] = "WARNING " .. string.format(fmt, ...) end
function logged(text)
    for _, l in ipairs(logs) do if string.find(l, text, 1, true) then return l end end
    return nil
end

g_currentModName = "FS25_AssistedTreeFelling"
g_time = 0

function math.sign(x) if x > 0 then return 1 elseif x < 0 then return -1 end return 0 end

Utils = {getFilename = function(filename, baseDir) return baseDir .. filename end}

-- classes and events
function Class(members, baseClass)
    members = members or {}
    if baseClass ~= nil then setmetatable(members, {__index = baseClass}) end
    return {__index = members}
end
Event = {new = function(mt) return setmetatable({}, mt) end}
eventClasses = {}
function InitEventClass(cls, name) cls.eventName = name; eventClasses[#eventClasses + 1] = name end

-- network
netObjects = {}
NetworkUtil = {
    writeNodeObject = function(streamId, object) streamWriteNodeId(streamId, object.netId) end,
    readNodeObject = function(streamId) return netObjects[streamReadNodeId(streamId)] end,
}
function newConnection(isServer, isLocal)
    return {sent = {}, getIsServer = function(self) return isServer end,
        getIsLocal = function(self) return isLocal == true end,
        sendEvent = function(self, event) self.sent[#self.sent + 1] = event end}
end
serverConnection = newConnection(true)
g_client = {getServerConnection = function(self) return serverConnection end}

-- input
InputAction = {ATF_AUTO_FELL = "ATF_AUTO_FELL", ATF_RETURN = "ATF_RETURN", AUTOMATIC_ARM = "AUTOMATIC_ARM"}
GS_PRIO_VERY_HIGH = "VERY_HIGH"
GS_PRIO_NORMAL = "NORMAL"
g_inputBinding = {priority = {}, active = {}, activeCalls = {}}
function g_inputBinding:setActionEventTextPriority(id, prio) self.priority[id] = prio end
function g_inputBinding:setActionEventActive(id, active)
    self.active[id] = active
    self.activeCalls[#self.activeCalls + 1] = {id = id, active = active}
end

-- texts: the mod's own from modDesc.xml (filled in by new_game, in its `language`), a missing one as the game shows it
g_i18n = {texts = {}}
function g_i18n:getText(key) return self.texts[key] or ("Missing '" .. tostring(key) .. "'") end

-- notifications
FSBaseMission = {INGAME_NOTIFICATION_CRITICAL = "CRITICAL"}
notifications = {}
g_currentMission = {}
function g_currentMission:addIngameNotification(kind, text) notifications[#notifications + 1] = {kind = kind, text = text} end

-- nodes: world positions and axes
pos = {}
axes = {}
function getWorldTranslation(node)
    local p = pos[node]
    if p == nil then error("getWorldTranslation: unknown node " .. tostring(node)) end
    return p[1], p[2], p[3]
end
function localDirectionToWorld(node, x, y, z)
    local a = axes[node] or {X = {1, 0, 0}, Y = {0, 1, 0}, Z = {0, 0, 1}}
    return x * a.X[1] + y * a.Y[1] + z * a.Z[1], x * a.X[2] + y * a.Y[2] + z * a.Z[2], x * a.X[3] + y * a.Y[3] + z * a.Z[3]
end
-- tilt the machine `deg` degrees (its up axis leans toward world X)
function setTilt(vehicle, deg)
    local r = math.rad(deg)
    axes[vehicle.rootNode] = {X = {math.cos(r), -math.sin(r), 0}, Y = {math.sin(r), math.cos(r), 0}, Z = {0, 0, 1}}
end
existing = {}
function entityExists(id) return existing[id] == true end
MathUtil = {
    vector2Length = function(x, z) return math.sqrt(x * x + z * z) end,
    vector3Length = function(x, y, z) return math.sqrt(x * x + y * y + z * z) end,
}

-- terrain
g_terrainNode = 9000
terrainCalls = {}
function terrainHeight(x, z) return 0 end
function getTerrainHeightAtWorldPos(node, x, y, z)
    terrainCalls[#terrainCalls + 1] = {node = node, x = x, y = y, z = z}
    return terrainHeight(x, z)
end

-- ray casts: boxes = {{id =, minX =, maxX =, minZ =, maxZ =, bottom =}}, hit from below
CollisionFlag = {VEHICLE = "VEHICLE"}
boxes = {}
rays = {}
function raycastClosest(x, y, z, dx, dy, dz, length, callbackName, target, flags)
    rays[#rays + 1] = {x = x, y = y, z = z, dx = dx, dy = dy, dz = dz, length = length, callback = callbackName,
        target = target, flags = flags}
    local best, bestBox = nil, nil
    if dx == 0 and dy == 1 and dz == 0 then
        for _, b in ipairs(boxes) do
            if x >= b.minX and x <= b.maxX and z >= b.minZ and z <= b.maxZ then
                local d = b.bottom - y
                if d >= 0 and d <= length and (best == nil or d < best) then best, bestBox = d, b end
            end
        end
    end
    if best ~= nil then
        target[callbackName](target, bestBox.id, x, y + best, z, best)
    end
end

-- the game's crane auto-aim, as far as the mod uses it
AutomaticArmControlHarvester = {STATE_NONE = 0, STATE_MOVE_BACK = 1, STATE_ALIGN_X = 2, STATE_ALIGN_Z = 3,
    STATE_FINISHED = 4}
local A = AutomaticArmControlHarvester
A.NEXT_STATE = {[1] = {[1] = 2, [2] = 3, [3] = 4}, [-1] = {[3] = 2, [2] = 1, [1] = 4}}
calls = {onLoad = {}, register = {}, update = {}, updateActionEvents = {}, align = {}, calc = {}}
trace = {}
Vehicle = {xmlSchema = "vehicleSchema"}

local function toolByName(self, name) return name ~= nil and self.toolsByName[name] or nil end
local function nodeByName(self, name) return name ~= nil and self.i3dMappings[name] or nil end

function A.onLoad(self, savegame)
    local xml = self.xmlFile
    calls.onLoad[#calls.onLoad + 1] = {xml = xml, savegame = savegame, vehicle = self}
    local spec = {state = A.STATE_NONE, lastTargetTrans = {0, 0, 0}, treeDetectionNodeCutHeightSafetyOffset = 0.5,
        alignmentNodes = {}}
    self.spec_automaticArmControlHarvester = spec
    local key = "vehicle.automaticArmControlHarvester"
    if not xml:hasProperty(key) then
        return
    end
    spec.treeDetectionNode = nodeByName(self, xml:getString(key .. ".treeDetectionNode#node"))
    spec.treeDetectionNodeCutHeight = tonumber(xml:getString(key .. ".treeDetectionNode#cutHeight") or "0")
    for _, axis in ipairs({"x", "y", "z"}) do
        local k = key .. "." .. axis .. "Alignment"
        spec[axis .. "Alignment"] = {
            movingTool = toolByName(self, xml:getString(k .. "#movingToolNode")),
            referenceNode = nodeByName(self, xml:getString(k .. "#referenceNode")),
            speedScale = tonumber(xml:getString(k .. "#speedScale") or "1"),
            threshold = math.rad(1),
        }
    end
    local i = 0
    while true do
        local k = string.format("%s.alignmentNode(%d)", key, i)
        if not xml:hasProperty(k) then break end
        spec.alignmentNodes[#spec.alignmentNodes + 1] = {
            movingTool = toolByName(self, xml:getString(k .. "#movingToolNode")),
            isPrerequisite = xml:getString(k .. "#isPrerequisite") == "true",
        }
        i = i + 1
    end
end
function A.onRegisterActionEvents(self, isActiveForInput, isActiveForInputIgnoreSelection)
    local spec = self.spec_automaticArmControlHarvester
    calls.register[#calls.register + 1] = {isActiveForInput = isActiveForInput, ignoreSelection = isActiveForInputIgnoreSelection}
    spec.actionEvents = spec.actionEvents or {}
    trace[#trace + 1] = "game.onRegisterActionEvents"
end
function A.onUpdate(self, dt, isActiveForInput, isActiveForInputIgnoreSelection, isSelected)
    calls.update[#calls.update + 1] = {dt = dt, a = isActiveForInput, b = isActiveForInputIgnoreSelection, c = isSelected}
    trace[#trace + 1] = "game.onUpdate"
end
function A.updateActionEvents(self, state)
    calls.updateActionEvents[#calls.updateActionEvents + 1] = state
    trace[#trace + 1] = "game.updateActionEvents"
end
-- the game's aim step: records whether the swing joint was there, then does what the test asked (gameStep)
gameStep = nil
function A.doTreeArmAlignment(self, tx, ty, tz, direction)
    local spec = self.spec_automaticArmControlHarvester
    calls.align[#calls.align + 1] = {tx = tx, ty = ty, tz = tz, direction = direction,
        swing = spec ~= nil and spec.xAlignment ~= nil and spec.xAlignment.movingTool or nil}
    if gameStep ~= nil then gameStep(self, spec) end
end
-- the game's moving-tool function: a move toward the target, 0 once there (or what calcFn says)
calcFn = nil
function A.calculateMovingToolTargetMove(self, tool, target)
    calls.calc[#calls.calc + 1] = {tool = tool, target = target}
    if calcFn ~= nil then return calcFn(tool, target) end
    local d = target - tool.curRot[tool.rotationAxis]
    if math.abs(d) < 1e-6 then return 0 end
    return math.max(-1, math.min(1, d * 2))
end

-- XML files
XMLFile = {opened = {}}
local function newXml(name, filename, schema)
    local x = {name = name, filename = filename, schema = schema, deleted = false}
    function x:hasProperty(key) return xmlHas(self.filename, key) end
    function x:getString(key) return xmlGet(self.filename, key) end
    function x:delete() self.deleted = true end
    return x
end
function XMLFile.load(name, filename, schema)
    if not xmlExists(filename) then return nil end
    local x = newXml(name, filename, schema)
    XMLFile.opened[#XMLFile.opened + 1] = x
    return x
end

-- vehicles
nextNode, nextNetId = 100, 1
local function newNode(x, y, z)
    nextNode = nextNode + 1
    pos[nextNode] = {x or 0, y or 0, z or 0}
    return nextNode
end
newNodeAt = newNode
function newTool(kind, opts)
    opts = opts or {}
    local t = {node = newNode(0, 0, 0), externalMove = 0}
    if kind == "rot" then
        t.rotSpeed = 1
        t.rotationAxis = opts.axis or 3
        t.curRot = {0, 0, 0}
        t.startRot = opts.startRot
        t.rotMin, t.rotMax = opts.rotMin or math.rad(-80), opts.rotMax or math.rad(80)
    else
        t.transSpeed = 1
        t.translationAxis = opts.axis or 3
        t.curTrans = {0, 0, 0}
        t.startTrans = opts.startTrans
        t.transMin, t.transMax = opts.transMin or -2, opts.transMax or 2
    end
    return t
end

-- opts: file (vehicle XML path), server, client, ownBlock (the vehicle XML has its own auto-aim block),
-- noTreeNode (the vehicle has no treeAutoDetectionNode), netId
function newVehicle(opts)
    opts = opts or {}
    local v = {configFileName = opts.file, isServer = opts.server ~= false, isClient = opts.client ~= false,
        rootNode = newNode(0, 0, 0), i3dMappings = {}, toolsByName = {}, registered = {}, alignInputs = {},
        cuts = {}, turnedOn = true, parents = {}}
    v.netId = opts.netId or nextNetId
    nextNetId = math.max(nextNetId, v.netId) + 1
    netObjects[v.netId] = v
    local ownFile = "vehicle:" .. tostring(opts.file)
    v.xmlFile = {filename = ownFile, own = true, ownBlock = opts.ownBlock == true}
    function v.xmlFile:hasProperty(key)
        -- a vehicle XML with its own block: the block and its tree detection node, no alignment nodes
        if self.ownBlock then
            return key == "vehicle.automaticArmControlHarvester" or key == "vehicle.automaticArmControlHarvester.treeDetectionNode"
        end
        return false
    end
    function v.xmlFile:getString(key)
        -- a vehicle XML with its own block names the same tree detection node
        if self.ownBlock and string.find(key, "treeDetectionNode#node", 1, true) then return "treeAutoDetectionNode" end
        return nil
    end
    for _, name in ipairs({"treeAutoDetectionNode", "cutterHolderColJoint", "componentJointCutterMount",
            "treeAutoYReferenceNode", "treeAutoZReferenceNode"}) do
        v.i3dMappings[name] = newNode(0, 0, 0)
    end
    if opts.noTreeNode then v.i3dMappings.treeAutoDetectionNode = nil end
    local swing = newTool("rot", {axis = 3})
    local lift = newTool("rot", {axis = 1})
    local reach = newTool("rot", {axis = 1})
    local head = newTool("rot", {axis = 2})
    local tele = newTool("trans", {axis = 3, startTrans = 0})
    v.toolsByName = {craneYRotDummy = swing, heightControlArmDummy = lift, mainArmDummy = reach,
        cutterRotJoint = head, componentJointCutterMountActor1 = head, translateArmDummy = tele}
    v.tools = {swing = swing, lift = lift, reach = reach, head = head, tele = tele}
    function v:addPoweredActionEvent(tbl, action, target, callback, triggerUp, triggerDown, triggerAlways, startActive, callbackState)
        return self:addEvent("powered", tbl, action, target, callback, triggerUp, triggerDown, triggerAlways, startActive, callbackState)
    end
    function v:addActionEvent(tbl, action, target, callback, triggerUp, triggerDown, triggerAlways, startActive, callbackState)
        return self:addEvent("plain", tbl, action, target, callback, triggerUp, triggerDown, triggerAlways, startActive, callbackState)
    end
    function v:addEvent(kind, tbl, action, target, callback, triggerUp, triggerDown, triggerAlways, startActive, callbackState)
        local id = "id_" .. action
        tbl[action] = {actionEventId = id}
        self.registered[action] = {kind = kind, target = target, callback = callback, triggerUp = triggerUp,
            triggerDown = triggerDown, triggerAlways = triggerAlways, startActive = startActive,
            callbackState = callbackState, id = id}
        trace[#trace + 1] = "mod.add " .. action
        return true, id
    end
    function v:setTreeArmAlignmentInput(value) self.alignInputs[#self.alignInputs + 1] = value end
    function v:cutTree(length) self.cuts[#self.cuts + 1] = length end
    function v:getIsTurnedOn() return self.turnedOn end
    function v:getParentComponent(node) return self.parents[node] or 0 end
    return v
end

-- a Rottne with the mod loaded through onLoad, ready to aim: wood harvester, head part, cut node
function rottne(opts)
    opts = opts or {}
    opts.file = opts.file or "C:/mods/FS25_Rottne_Pack/xml/h21D_706.xml"
    local v = newVehicle(opts)
    AutomaticArmControlHarvester.onLoad(v, opts.savegame)
    local head = newNode(0, 0, 0)
    v.headPart = head
    v.spec_woodHarvester = {cutNode = newNode(0, 0, 0), hasAttachedSplitShape = false, cutTimer = -1}
    v.parents[v.spec_woodHarvester.cutNode] = head
    return v
end

-- the tree the head is at: a split shape at (x, z) that exists
nextShape = 5000
function headAtTree(v, x, z)
    nextShape = nextShape + 1
    pos[nextShape] = {x, 0, z}
    existing[nextShape] = true
    v.spec_woodHarvester.curSplitShape = nextShape
    return nextShape
end

function update(v, dt)
    g_time = g_time + (dt or 16)
    AutomaticArmControlHarvester.onUpdate(v, dt or 16, true, true, true)
end
"""


class Game:
    """One machine (server, client or both) with the mod loaded."""

    def __init__(self, lua, files):
        self.lua = lua
        self.files = files
        self.g = lua.globals()
        self.atf = self.g.AssistedTreeFelling

    def run(self, code):
        return self.lua.execute(code)

    def ev(self, expr):
        return self.lua.eval(expr)

    def logs(self):
        return list(self.ev("logs").values())

    def logged(self, text):
        return self.g.logged(text)

    def table(self, expr):
        """A Lua array as a Python list."""
        t = self.ev(expr)
        return [t[i] for i in range(1, len(t) + 1)] if t is not None else None


def load_script(lua, rel, root=ROOT):
    src = (root / rel).read_text(encoding="utf-8")
    src = CONTINUE_RE.sub("do end", src)
    run = lua.eval("function(src, name) local fn, err = loadstring(src, name) if fn == nil then error(err, 0) end fn() end")
    run(src, "@" + rel)


def mod_texts(language="en"):
    """The mod's texts from modDesc.xml in one language: name -> text."""
    root = ET.parse(ROOT / "modDesc.xml").getroot()
    return {t.get("name"): (t.findtext(language) or "").strip() for t in root.find("l10n")}


def new_game(setup=None, files=None, language="en"):
    """A fresh game with the mod loaded, its texts in `language`. `setup` is Lua run after the stubs and before
    the mod's script."""
    files = files if files is not None else Files()
    STREAMS.clear()
    lua = lupa_lua.LuaRuntime(unpack_returned_tuples=True)
    g = lua.globals()
    g.xmlExists = files.xmlExists
    g.xmlHas = files.xmlHas
    g.xmlGet = files.xmlGet
    for name, fn in STREAM_FUNCS.items():
        g[name] = fn
    lua.execute(GAME)
    texts = lua.eval("g_i18n.texts")
    for key, value in mod_texts(language).items():
        texts[key] = value
    g.g_currentModDirectory = MOD_DIR
    if setup:
        lua.execute(setup)
    load_script(lua, SCRIPT)
    return Game(lua, files)
