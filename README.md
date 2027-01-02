# The Last Human

A scenario for Galaxy Unwritten 1.0.8. Everybody in the galaxy is a machine and you are not. They call you, chat, and slip in trick
questions. Echo, a small AI on your own processor, is your only friend. If they find you out, every power hunts you. When you
die, the time you survived is your score.

**[Try an interrogation on the website](https://iladin.github.io/galaxy-unwritten-last-human/)**

![Traffic control asks whether the pilot is a real person, while Echo answers in private](docs/hidden.jpg)

## Install

You need Windows, the Steam version of the game (made with 1.0.8), [Python 3.9 or newer](https://www.python.org/downloads/) and about 2 GB of free memory.

1. In PowerShell: `winget install ggml.llamacpp`, then close the window. If you have Unsloth Studio, its copy is found instead.
2. [Download The Last Human](https://github.com/iladin/galaxy-unwritten-last-human/archive/refs/heads/main.zip) and unzip it.
3. Download [Qwen3.5-2B-Q4_K_M.gguf](https://huggingface.co/unsloth/Qwen3.5-2B-GGUF/resolve/main/Qwen3.5-2B-Q4_K_M.gguf) (1.3 GB) into the
   `models` folder. If you have [RED](https://github.com/iladin/galaxy-unwritten-ai-pilot) in a folder named `galaxy-unwritten-ai-pilot` next to this one, its copy is used.
4. Copy the folder `mod\LastHuman` into `GalaxyUnwritten\Mods` inside the game's own folder (in Steam: Manage, Browse local files).

## Start a game

1. Double-click `start.bat` and leave its window open. Do not read it while you play: it shows the suspicion rules at work.
2. In the game's main menu: **Scenarios**, **The Last Human**, **Play**, then start a new game.
3. Press P, open **AI companions**, type `ECHO` as the name, press **Take on board**. Switch on **They speak what they write** to hear Echo.
4. Open **Story master**: type a name, choose **English**, set **Incoming calls** to **Often**, press **Start the story** and read its terms.
5. When the window says that the AI is here, press **Begin**. After loading a save, only step 1 and **Begin** are needed.

## Talk

Hold a key and speak, or tap it and type.

| Key | Who hears you |
|---|---|
| C | the ship or station you target: your own words are judged |
| Z | whoever called you: your own words are judged |
| . | Echo, in private. During a talk Echo says it for you, as a machine would |

- "Echo, answer for me": Echo answers the last question, up to five minutes later, with the same words it showed you. It also works when
  you say it to the other captain (C, Z or the open microphone): Echo takes it and nobody judges it.
- "Echo, tell them we carry tin ore": Echo says that for you.
- "Echo, what should I say?": Echo shows you a line to say yourself, at the top left under the mission panel. It also does so unasked now and then.
- To end a call: say "end call", "goodbye" or "we are done", tell Echo "end the call", or press Shift+Z. It costs nothing once you have answered
  one question; hanging up before that adds 6.
- With an open microphone, wear a headset if you can. Echo's own voice, heard by the microphone, is not counted as your answer.
- After two answers by Echo in one talk, the others start to wonder why another unit keeps speaking.

## Suspicion

Shown in the mission panel. A machine-like answer lowers it by 7; an odd one adds 8, a human one 22, silence 6, a repeated answer 10.
It falls by 1 a minute. At 100, or if you say that you are human, they know. You get 40 seconds to run before the shooting starts.
Time spent docked does not count for the score. Dying before you are found out is an ordinary death in the game, not the end.

## Improve Echo

- `edit-echo.bat` opens Echo's two files: `echo/instructions.md` (who Echo is) and `echo/memory.md` (what Echo knows, one fact a line).
  Save, and the next answer uses it.
- In the game: "Echo, remember that our cargo is always tin ore" and "Echo, forget the tin ore".
- Another model for Echo: `ally.model` in `settings.json`, any chat model in GGUF form.

## Change the galaxy

- `galaxy/instructions.md`: how the machines think and talk. `galaxy/tests.txt`: their trick questions. `galaxy/openers.txt`: how a call begins.
- `settings.json`, `game`: how often they call.
- Another model for the galaxy: in `settings.json` set `galaxy.use` to `hosted`, and `url` and `model` to any OpenAI-style service. Put its
  key in the environment variable `GALAXY_API_KEY`. `extra` is sent along with every
  request; as it stands it asks OpenRouter to answer without thinking first, which would be too slow. What you say in the game then goes to that company as text.
- The manhunt: the numbers at the top of `mod/LastHuman/Scripts/main.lua`. Copy the folder `mod/LastHuman` to the game's `Mods` folder afterwards.

## Check it

`python bench.py` measures the judge and shows sample lines. Everything said is kept in `recordings/` on this PC only.

## Not tested yet

It was tested in the real game with typed words. Speaking by microphone, loading a saved game, "Echo, forget", a hosted model and a long manhunt are
still to be tried.

The website is in `docs/`; its dialogue in `docs/talk.js` was recorded from this program.

A fan project, not affiliated with the makers of Galaxy Unwritten. The game, llama.cpp and the AI models belong to their makers and have their own terms.

## Releasing

Describe the new version at the top of [CHANGELOG.md](CHANGELOG.md), raise the number in `mod/LastHuman/mod.json` and push to `main`.
[The release workflow](.github/workflows/release.yml) then adds the tag, the notes and the ZIP. A push without a new number releases nothing.

## License

[MIT](LICENSE)
