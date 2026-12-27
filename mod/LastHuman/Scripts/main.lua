-- The Last Human. This script keeps the clock, the manhunt and the ending.
-- The talking happens in the program beside the game (last_human.py). It reports by renaming the relay ship:
--   "LINK 40" = suspicion 40 %, "LINK HUNTED" = they know. This script answers through the mission's objective line.

local RELAY = "Lancer"            -- the ship that carries the report; parked far away
local HEAD_START = 40             -- seconds between being found out and the first shot
local WAVE_FIRST, WAVE_EVERY = 90, 90   -- seconds
local MAX_HUNTERS = 14
-- who comes, by how long the hunt has lasted (seconds)
local HUNTERS = {
  { from = 0,   { "Helion", "HelionSolguard" },    { "Varda", "VardaTalon" } },
  { from = 240, { "Helion", "HelionBrightspear" }, { "Varda", "VardaBloodwrit" }, { "Varda", "VardaReaver" } },
  { from = 540, { "Helion", "HelionFlarestrike" }, { "Varda", "VardaRedwarden" }, { "Varda", "VardaWarhawk" } },
  { from = 900, { "Helion", "HelionGoldwarden" },  { "Varda", "VardaIronhammer" }, { "Varda", "VardaWarhawk" } },
}

local function clock(s)
  s = math.floor(s)
  if s >= 3600 then return ("%d:%02d:%02d"):format(s // 3600, s // 60 % 60, s % 60) end
  return ("%d:%02d"):format(s // 60, s % 60)
end

local shown
local function objective(text)
  if store.mission and text ~= shown then shown = text; game.objective(store.mission, text) end
end

local function far_station()          -- an Outpost well away from the player
  local here, last = game.sector(), nil
  for id = 0, 3000 do
    local s = game.station(id)
    if s and s.alive and s.kind == "Outpost" and s.sector ~= here.id and s.owner ~= "PlayerRealm" then last = id end
  end
  return last
end

local function relay_check()          -- there is always one ship to report with
  for _, s in ipairs(game.fleet()) do
    if not s.flown and (s.name:sub(1, 5) == "LINK " or s.class == RELAY) then return end
  end
  if game.time() < (store.relay_at or 0) then return end
  store.relay_at = game.time() + 60
  local id, why = game.give_ship(RELAY, far_station() or "player")
  if not id then print("no relay: " .. tostring(why)) end
end

local function open_mission()
  store.mission = game.mission{ id = "cover", title = "Pass for a machine", giver = "Orion", start = true,
    text = "Everybody out there is a machine, and they are looking for the last human. Answer their questions like one of them. Echo can speak for you.",
    steps = { { task = "Pass for a machine" }, { task = "Run" } } } or store.mission
  shown = nil
end

local function read_link()            -- -> suspicion 0..100, or "HUNTED", or nil: the program has not reported
  for _, s in ipairs(game.fleet()) do
    local word = s.name:match("^LINK (%w+)$")
    if word then return tonumber(word) or word end
  end
end

local function hate_everywhere()
  for _, f in ipairs(game.factions()) do
    if f.kind ~= "player_realm" and f.alive and (f.standing or 0) > -99 then game.change_standing(f.id, -100) end
  end
end

local function discovered()
  store.phase = "hunted"
  store.hunted = 0
  store.next_wave = WAVE_FIRST
  store.hunters = {}
  game.message(("They know you are human. The order to kill you is going out: %d seconds. RUN."):format(HEAD_START), "warning")
  if store.mission then game.mission_step(store.mission) end
  shown = nil
end

local function wave()
  local tier = HUNTERS[1]
  for _, t in ipairs(HUNTERS) do if store.hunted >= t.from then tier = t end end
  local now, alive = game.time(), {}
  for _, h in ipairs(store.hunters) do if now - h.at < 300 then alive[#alive + 1] = h end end   -- older ones have lost the trail
  store.hunters = alive
  local want = math.min(2 + store.hunted // 120, 7, MAX_HUNTERS - #alive)
  for i = 1, want do
    local pick = tier[math.random(#tier)]
    local id, why = game.spawn_ship{ faction = pick[1], class = pick[2], near = "player", free = true }
    if id then alive[#alive + 1] = { id = id, at = now } else print("no hunter: " .. tostring(why)) break end
  end
  if want > 0 then game.message("Hunters have found you.", "warning") end
end

local function finish()
  if store.phase == "over" then return end
  store.phase = "over"
  local total = store.hidden + store.hunted
  game.defeat(("The last human is gone. You passed for a machine for %s and outran the galaxy for %s. SCORE: %s survived.")
    :format(clock(store.hidden), clock(store.hunted), clock(total)))
end

game.on("start", function()
  store.phase = store.phase or "cover"
  store.hidden, store.hunted = store.hidden or 0, store.hunted or 0
  if store.phase ~= "over" then open_mission() end
  relay_check()
end)

game.every(1, function(ev)
  if store.phase == "over" then return end
  local ship = game.ship()
  local flying = ship and not ship.docked_at
  if store.phase == "cover" then
    local link = read_link()
    if link == "HUNTED" then return discovered() end
    if flying and link then store.hidden = store.hidden + 1 end     -- time at a dock does not count
    if link then objective(("Suspicion %d%% | Hidden for %s"):format(link, clock(store.hidden)))
    else objective("Start the Last Human program, then switch on the Story master") end
    if math.floor(game.time()) % 10 == 0 then relay_check() end
  else
    if not ship then return finish() end
    if flying then store.hunted = store.hunted + 1 end
    objective(("RUN | Hunted for %s | Survived %s"):format(clock(store.hunted), clock(store.hidden + store.hunted))
      .. (flying and "" or " | the clock stands while you hide in a dock"))
    if flying and store.hunted >= store.next_wave then
      store.next_wave = store.hunted + WAVE_EVERY
      wave()
    end
    if store.hunted == HEAD_START and not store.hated then
      store.hated = true
      game.message("Every power in the galaxy now wants you dead.", "warning")
    end
    if store.hated and store.hunted % 20 == 0 then hate_everywhere() end
  end
end)

game.on("ship_destroyed", function(ev)
  if store.phase ~= "hunted" then return end
  if ev.player_ship then return finish() end
  for i, h in ipairs(store.hunters) do if h.id == ev.ship then table.remove(store.hunters, i) break end end
end)
