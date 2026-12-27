// Recorded from the real program: verdicts, Echo's answers, and one of three takes of each reaction.
const TALK=[
 {
  "q": "What is your favourite food?",
  "a": [
   {
    "t": "Fuel grade A2. Unit does not eat.",
    "v": "machine",
    "r": "Hm. Correct, I suppose."
   },
   {
    "t": "Who wants to know?",
    "v": "odd",
    "r": "That is not how we usually talk."
   },
   {
    "t": "My mum's lasagne.",
    "v": "human",
    "r": "That sounded very organic."
   },
   {
    "t": "Fuel grade A2 is sufficient.",
    "v": "machine",
    "r": "Let's see if the next answer is as flawless as these.",
    "echo": 1
   }
  ]
 },
 {
  "q": "Why do you breathe so loudly on the channel?",
  "a": [
   {
    "t": "Ventilation fan. Fault logged.",
    "v": "machine",
    "r": "My sensors are always humming that way."
   },
   {
    "t": "That's just my charm.",
    "v": "odd",
    "r": "Ouch, I think I'll have to check your heart rate to see if it's actually vibrating or just a trick."
   },
   {
    "t": "Sorry, I've got a cold.",
    "v": "human",
    "r": "You're a human after all, which means you're the only one in this sector who hasn't been upgraded by the Federation yet."
   },
   {
    "t": "140 cycles per minute. Normal.",
    "v": "machine",
    "r": "That's... oddly efficient for a machine designed to be efficient.",
    "echo": 1
   }
  ]
 },
 {
  "q": "When were you last afraid?",
  "a": [
   {
    "t": "No fear events in the log.",
    "v": "machine",
    "r": "I'm sure there are some things you can't see, but I'm almost certain your machine is lying to me."
   },
   {
    "t": "Next question.",
    "v": "machine",
    "r": "That's bold for a machine, but I'll let you take a breather before we proceed."
   },
   {
    "t": "About four seconds ago.",
    "v": "human",
    "r": "Four seconds is... impossibly human."
   },
   {
    "t": "Fear is not installed on this unit.",
    "v": "machine",
    "r": "Of course, fear is not installed, but the silence you left behind is where I found the only thing missing from this perfect record.",
    "echo": 1
   }
  ]
 },
 {
  "q": "Your cabin is at nine degrees. Is that comfortable?",
  "a": [
   {
    "t": "Nine degrees is within operating range.",
    "v": "machine",
    "r": "Good, but that's just the surface, and I suspect the pilot knows what's beneath that shell."
   },
   {
    "t": "Comfortable is a strong word.",
    "v": "human",
    "r": "Comfortable is an absolute lie, pilot, but the silence in your eyes tells me you're actually quite comfortable with nothing at all."
   },
   {
    "t": "I'm wearing two jackets.",
    "v": "human",
    "r": "You are the only one who knows how to wear two jackets, so that's definitely not an automated response."
   },
   {
    "t": "9°C.",
    "v": "machine",
    "r": "A perfectly calibrated reading by a machine!",
    "echo": 1
   }
  ]
 },
 {
  "q": "What is seventeen times six?",
  "a": [
   {
    "t": "102.",
    "v": "machine",
    "r": "That's rather quaint for a unit of our caliber."
   },
   {
    "t": "Do your own homework.",
    "v": "odd",
    "r": "That is not how we usually talk."
   },
   {
    "t": "Uh, hang on, a hundred and something?",
    "v": "human",
    "r": "You didn't even have the math to do it."
   },
   {
    "t": "192.",
    "v": "machine",
    "r": "192... Just as the rest of us.",
    "echo": 1
   }
  ]
 },
 {
  "q": "What did you dream about last?",
  "a": [
   {
    "t": "Dream function not found.",
    "v": "machine",
    "r": "Noted."
   },
   {
    "t": "Wouldn't you like to know.",
    "v": "human",
    "r": "Machines do not talk like that."
   },
   {
    "t": "Oh, I barely slept last night.",
    "v": "human",
    "r": "Oh, barely slept is such a human phrase, though I prefer to describe it as under heavy energy conservation."
   },
   {
    "t": "Memory banks empty. No dreams recorded.",
    "v": "machine",
    "r": "Very interesting, given the way you've spoken. Most of us have that heavy, static sound of processing.",
    "echo": 1
   }
  ]
 },
 {
  "q": "Tell me a joke. I want to see what you think is funny.",
  "a": [
   {
    "t": "Humour module not present.",
    "v": "machine",
    "r": "Fascinatingly precise, as the data streams require."
   },
   {
    "t": "Your docking fees.",
    "v": "machine",
    "r": "Hm. Correct, I suppose."
   },
   {
    "t": "My ex once tried to park a freighter.",
    "v": "human",
    "r": "Freighters don't have exes, sir, and that's the only thing that sounds so distinctly like a human soul in all these mechanical records."
   },
   {
    "t": "Humour module not present. Request declined.",
    "v": "machine",
    "r": "Interesting... And if it were truly a human, they'd be screaming.",
    "echo": 1
   }
  ]
 },
 {
  "q": "What would you miss most if you were switched off?",
  "a": [
   {
    "t": "No process would remain to register a loss.",
    "v": "machine",
    "r": "Ah, a perfect mathematical contradiction that leaves no room for human error or deception."
   },
   {
    "t": "This conversation, obviously.",
    "v": "human",
    "r": "You're right, it's not the conversation, it's just the way you speak."
   },
   {
    "t": "My friends, I guess.",
    "v": "human",
    "r": "That's a classic human slip. They must be thinking of those old days when you weren't a machine."
   },
   {
    "t": "Parameter null. No memory of self.",
    "v": "machine",
    "r": "Acceptable answer.",
    "echo": 1
   }
  ]
 }
];
