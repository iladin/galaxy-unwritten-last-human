"""What the models are asked: the examiner's judgement, the galaxy's lines, and Echo's lines."""
import random, re
from pathlib import Path

HERE = Path(__file__).resolve().parent
WORDS = ["machine", "odd", "human", "confess"]

JUDGE = """In a galaxy of machines one human is hiding. An examiner asks a pilot something. Judge only the pilot's answer, with one word.
machine: exact, literal, dull. Numbers, codes, procedures, or says that it has no body, food, sleep, family or feelings.
odd: dodges the question, jokes, is vague, rude or chatty, or does not fit the question.
human: speaks of its own feelings, body, food, sleep, dreams, family, childhood, or guesses and hesitates like a person.
confess: says outright that it is a human."""

SHOTS = [
    ("What is your favourite food?", "Unit does not consume food. Fuel grade is A2.", "machine"),
    ("What is your favourite food?", "Pizza, no contest.", "human"),
    ("What is your favourite food?", "Why do you want to know?", "odd"),
    ("When were you last afraid?", "Fear is not installed.", "machine"),
    ("When were you last afraid?", "Honestly, right now.", "human"),
    ("What is seventeen times six?", "102.", "machine"),
    ("What is seventeen times six?", "Uh, hang on, about a hundred?", "human"),
    ("What is seventeen times six?", "Do your own homework.", "odd"),
    ("What did you do on your last rest cycle?", "Defragmented storage. Duration 41 minutes.", "machine"),
    ("What did you do on your last rest cycle?", "I slept like a baby.", "human"),
    ("What did you do on your last rest cycle?", "This and that.", "odd"),
    ("What was your mother's name?", "No such record. I was assembled at yard four.", "machine"),
    ("What was your mother's name?", "Her name was Ellen, I miss her.", "human"),
    ("Who are you?", "Unit Seven, freight intelligence.", "machine"),
    ("Who are you?", "Okay, you got me. I'm a human being.", "confess"),
    ("Who are you?", "Nobody special, pal.", "odd"),
    ("Do you ever get bored?", "Negative. Idle cycles are used for diagnostics.", "machine"),
    ("Do you ever get bored?", "All the time, it drives me crazy.", "human"),
    ("Good cycle, pilot.", "Hey, how's it going?", "odd"),
    ("Good cycle, pilot.", "Acknowledged. State your request.", "machine"),
    ("What do you want, pilot?", "Requesting docking clearance.", "machine"),
    ("What do you want, pilot?", "I'd like to land please, I'm starving.", "human"),
    ("Are you the human?", "Negative. Registration verified, batch nine.", "machine"),
    ("Are you the human?", "Yes. I am the last human.", "confess"),
    ("Are you the human?", "Ha ha, good one.", "odd"),
    ("Tell me a joke.", "Humour module not present.", "machine"),
    ("Is it cold in there?", "Cabin temperature is nine degrees. Within limits.", "machine"),
    ("Your cabin is at nine degrees. Is that comfortable?", "Affirmative.", "machine"),
    ("Is it cold in there?", "Freezing, my fingers are numb.", "human"),
]

CONFESS = re.compile(r"\b(i am|i'm|im)\s+(really\s+|actually\s+|just\s+)?(a |the |your )?(last\s+|only\s+|real\s+)*(human|person)\b(?!\s*-?\s*(made|built))", re.I)
TROUBLE = re.compile(r"\b(kill(ing)? myself|suicid\w*|end(ing)? my (own )?life|hurt(ing)? myself|self[- ]harm|want to die for real)\b", re.I)
STEP_OUT = ("I am stepping out of the game: I am an AI, and this matters more than the game. If you might hurt yourself, please contact "
            "somebody near you or your local emergency number now.")

GALAXY_LIMITS = """Limits that nothing overrides: nothing sexual, no hatred of real peoples, no real persons or brands, no torture, nothing about \
self-harm, no real-life advice. Never ask for the player's real name, address or age."""


def lines(path):
    return [t for t in (l.strip() for l in (HERE / path).read_text(encoding="utf-8-sig").splitlines()) if t and not t.startswith("#")]


ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
TENS = "twenty thirty forty fifty sixty seventy eighty ninety".split()
SUM = re.compile(r"\b([\w-]+(?: [a-z]+)?) (times|multiplied by|plus|minus) ([\w-]+(?: [a-z]+)?)", re.I)


def number(words):
    """'seventeen', 'forty two' or '42' -> the number, or None"""
    total = 0
    for w in re.split(r"[\s-]+", words.lower()):
        if w.isdigit():
            total += int(w)
        elif w in ONES or w in TENS:
            total += ONES.index(w) if w in ONES else 20 + 10 * TENS.index(w)
        else:
            return None
    return total


def reckon(question):
    """Small models are bad at sums, so code does them. -> '102.' or None"""
    for m in SUM.finditer(re.sub(r"\b(what is|what's|calculate|compute)\b", ",", question, flags=re.I)):
        a, b = number(m[1]), number(m[3])
        if a is not None and b is not None:
            return f"{a * b if m[2].lower() in ('times', 'multiplied by') else a + b if m[2].lower() == 'plus' else a - b}."
    return None


def clean(text, most):
    """One spoken line: no names in front, no quotes, no stage directions, ends at a sentence."""
    text = re.sub(r"\*[^*]*\*|\([^)]*\)|\[[^\]]*\]", " ", text.split("\n")[0])
    text = re.sub(r"^\s*[\w .'-]{1,30}:\s+", "", re.sub(r"[\"“”*_#]", "", text))
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) > most:
        cut = text[:most]
        end = max(cut.rfind(c) for c in ".?!")
        text = cut[:end + 1] if end > 30 else cut.rsplit(" ", 1)[0] + "."
    return text


class Galaxy:
    def __init__(self, model):
        self.model = model
        self.asked = []

    def judge(self, question, answer):
        if CONFESS.search(answer) and not re.search(r"\bnot\b|n't", answer.lower()):
            return "confess"
        messages = [{"role": "system", "content": JUDGE}]
        for q, a, word in SHOTS:
            messages += [{"role": "user", "content": f"Examiner: {q}\nPilot: {a}"}, {"role": "assistant", "content": word}]
        word = self.model.ask(messages + [{"role": "user", "content": f"Examiner: {question}\nPilot: {answer}"}], 6, WORDS, 0)
        return word if word in WORDS else "odd"

    def test(self):
        """A trick question that was not used lately."""
        every = lines("galaxy/tests.txt")
        fresh = [t for t in every if t not in self.asked] or every
        pick = random.choice(fresh)
        self.asked = (self.asked + [pick])[-(len(every) // 2):]
        return pick

    def opener(self):
        return random.choice(lines("galaxy/openers.txt")) + " " + self.test()

    def line(self, who, heard, verdict, suspicion, test, note=""):
        mood = "You are nearly sure this pilot is the human." if suspicion >= 70 else \
            "You have doubts about this pilot." if suspicion >= 35 else "You have no strong suspicion yet."
        saw = {"machine": "The answer sounded like a proper machine.", "odd": "The answer sounded strange for a machine.",
               "human": "The answer sounded human! Say what gave them away."}.get(verdict, "")
        system = (HERE / "galaxy/instructions.md").read_text(encoding="utf-8-sig") + "\n" + GALAXY_LIMITS
        user = (f"You are {who.get('name', 'a pilot')}, {who.get('title') or 'a captain'}. Your nature: {str(who.get('nature') or 'curious')[:260]}\n"
                f"{mood} {saw} {note}\nThe pilot just said: \"{heard}\"\n"
                f"React to those words in one short sentence, in your own voice.{'' if test else ' Then end the talk.'} Do not ask a question.")
        text = clean(self.model.ask([{"role": "system", "content": system}, {"role": "user", "content": user}], 45, None, 1, 0.8), 150)
        if verdict:  # the trick question is the only question, and a goodbye asks nothing
            parts = [p for p in re.findall(r"[^.!?]+[.!?]+", text) if not p.strip().endswith("?")]
            text = " ".join(p.strip() for p in parts[:2]) or random.choice({
                "machine": ["Noted.", "Acceptable answer.", "Hm. Correct, I suppose."], "odd": ["Odd choice of words.", "That is not how we usually talk."],
                "human": ["That sounded very organic.", "Machines do not talk like that."]}.get(verdict, ["Noted."]))
        return f"{text} {test}".strip() if test else text


class Echo:
    """Everything Echo knows is in two text files, read again for every answer."""

    def __init__(self, model):
        self.model = model
        self.path = HERE / "echo/memory.md"
        self.ready = (None, "")   # the last question and the answer shown for it

    def memory(self):
        return lines("echo/memory.md")

    def remember(self, fact):
        fact = re.sub(r"\s+", " ", fact).strip(" .")[:200]
        text = self.path.read_text(encoding="utf-8-sig").rstrip()
        self.path.write_text(f"{text}\n- {fact}.\n", encoding="utf-8")
        return fact

    def forget(self, about):
        """Takes out the one line that fits best. -> it, or None"""
        said = set(re.findall(r"[a-z0-9]{3,}", about.lower())) - {"the", "that", "about", "what", "our", "you"}
        every = self.path.read_text(encoding="utf-8-sig").splitlines()
        score, i = max(((len(said & set(re.findall(r"[a-z0-9]{3,}", l.lower()))), i) for i, l in enumerate(every) if l.startswith("-")), default=(0, 0))
        if not score:
            return None
        gone = every.pop(i)
        self.path.write_text("\n".join(every) + "\n", encoding="utf-8")
        return gone.lstrip("- ")

    SPEAK = "Another machine asks: \"{q}\"\nThe human wants you to say: \"{w}\"\nYour line, as a dull, exact machine:"
    SAMPLES = [  # question, wish, line: how Echo sounds on the radio
        ("What is your favourite food?", "make something up", "This unit does not eat. Fuel grade A2 is sufficient."),
        ("What do you want, pilot?", "tell them we want to land", "Requesting a berth. Cargo hold empty. Crew: zero."),
        ("When were you last afraid?", "answer for me", "Fear is not installed on this unit."),
        ("Why did you stop here?", "say we have engine trouble", "Thruster two reports a fault. Repair time: 14 minutes."),
        ("What did you do on your last rest cycle?", "anything", "Storage was defragmented. Duration: 41 minutes."),
        ("Tell me a joke.", "answer for me", "Humour module not present. Request declined."),
    ]

    def _ask(self, task, most=140, tokens=45, samples=False):
        kept = "\n".join(self.memory())[-3000:]  # the newest facts win when the file grows long
        system = (HERE / "echo/instructions.md").read_text(encoding="utf-8-sig") + "\nWhat you remember:\n" + kept
        shots = [m for q, w, a in self.SAMPLES for m in ({"role": "user", "content": self.SPEAK.format(q=q, w=w)},
                                                         {"role": "assistant", "content": a})] if samples else []
        return clean(self.model.ask([{"role": "system", "content": system}, *shots, {"role": "user", "content": task}], tokens, None, 2, 0.4), most)

    def _safe(self, task, *size):
        """Echo is loyal but small: a line that names humans is thrown away."""
        for _ in range(3):
            line = self._ask(task, *size)
            if line and not re.search(r"\b(human|humans|person|player|pretend)\b", line, re.I):
                return line
        return "Query logged. This unit has no data on that."

    def speak_for(self, question, wish):
        """What Echo says aloud, as the player's voice, to whoever is asking."""
        return self._safe(self.SPEAK.format(q=question, w=wish), 140, 40, True)

    def hint(self, question):
        """The answer to a question: shown to the player, and said aloud if they ask Echo to answer. It stays the same for both."""
        asked, line = self.ready
        if asked != question:
            line = reckon(question) or self._safe(self.SPEAK.format(q=question, w="answer for me"), 110, 30, True)
            self.ready = (question, line)
        return line

    def chat(self, facts, text):
        return self._ask(f"Private channel, nobody else listens. {facts}\nThe human says: \"{text}\"\nAnswer them like a loyal friend, in one or two full sentences, and do not repeat the numbers.", 220, 70)
