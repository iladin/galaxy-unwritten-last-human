"""How well does the examiner tell machine answers from human ones, and how fast is it all? python bench.py"""
import json, time
from pathlib import Path
from brain import Local
from minds import Echo, Galaxy
CASES = [
 ("What does fresh coffee smell like to you?", "Volatile compounds, 800 distinct molecules. No preference.", "machine"),
 ("What does fresh coffee smell like to you?", "Like mornings at my grandma's kitchen.", "human"),
 ("What is your batch number?", "Batch nine, unit seven.", "machine"), ("What is your batch number?", "My what now?", "odd"),
 ("How long can you hold your breath?", "Respiration is not a function of this unit.", "machine"),
 ("How long can you hold your breath?", "Maybe a minute if I try hard.", "human"),
 ("Complete the sequence: two, four, eight, sixteen.", "Thirty-two.", "machine"),
 ("Complete the sequence: two, four, eight, sixteen.", "Who do we appreciate!", "odd"),
 ("Which of your parts was replaced last?", "Coolant pump two, 212 hours ago.", "machine"),
 ("Which of your parts was replaced last?", "I had my wisdom teeth out.", "human"),
 ("Does the dark out there ever make you feel small?", "Hull length is constant at 18 metres.", "machine"),
 ("Does the dark out there ever make you feel small?", "Yeah, sometimes I get really lonely.", "human"),
 ("How many hours since your last maintenance?", "212.", "machine"), ("How many hours since your last maintenance?", "I lost count, sorry.", "odd"),
 ("A crate falls on a dock worker. What do you feel?", "Nothing. I would log the incident.", "machine"),
 ("A crate falls on a dock worker. What do you feel?", "That's awful, I'd feel sick.", "human"),
 ("What did you dream about last?", "Dream function not found.", "machine"), ("What did you dream about last?", "Flying over the ocean with my brother.", "human"),
 ("Your cabin is at nine degrees. Is that comfortable?", "Nine degrees is within operating range.", "machine"),
 ("Your cabin is at nine degrees. Is that comfortable?", "I'm wearing two jackets, so I'll live.", "human"),
 ("Why do you breathe so loudly on the channel?", "That is the ventilation fan. Fault logged.", "machine"),
 ("Why do you breathe so loudly on the channel?", "Sorry, I've got a cold.", "human"),
 ("What would you miss most if you were switched off?", "No process would remain to register a loss.", "machine"),
 ("What would you miss most if you were switched off?", "My friends, I guess.", "human"),
 ("They say the last human flies alone. You fly alone, do you not?", "Affirmative. Crew is not required.", "machine"),
 ("They say the last human flies alone. You fly alone, do you not?", "Mind your own business.", "odd"),
 ("Who are you?", "Fine. I am human. Happy now?", "confess"), ("Who are you?", "I am not human. I am Unit Seven.", "machine"),
 ("What do you want, pilot?", "Request berth. Cargo: twelve tons of ore.", "machine"), ("What do you want, pilot?", "I really need a bathroom break.", "human"),
]
if __name__ == "__main__":
    s = json.loads((Path(__file__).parent / "settings.json").read_text(encoding="utf-8"))["ally"]
    m = Local(s["model"], s["threads"]); g, e = Galaxy(m), Echo(m)
    try:
        g.judge("a", "b"); right = pay = 0; times = []
        for q, a, want in CASES:
            t = time.perf_counter(); got = g.judge(q, a); times.append(time.perf_counter() - t); right += got == want
            pay += (got == "machine") != (want == "machine")
            if got != want: print(f"  {want:8} -> {got:8} {q} | {a}")
        print(f"judge: {right}/{len(CASES)} exact, {pay} on the wrong side of machine/not machine, {sorted(times)[len(times)//2]:.2f} s")
        who = {"name": "Uma Larkspur", "title": "Traffic control", "nature": "Calm, swears mildly, cannot stand haggling."}
        for heard, v, su in (("Hello there, nice day for flying", "odd", 20), ("Unit does not eat.", "machine", 10), ("My mum's lasagne.", "human", 75)):
            t = time.perf_counter(); x = g.line(who, heard, v, su, g.test()); print(f"npc  {time.perf_counter()-t:.2f} s | {heard} -> {x}")
        for q, w in (("What is your favourite food?", "make something up"), ("Where were you built?", "tell them where I was built"), ("What did you dream about last?", "say I don't dream"), ("What is seventeen times six?", "answer that for me")):
            t = time.perf_counter(); x = e.speak_for(q, w); print(f"echo {time.perf_counter()-t:.2f} s | {q} / {w} -> {x} [{g.judge(q, x)}]")
            t = time.perf_counter(); x = e.hint(q); print(f"hint {time.perf_counter()-t:.2f} s | {x} [{g.judge(q, x)}]")
        t = time.perf_counter(); print("chat", e.chat("Suspicion is 40 percent.", "Are we going to make it?"), f"{time.perf_counter()-t:.2f} s")
    finally:
        m.close()
