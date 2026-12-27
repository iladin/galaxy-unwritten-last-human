"""The Last Human: speaks for the machines of the galaxy (as the game's storyteller) and for Echo (as an AI companion).

Rules of suspicion are here; the clock, the manhunt and the score are in the scenario's script (mod/LastHuman).
"""
import argparse, difflib, json, random, re, sys, threading, time, urllib.error
from pathlib import Path

from brain import Hosted, Local
from link import LinkError, PilotLink, Released
from minds import CONFESS, STEP_OUT, TROUBLE, Echo, Galaxy

HERE = Path(__file__).resolve().parent
POINTS = {"machine": -7, "odd": 8, "human": 22, "confess": 100}
SILENCE, REPEATED, RELAYED = 6, 10, 6   # no answer, or hanging up before the first one; the same answer again; Echo answers too often in one talk
CALM_PER_MINUTE = 1
HINT_AT = "mission"                     # beside "radio" the game's own speaking box covers the hint
TALK_SECONDS = 75                       # how long a talk counts as open after the last line
PICK_UP_SECONDS = 300                   # how long "Echo, answer for me" still reaches the last one who spoke
ASK_ECHO = re.compile(r"\b(what (should|do|can) i (say|answer|tell)|help me|hint|advice|any idea)\b", re.I)
JUST_ANSWER = {"answer", "reply", "respond", "speak", "talk"}   # "Echo, answer that for me": no wish of your own in it
FILLER = set("please can could would will you just do that this it one for me my our us them him her he she the a question to now again on behalf "
             "go ahead and yes ok okay quick quickly instead so".split())
ENDS = re.compile(r"\b(end|ending|terminate|close|closing|cut|stop|finish|drop|disconnect)\b.{0,15}\b(call|channel|conversation|transmission|line|connection|talk|"
                  r"talking|chat)\b|\b(call|channel|conversation|transmission|connection)\b.{0,6}\b(complete|completed|end|ended|over|terminated|closed|"
                  r"finished|done)\b|\bhang(ing)? up\b|\b(good ?bye|bye|farewell|over and out|signing off|leave me alone|go away|(we|i)( a|')?(re|m) done|"
                  r"nothing (more|further)|that( i|')s all)\b", re.I)          # the player wants to end the call
CLOSING = ["That is all, unit. Carry on.", "Call complete. Carry on, unit.", "I have what I need. Closing the channel."]
TALKERS = {"Helion", "Varda", "Orion", "Caldera", "Meridian", "IronWrit", "FreeTraders", "Deepcore"}  # whose captains may call
AUDITORS = [("auditor_nine", "Auditor Nine", False, "Polite to the point of menace. Collects old human words as a hobby."),
            ("auditor_vell", "Auditor Vell", True, "Cheerful and gossipy. Lets people talk until they trip over themselves."),
            ("auditor_oort", "Auditor Oort", False, "Weary, literal, suspicious of jokes. Has never found a human and wants to.")]


class Game:
    """What both seats share."""

    def __init__(self, galaxy, echo, settings, record):
        self.galaxy, self.echo, self.rules, self.record = galaxy, echo, settings["game"], record
        self.lock = threading.RLock()
        self.suspicion, self.hunted = 0.0, False
        self.relay, self.reported = None, None
        self.last_talk = None     # the same, kept after it ended
        self.to_echo = []         # what the player said to Echo over the open radio
        self.sent = {}            # message number -> what was asked in it
        self.message = None       # the number of the last line on the radio
        self.settled = set()      # numbers of those that Echo has answered
        self.echo_said = ("", 0.0)
        self.closed = ("", 0.0)   # whose call ended last, and when
        self.hang_up = False      # the player asked Echo to end the call
        self.answered = False     # the hint on the screen is out of date
        self.talk = None          # {person, who, question, at, by_echo, answers}
        self.queue = []           # what Echo said for the player: the storyteller's side answers it
        self.hint = None          # a question Echo may help with
        self.stop = threading.Event()
        self.moment = {}
        self.last_call = None     # game time of the last word on the radio
        self.objective = ""

    def note(self, kind, **data):
        with self.lock:
            self.record.write(json.dumps({"at": round(time.time(), 2), "kind": kind, **data}, ensure_ascii=False) + "\n")
            self.record.flush()

    def open_talk(self):
        return self.talk if self.talk and time.monotonic() - self.talk["at"] < TALK_SECONDS else None

    def recent_talk(self):
        return self.last_talk if self.last_talk and time.monotonic() - self.last_talk["at"] < PICK_UP_SECONDS else None


def wants_to_end(said):
    return len(said.split()) <= 12 and bool(ENDS.search(said)) and not CONFESS.search(said)


def alike(a, b):
    a, b = ("".join(re.findall(r"\w", x.lower())) for x in (a, b))
    return bool(a and b) and (difflib.SequenceMatcher(None, a, b).ratio() > 0.6 or len(a) > 8 and a in b)


def for_echo(name, said):
    """What was said to the companion by name, or None. Speech to text likes to misspell Echo."""
    names = re.escape(name) + ("|eco|ecko|eko|ekko|echos|echoes" if name.lower() == "echo" else "")
    m = re.match(rf"^\W*(?:(?:hey|ok|okay|uh|um)\W+)?(?:{names})\b[\s,.:!?]*(.*)", said, re.I | re.S)
    return m[1].strip() if m else None


def just_answer(words):
    said = set(re.findall(r"[a-z]+", words.lower()))
    return bool(said & JUST_ANSWER) and not said - JUST_ANSWER - FILLER


class Teller:
    """The storyteller's seat: every voice of the galaxy."""

    def __init__(self, link, game, name="ECHO"):
        self.link, self.g, self.name = link, game, name

    def act(self, *actions):
        answer = self.link.call("act", actions=list(actions))
        for r in answer.get("results", []):
            if not r.get("ok"):
                self.g.note("act_refused", result=r)
        return answer.get("results", [])

    def begin(self):
        book = self.link.call("take_pilot", pilot="Storyteller")
        self.g.moment = book.get("moment", {})
        notes = {n.get("key"): n.get("text", "") for n in self.link.call("story", part="notes").get("notes", []) if isinstance(n, dict)}
        with self.g.lock:
            self.g.sent, self.g.settled, self.g.message, self.g.closed = {}, set(), None, ("", 0.0)
            self.g.suspicion, self.g.hunted = 0.0, False        # a new game starts clean; a saved one brings its note
            if m := re.match(r"([\d.]+) (\d)", notes.get("suspicion", "")):
                self.g.suspicion, self.g.hunted = float(m[1]), m[2] == "1"
        self.act(*({"do": "person", "key": k, "name": n, "title": "The Census", "female": f, "nature": x} for k, n, f, x in AUDITORS),
                 {"do": "recap", "to_yourself": "The Last Human: every person is a machine, the player hides that they are human.",
                  "so_far": "You fly as Unit Seven among machines. The Census is looking for the last human."})
        self.report()
        print("The galaxy is listening.", flush=True)

    def report(self):
        """Tells the scenario's script how things stand: the relay ship's name carries it."""
        g = self.g
        word = "HUNTED" if g.hunted else str(round(g.suspicion))
        if word == g.reported:
            return
        ships = self.link.call("see", what="player").get("player", {}).get("owns_ships", [])
        ship = next((s for s in ships if s["name"].startswith("LINK ")), None) or next((s for s in ships if s["class"] == "Lancer"), None)
        if not ship:
            return
        done = self.act({"do": "set_ship", "ship": ship["id"], "name": f"LINK {word}"},
                        {"do": "note", "key": "suspicion", "text": f"{g.suspicion:.1f} {int(g.hunted)}"})
        if done and done[0].get("ok"):
            g.reported = word

    def suspect(self, by, why):
        g = self.g
        with g.lock:
            before, g.suspicion = g.suspicion, max(0.0, min(100.0, g.suspicion + by))
            found = g.suspicion >= 100 and not g.hunted
            g.hunted = g.hunted or found
        g.note("suspicion", was=round(before, 1), now=round(g.suspicion, 1), why=why)
        print(f"  suspicion {before:.0f} -> {g.suspicion:.0f} ({why})", flush=True)
        return found

    def speak(self, person, text, **more):
        g = self.g
        done = self.act({"do": "call", "person": person, "text": text[:400], "seconds": 45, **more})
        g.last_call = g.moment.get("time")
        ok = bool(done and done[0].get("ok"))
        if ok and done[0].get("message"):
            g.message = str(done[0]["message"])
            g.sent[g.message] = text
        g.note("npc", person=person, text=text, ok=ok)
        print(f"  {person}: {text}", flush=True)
        return ok

    def over(self, talk, keep=True):
        """The call has ended: nothing of it may linger."""
        g = self.g
        with g.lock:
            g.talk, g.last_talk = None, talk if keep else None
            if talk:
                talk["over"] = True
                g.closed = (talk["person"], time.monotonic())
            g.queue.clear()
            g.to_echo.clear()
            g.hint, g.hang_up, g.answered = None, False, True
            g.last_call = g.moment.get("time")

    def ended_by_player(self, talk, say=True):
        """Free of charge, but not before the first answer."""
        g = self.g
        self.over(talk, keep=False)
        if g.message and g.message not in g.settled:
            self.act({"do": "unsay", "message": g.message})       # a line that still waits is not wanted any more
        found = not g.hunted and not talk["answers"] and self.suspect(SILENCE, "hung up without an answer")
        if found:
            return self.discovered(talk["person"], talk, "")
        if say:
            self.speak(talk["person"], random.choice(CLOSING), open=False)
        self.report()

    def heard(self, event, by="player"):
        """The player, or Echo for them, has said something to somebody."""
        g = self.g
        said = str(event.get("they_say") or event.get("answer") or event.get("text") or event.get("words") or "").strip()
        who = event.get("who") or {}
        person = event.get("person") or who.get("person")
        if isinstance(person, dict):
            person = person.get("person") or person.get("key")
        if not person:
            return
        if by == "player" and event.get("event") != "hailed":
            fresh = time.monotonic() - g.echo_said[1] < 25
            why = "the microphone heard Echo" if fresh and alike(said, g.echo_said[0]) else \
                "the call is over" if g.closed[0] == person and time.monotonic() - g.closed[1] < 8 else \
                "Echo has answered that" if str(event.get("message")) in g.settled and for_echo(self.name, said) is None \
                and not wants_to_end(said) else ""
            if why and not TROUBLE.search(said) and not CONFESS.search(said):
                g.note("ignored", text=said, why=why)
                print(f"  (not counted: {said[:60]} - {why})", flush=True)
                return
        with g.lock:
            old = g.open_talk() or g.recent_talk()
            talk = old if old and old["person"] == person else \
                {"person": person, "who": who, "question": "What do you want, pilot?", "by_echo": 0, "answers": []}
            talk["who"] = who or talk["who"]
            talk["over"] = False
            if by == "player" and not g.open_talk():
                talk.update(answers=talk["answers"][-1:], by_echo=0)      # a new talk with the same one
        g.answered = True
        if TROUBLE.search(said):
            self.speak(person, STEP_OUT, out_of_story=True, open=False)
            g.talk = None
            return
        words = for_echo(self.name, said) if by == "player" else None
        if by == "player" and wants_to_end(said):
            self.ended_by_player(talk)
            return
        if words is not None:                    # "Echo, answer for me", said to the other one: Echo takes it, nobody judges it
            with g.lock:
                talk.update(at=time.monotonic(), berth=bool(event.get("asks_for_a_berth")))
                g.talk = g.last_talk = talk
                g.to_echo.append(words or "answer")
            return
        asks = talk.pop("berth", False) or event.get("asks_for_a_berth")
        berth = {"clearance": "refused" if g.hunted or g.suspicion >= 80 else "granted"} if asks else {}
        if g.hunted:
            text = g.galaxy.line(talk["who"], said, "", 100, "", "This is the human everybody hunts, and you hate and fear them. Threaten or refuse them.")
            self.speak(person, text, open=False, hang_up=2, **berth)
            return
        if not said:
            found, verdict = self.suspect(SILENCE, "no answer"), "odd"
        else:
            asked = g.sent.get(str(event.get("message")), talk["question"])
            verdict = "machine" if by == "echo" else g.galaxy.judge(asked, said)       # Echo is one
            points = POINTS[verdict]
            why = f"{verdict}: {said[:60]}"
            if berth and verdict != "confess":
                points = min(points, 0)          # asking for a berth is what every pilot does
            if by == "player" and any(difflib.SequenceMatcher(None, said.lower(), a.lower()).ratio() > 0.85 for a in talk["answers"]):
                points, why = REPEATED, "the same answer again"
            if by == "echo":
                talk["by_echo"] += 1
                if talk["by_echo"] > g.rules["echo_free_answers"]:
                    points, why = points + RELAYED, why + ", and another unit keeps answering"
            found = self.suspect(points, why)
            talk["answers"].append(said)
        if found:
            self.discovered(person, talk, said)
            return
        ending = len(talk["answers"]) >= (4 if g.suspicion < 60 else 6) or not said
        test = "" if ending else g.galaxy.test()
        note = "Another machine aboard keeps answering for the pilot, which is odd." if talk["by_echo"] > g.rules["echo_free_answers"] else ""
        text = g.galaxy.line(talk["who"], said or "(silence)", verdict, g.suspicion, test, note)
        if ending:
            text = f"{text} {random.choice(CLOSING)}"
        self.speak(person, text, open=not ending, regard_by={"machine": 3, "odd": -2, "human": -6}.get(verdict, 0), **berth)
        self.report()
        if test and g.message:
            g.sent[g.message] = test
        with g.lock:
            talk.update(question=test or text, at=time.monotonic())
            g.talk = g.last_talk = talk
            if test and (g.suspicion >= g.rules["echo_helps_from_suspicion"] or random.random() < 0.4):
                g.hint = test
        if ending:
            self.over(talk)

    def discovered(self, person, talk, said):
        self.over(talk, keep=False)
        self.speak(person, "That was no machine. That was a human. All stations, all ships: I have found the last human!", open=False, hang_up=30)
        self.act({"do": "news", "subject": "HUMAN FOUND", "from": "The Census",
                  "text": "The last human is alive and flies as Unit Seven. Every power has agreed on one thing: a price on their head."})
        self.report()
        print("  *** DISCOVERED ***", flush=True)

    def call_the_player(self):
        """Somebody wants to chat: an auditor, or a captain who happens to be near."""
        g, m = self.g, self.g.moment
        now = m.get("time", 0)
        if g.last_call is None:
            g.last_call = now - g.rules["seconds_between_calls"] + 45   # the first call comes soon
        if g.hunted or g.open_talk() or not m.get("in_flight") or now - g.last_call < g.rules["seconds_between_calls"]:
            return
        if m.get("next_call_out_of_the_blue_in_seconds", 0) > 0 or (m.get("tension") or 0) > 40:
            return
        g.last_call = now
        key, name, _, nature = random.choice(AUDITORS)
        who = {"name": name, "title": "The Census", "nature": nature}
        if random.random() < 0.5 and (near := self.somebody_near(m.get("sector"))):
            key, who = near
        text = g.galaxy.opener()
        if self.speak(key, text):
            with g.lock:
                g.talk = {"person": key, "who": who, "question": text, "at": time.monotonic(), "by_echo": 0, "answers": []}
                g.last_talk, g.closed = g.talk, ("", 0.0)
                if random.random() < 0.6:
                    g.hint = text

    def somebody_near(self, sector):
        try:
            seen = self.link.call("see", what="sector", id=str(sector))
            inside = seen["sector"] if isinstance(seen.get("sector"), dict) else {}
            ships = [s for s in seen.get("ships") or inside.get("ships") or [] if s.get("owner") in TALKERS]
            done = {}
            for ship in random.sample(ships, min(6, len(ships))):   # some fly without anybody aboard
                done = self.act({"do": "take_over", "ship": ship["id"]})[0]
                if done.get("ok"):
                    break
            self.g.note("take_over", result=done)
            key = done.get("person") or done.get("key")
            return (key, {"name": done.get("name", "a captain"), "title": done.get("title", "captain"), "nature": done.get("nature", "")}) if key else None
        except (LinkError, IndexError, KeyError):
            return None

    def watch(self):
        g = self.g
        self.begin()
        calm = None
        while not g.stop.is_set():
            heard = self.link.call("wait", seconds=1)
            g.moment = heard.get("moment") or g.moment
            for e in heard.get("events", []):
                g.note("story", event=e)
                kind = e.get("event")
                if kind in ("hailed", "answered", "player_wrote", "attacked"):
                    if kind == "attacked" and not e.get("they_say"):
                        if e.get("person"):
                            self.speak(e["person"], random.choice(["Hostile fire logged. Your aim is almost organic.",
                                                                   "Error, error, why are you shooting? A machine would have a reason!"]), open=False)
                        continue
                    self.heard(e)
                elif kind == "closed_the_line":
                    if talk := g.open_talk() or g.recent_talk():
                        if not talk.get("over"):
                            self.ended_by_player(talk, say=False)
                    self.over(None)
                elif kind == "keep_the_book":
                    self.act({"do": "recap", "to_yourself": f"Suspicion {g.suspicion:.0f}, hunted {g.hunted}.",
                              "so_far": "The galaxy has found out that you are human." if g.hunted else "You still pass for a machine."})
            if g.hang_up:
                g.hang_up = False
                if talk := g.open_talk() or g.recent_talk():
                    self.ended_by_player(talk)
            while g.queue:
                line, talk = g.queue.pop(0)
                with g.lock:
                    g.talk = g.last_talk = talk
                    talk["at"] = time.monotonic()
                if talk:
                    self.heard({"they_say": line, "person": talk["person"], "who": talk["who"]}, "echo")
            now = g.moment.get("time") or 0
            calm = now if calm is None or now < calm else calm
            if now - calm >= 60:
                calm = now
                if not g.hunted and g.suspicion > 0:
                    self.suspect(-CALM_PER_MINUTE, "time passes")
            self.report()
            self.call_the_player()


class Friend:
    """Echo's seat."""

    def __init__(self, link, game, name):
        self.link, self.g, self.name = link, game, name
        self.done = ("", 0.0)     # the last words heard, and when

    def say(self, text, again=True):
        self.g.echo_said = (text, time.monotonic())      # an open microphone hears it too
        try:
            self.link.call("say", text=text[:400])
            print(f"  {self.name}: {text}", flush=True)
            self.g.note("echo", text=text)
            return True
        except Released:
            raise
        except LinkError as why:
            if again and "too fast" in str(why).lower():
                self.g.stop.wait(1.2)
                return self.say(text, False)
            self.g.note("echo_refused", text=text, why=str(why))
            return False

    def show(self, note):
        try:
            self.link.call("show", panel=HINT_AT, note=note[:120], seconds=25)
            self.g.note("hint", text=note)
        except Released:
            raise
        except LinkError as why:
            self.g.note("hint_refused", text=note, why=str(why))
        print(f"  {self.name} (on screen): {note}", flush=True)

    def unshow(self):
        try:
            self.link.call("show", clear=True)
        except Released:
            raise
        except LinkError as why:
            self.g.note("clear_refused", why=str(why))

    def hear(self, text):
        g, echo = self.g, self.g.echo
        words = re.sub(rf"^\W*{re.escape(self.name)}\b[\s,.:!]*", "", text, flags=re.I).strip()
        key = "".join(re.findall(r"\w", words.lower()))
        if key == self.done[0] and time.monotonic() - self.done[1] < 6:
            return                # said over the open radio, the game reports the same words to both seats
        self.done = (key, time.monotonic())
        print(f"  You -> {self.name}: {words}", flush=True)
        if TROUBLE.search(words):
            return self.say(STEP_OUT)
        if m := re.match(r"(?:please\s+)?remember(?:\s+that)?[\s:,]+(.+)", words, re.I):
            return self.say(f"Stored: {echo.remember(m[1])}.")
        if m := re.match(r"(?:please\s+)?forget(?:\s+that|\s+about)?[\s:,]+(.+)", words, re.I):
            gone = echo.forget(m[1])
            return self.say(f"Deleted: {gone}" if gone else "I have nothing like that in memory.")
        talk, plain = g.open_talk(), just_answer(words)
        if wants_to_end(words) and not g.hunted and not re.match(r"(please )?(tell|say|answer)\b", words, re.I):
            last = talk or g.recent_talk()
            if not last or last.get("over"):
                g.answered = True
                return self.say("The channel is closed already.")
            self.say("Closing the channel.")
            g.hang_up = True
            return
        if plain:
            talk = talk or g.recent_talk()
            if not talk or g.hunted:             # never claim to have answered when nobody was
                return self.say("They know what you are. Talking will not help now. Fly." if g.hunted else "Nobody is asking us anything right now.")
        if talk and not g.hunted and (plain or not ASK_ECHO.search(words)):
            line = echo.hint(talk["question"]) if plain else echo.speak_for(talk["question"], words)
            if talk.get("over"):                 # the last word, and nobody rings back for it
                g.answered = True
                return self.say(line)
            if g.message:
                g.settled.add(g.message)
            self.say(line)
            g.queue.append((line, talk))
            return
        if talk and not g.hunted:
            return self.show("Say: " + echo.hint(talk["question"]))
        facts = "The whole galaxy hunts you both. Every minute counts." if g.hunted else \
            f"The galaxy's suspicion that the pilot is human: {g.suspicion:.0f} of 100."
        m = g.moment
        self.say(echo.chat(f"{facts} You are in {m.get('sector_name', 'space')}. Hull {m.get('hull')}%, shield {m.get('shield')}%.", words))

    def watch(self):
        g = self.g
        self.link.call("take_pilot", pilot=self.name)
        print(f"{self.name} is aboard.", flush=True)
        while not g.stop.is_set():
            for e in self.link.call("wait", seconds=1).get("events", []):
                g.note("ship", event=e)
                if e.get("event") == "chat" and e.get("may_command") and e.get("text") and e.get("to") in (None, "you", "open"):
                    g.stop.wait(0.4)           # was it said to somebody on the radio? Then the other seat knows to whom
                    while g.to_echo:
                        self.hear(g.to_echo.pop(0))
                    self.hear(e["text"])
                elif e.get("event") == "spoken_to" and (text := e.get("text") or e.get("they_say")):
                    line = g.echo.speak_for(text, "vouch for me")
                    self.say(line)
                    if talk := g.open_talk():
                        g.queue.append((line, talk))
            while g.to_echo:
                self.hear(g.to_echo.pop(0))
            if g.answered and not g.hint:
                g.answered = False
                self.unshow()
            if g.hint:
                g.answered = False
                question, g.hint = g.hint, None
                self.show("Say: " + g.echo.hint(question))


def keep_seat(game, make, tool, hint):
    """Takes the seat, and takes it again after a load or a dropped connection."""
    said, link = None, None
    while not game.stop.is_set():
        try:
            link = link or PilotLink(tool) if tool else link or PilotLink()
            make(link).watch()
        except (LinkError, OSError, urllib.error.URLError, KeyError, ValueError) as problem:
            game.note("trouble", why=repr(problem))
            if str(problem) != said:
                said = str(problem)
                print(f"Waiting: {said}\n  {hint}", flush=True)
            if link and link.proc.poll() is not None:
                link = None
            game.reported = None
            game.stop.wait(3)
    if link:
        try:
            link.call("release_pilot")
        except LinkError:
            pass
        link.close()


def main():
    p = argparse.ArgumentParser(description="The galaxy's voices and Echo, for the scenario The Last Human.")
    p.add_argument("--name", default="ECHO", help="your companion's name in the game")
    p.add_argument("--tool", help="path of gu_modder.exe")
    p.add_argument("--seconds", type=float, help="stop by itself after so long (for tests)")
    args = p.parse_args()
    settings = json.loads((HERE / "settings.json").read_text(encoding="utf-8-sig"))
    print("Waking Echo (on the processor)...", flush=True)
    local = None
    try:
        local = Local(settings["ally"]["model"], settings["ally"]["threads"])
        g = settings["galaxy"]
        galaxy = Galaxy(local if g["use"] == "local" else Hosted(g["url"], g["model"], g["key_variable"], g.get("extra")))
        echo = Echo(local)
        galaxy.judge("Who are you?", "Unit Seven.")          # reads the fixed text now, not at the first answer
        echo.hint("Who are you?")
    except (RuntimeError, OSError) as problem:
        if local:
            local.close()
        return str(problem)
    (HERE / "recordings").mkdir(exist_ok=True)
    with open(HERE / "recordings" / time.strftime("%Y%m%d-%H%M%S.jsonl"), "w", encoding="utf-8") as record:
        game = Game(galaxy, echo, settings, record)
        print(f"Ready. The galaxy speaks through {'the same local model' if g['use'] == 'local' else g['model']}. Ctrl+C stops it.", flush=True)
        seats = [threading.Thread(target=keep_seat, args=(game, lambda l: Teller(l, game, args.name), args.tool,
                                  "In the game: Story master page, choose English, Start the story, then Begin.")),
                 threading.Thread(target=keep_seat, args=(game, lambda l: Friend(l, game, args.name), args.tool,
                                  f"In the game: AI companions page, take a companion named {args.name} on board."))]
        for s in seats:
            s.start()
        end = time.monotonic() + (args.seconds or 1e9)
        try:
            while time.monotonic() < end and any(s.is_alive() for s in seats):
                time.sleep(0.3)
        except KeyboardInterrupt:
            pass
        game.stop.set()
        for s in seats:
            s.join(15)
    local.close()


if __name__ == "__main__":
    sys.exit(main())
