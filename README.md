# Every Skill

**One Claude skill that holds 336 others.** Install it once. When you ask for something, it finds the guide that fits and follows it.

![How it works: you ask, it picks a category, it opens one guide](docs/overview.svg)

## Install

**Easiest:** paste this into Claude Code:

> Install the skill from https://github.com/HYPERPASTA/every-skill for all my projects.

**As a plugin**, inside Claude Code:

```
/plugin marketplace add HYPERPASTA/every-skill
/plugin install every-skill@every-skill
```

**By hand:**

```
git clone --depth 1 https://github.com/HYPERPASTA/every-skill
cd every-skill
powershell -ExecutionPolicy Bypass -File install.ps1     (Windows)
sh install.sh                                            (macOS and Linux)
```

Then start a new session and ask for something, or type `/every-skill` and what you need. Run the installer again to update.

## What is inside

| Topic | Examples |
|---|---|
| Thinking, research, learning | decisions, cited reports, fact-checking, exams, flashcards |
| Writing and stories | emails, articles, translation, speeches, novels, poems, lyrics |
| Documents and data | Word, PDF, PowerPoint, Excel, charts, dashboards, statistics |
| Design and media | websites, interfaces, animation, diagrams, posters, video editing |
| Coding | planning, debugging, tests, reviews, 29 language and framework guides, security, Docker |
| Games and making | Godot, Unity, Unreal, Roblox, Minecraft, three.js, 3D printing, CAD, Blender, ESP32 |
| Work | marketing, business plans, contracts, meetings, CVs, interviews, salary |
| Everyday life | budget, meals, training, travel, repairs, scams, buying advice, Windows problems |
| Claude itself | making skills, better prompts, saving tokens |

All names are in [skills/every-skill/index](skills/every-skill/index).

## Why one skill and not 336

Claude Code shows Claude a short description of every installed skill, and that list has limited room. With hundreds installed, descriptions get cut and the right one is missed. Here Claude sees one description, then a short category list, then one guide.

## How the guides were chosen

About 6,400 skill files from more than 70 well-known collections were indexed, using the skills.sh install ranking, GitHub stars and several curated lists. One was kept for each job, if it:

- has a licence that allows sharing,
- works without a paid account (some guides have optional paid steps, which are skipped),
- gives a real method, not general advice.

Ten everyday guides were written for this project because no good one was found.

**Left out on purpose:** skills that send reports to their maker, skills that download ready-made programs, and skills with a non-commercial licence.

## Safety

- Every file was scanned for hidden text, downloads that run by themselves, access to passwords, and tracking. Every finding was read; the reasons are in [tools/reviewed.txt](tools/reviewed.txt). Not every guide was read from start to finish, so look at a script before you run it on something important.
- Every source is fixed to an exact version in [sources.lock.json](sources.lock.json), so nothing changes by itself.
- The entry skill tells Claude that a guide never gives permission to send, publish, buy, delete or install anything.

## For maintainers

```
python tools/build.py .cache            build the library from tools/picks.txt
python tools/build.py .cache --update   take the newest versions
python tools/validate.py                check that everything is complete
python tools/scan.py                    list anything that nobody has reviewed
```

To add a skill, add a line to `tools/picks.txt`, build, and run the two checks.

## Credits

The guides belong to their authors: Anthropic, obra, Matt Pocock, Addy Osmani, Emil Kowalski, Corey Haines, Vercel, Trail of Bits, Cloudflare, K-Dense and many more. See [THIRD_PARTY.md](THIRD_PARTY.md) for every source, version and licence. The entry skill, tools and own guides are under the [MIT licence](LICENSE).
