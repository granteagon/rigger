# Prompt Panic

Open [index.html](index.html) in a modern browser. No build, accounts, network connection or real publishing required. The homepage embeds the same game as the standalone build.

Press **Play now** and pick a character. The clock waits while you choose. Pick **Try Rigger** on the main menu to watch any job from the start.

| Character | Job | One change to handle |
| --- | --- | --- |
| Social Media Manager | Fill a pottery class | The class moves to Sunday. |
| Developer | Fix Pay in three apps | A narrower screen cuts off the price. |
| Solo Founder | Change a subscription price | Fourteen open trials need their original rate. |
| Farmer | Plan for frost | AI used a stale reading for the west beds. |
| Print Shop Owner | Prepare 300 festival shirts | The proof is missing a sponsor. |
| Science Teacher | Prepare a pendulum display | AI copied the wrong swing count. |

Work out which tasks depend on each other. You have 45 seconds. The first task in a batch starts a 12-second deadline for all three. A wrong move takes back your last successful move while the clock keeps running. Updates pause play and turn off affected lights. Play resumes automatically. **Skip** shortens the break.

Manual play is endless. Your score counts changes handled. The first update arrives after two batch tasks or ten seconds of active play, whichever comes first. The second arrives when you redo the batch or after 25 seconds of active play. After that, each attempt to finish brings another request. Eight more requests cycle through different kinds of rework.

Choose **Try Rigger** during play, during an update or after time runs out. Watch the team work through the changes and recheck the job. When all 12 lights come on, the game congratulates you automatically. **Play again** lets you change characters. Everything happens in the simulation. No AI service, installation or real-world action is involved.

The demo is silent. The round starts after the announcer says “Go!” Muted play starts immediately. After asking “How many changes can you handle?” the announcer reads the time limit, the goal for your character and “Tap tasks in order.” The board stays locked until the recording finishes. Each job has its own Rigger activation. The announcer reads every change, including the last check in the Rigger round. Play resumes after “Go!” The tick-tock starts with the countdown, then speeds up and rises in pitch as the nearest deadline approaches. The sound button mutes them for the rest of the session or until you turn sound back on. Use Tab and Enter to play with a keyboard. Switching away pauses active play. Reduced motion skips the moving demo and suppresses decorative motion.

The opening [announcement](announcer.mp3), [Rigger activation](rigger.mp3), eleven change calls and [victory announcement](ovation.mp3) use the Chatterbox English built-in narrator, seeds 24, 42 and 77, exaggeration 0.75 and CFG 0.35. The recordings were pitched down and mixed with short stereo echoes. No voice reference or game sample was used.

> Prompt Panic! How many changes can you handle? Forty-five seconds. Find the order! Fill Saturday’s pottery class. Tap tasks in order! Go!

The [other five sets of recordings](voices/) use the same synthetic narrator. Each set includes an opening, a Rigger activation, ten changes and one final check. Each change in [scenarios.js](scenarios.js) identifies its recording by name. The MP3 comment contains the spoken script. The description holds the exact card or activation text so tests catch stale recordings. Update both when replacing a recording. The offline build includes every clip.

A correct manual move rings a cash register. A wrong move hits a two-part buzzer, even at zero progress. Each new green light also plays one of three short cheers, including redone work and every branch of the assisted sequence. The crowd groans at lost progress and boos missed deadlines.

Finishing a Rigger round plays one 8.2-second clip. The crowd cheers first, then falls back under the announcer at 1.72 seconds. Starting over stops both sounds together.

> Congratulations! You won by choosing Rigger! You get to survive the singularity!

The cheers and ovation use [Cheering and clapping crowd 1 by AlaskaRobotics](https://freesound.org/people/AlaskaRobotics/sounds/221568/). The register uses [Cash Register Fake by CapsLok](https://freesound.org/people/CapsLok/sounds/184438/). Both recordings are [CC0](https://creativecommons.org/publicdomain/zero/1.0/) and were trimmed, faded and mixed for this game. The buzzer layers synthesized horns, percussion and noise. The groan and boo use synthesized voices and crowd noise, with Chatterbox seed 77, exaggeration 0.92 and CFG 0.36.

## Offline copy

From this folder, choose a new output filename outside the source folder.

```sh
python3 -B bundle.py ../Prompt-Panic.html
```

The file contains the artwork, synthesized announcer and crowd recordings, audio code, fonts and font licenses. The local fonts are Latin subsets of Lilita One and Barlow Condensed Bold from Fontsource. See [FONTS.txt](FONTS.txt).

## Tests

Run with a recent Node.js and jsdom 26. The DOM tests use a simulated clock. They verify gameplay and state transitions. Check sound and screen layout in a browser.

```sh
tools=$(mktemp -d)
npm install --prefix "$tools" --ignore-scripts jsdom@26.1.0
NODE_PATH="$tools/node_modules" node --test test.cjs
GAME_FILE=../Prompt-Panic.html NODE_PATH="$tools/node_modules" node --test test.cjs
```
