# Evaluation

`vs eval` measures how well the agent edits, the same way every time, so you can show quality and catch a release
that edits worse. The agent makes the edits; `vs eval` prepares the cases and scores the results.

## Run the starter suite

```bash
vs eval list                                   # the cases and what each checks
vs eval prepare -o evals/run-$(date +%F)       # footage (made with ffmpeg), briefs, tasks, batch.json
VS_WORKSPACE=evals/run-$(date +%F)/video-studio vs batch run evals/run-$(date +%F)/batch.json --stage draft
vs eval score evals/run-$(date +%F)            # scorecard.md + scorecard.json
vs eval compare evals/run-<last release> evals/run-$(date +%F)   # exit 1 if any check regressed
```

You can also make each case's edit yourself in Claude Code: every case is a normal project with a `brief.md`.
Each edit must end as `out/final.mp4` with its EDL at `work/edl.json`.

## Starter cases

| Case | Checks |
|---|---|
| `talking-head-reel` | 12-20 s 9:16, at least 3 shots, b-roll at least 2 s, a title, all footage used, -14 LUFS, `vs qa`, `vs qa visual` |
| `music-montage` | 15 s 1:1, at least 5 shots, every clip used, `vs qa` |
| `match-reference` | 10 s 9:16, pace and hook closeness to a fast-cut reference of at least 80, reference footage not reused |

## Write your own cases

A case is a folder with `case.json`:

```json
{"title": "Product demo short",
 "brief": "What the agent is asked to do, exactly as a client would ask.",
 "footage": [{"name": "demo.mp4", "video": "testsrc2=s=1080x1920:r=30:d=30", "audio": "sine=f=200:d=30"},
             {"name": "ref.mp4", "concat": ["a.mp4", "b.mp4"]}],
 "expect": {"duration": [20, 30], "aspect": "9:16", "shots_min": 6, "broll_min": 2, "captions": true,
            "qa": true, "visual_qa": true, "match": {"reference": "ref.mp4", "min": 75, "on": ["pace", "hook"]}}}
```

Footage is generated with ffmpeg (`video` and `audio` are lavfi sources; `concat` joins earlier footage with hard
cuts), so suites carry no media. Point `--suite <folder>` at your own suite. Checks: `duration`, `aspect`,
`shots_min`, `shots_max`, `broll_min`, `texts_min`, `captions`, `uses`, `avoids`, `lufs`, `qa`, `visual_qa`,
`match`.
