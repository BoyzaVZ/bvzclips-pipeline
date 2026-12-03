# Publish Queue Format

One Markdown file is the single source of truth for what posts, where, and when. Two videos per day, every day.

## Slots

| Slot | Rationale |
| :--- | :--- |
| **06:00** (channel local time) | Lands in the US evening belt, on the run-up to US prime time |
| **23:00** (channel local time) | Lands on India prime time and Moscow prime time |

Each slot posts the same video to the channel's Facebook and Instagram accounts. Facebook takes the 720p file; Instagram takes the 720p file plus an ffmpeg-extracted cover frame.

## Queue table

```markdown
| Slot | Concept | Title | File | Status |
| :--- | :--- | :--- | :--- | :--- |
| 2026-12-03 23:00 | FACT vs MYTH | "We Only Use 10% of Our Brains" | episodes/fvm-brain/fvm-brain-phone.mp4 | READY |
| 2026-12-04 06:00 | 60-Second Facts | The 3,000-Year-Old Honey | episodes/ep01-honey/ep01-honey-720.mp4 | POSTED 2026-12-04 — FB <url> · IG <url> |
```

## Rules

- **No-repost, ever.** Before posting, verify the title is absent from both platforms' published lists. If it already exists anywhere, STOP and report — never post a substitute on your own initiative.
- **AI label ON.** Every post carries the platform's AI disclosure ("Label as AI" / "Made with AI") — the videos are AI visuals + AI narration. If the posting tool cannot set it, the label status is reported explicitly, never silently skipped.
- **Captions come from the episode's posting pack** (title + description + hashtags in the episode's `script.md`), plus one short, natural follow-invitation line, varied daily. No engagement bait.
- **After posting**, mark the row `POSTED` with the date and both post URLs.
- **Empty slot = report, don't improvise.** If a row says NEEDS PRODUCTION or the queue is empty, report it and post nothing.
- **Rotation:** 60-Second Facts → Let's Break It Down → Fact vs Myth → Hidden in Plain Sight, repeating, so consecutive days never feel identical.
- Posting and engagement stay human-paced: varied wording, genuine replies, no like-exchange or engagement-farming groups.
