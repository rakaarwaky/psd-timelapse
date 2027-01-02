# README — PSD Timelapse

## Project Overview

PSD Timelapse turns layered Adobe Photoshop (`.psd`) designs into timelapse videos automatically. It animates layers with brush and drag movements, follows them with a close-up camera, and uses [EffectCraft](https://github.com/storytold/effectcraft) to render vertical 1080×1920 video at 30 fps or a sequence of PNG frames.

## Prerequisites

- Rust 1.95+ (`rustc --version`)
- [EffectCraft](https://github.com/storytold/effectcraft) CLI (`effectcraft-cli`) on PATH (compositing and frame rendering)

## Quick Start


| Step | Action | Command |
| ---- | ------ | ------- |
| 1 | Prepare the workspace | `psd-timelapse init` |
| 2 | Prepare a PSD scene and queue it | `psd-timelapse job run <input.psd>` |
| 3 | Render the video using the job ID from step 2 | `psd-timelapse job render <job-id>` |
| 4 | Check the job status | `psd-timelapse job status <job-id>` |


`job run` writes the prepared `.ecproj` under the XDG data directory and prints its path. The MP4 is produced by the separate `job render` command. Run `job render <job-id>` again to retry a failed or cancelled render using its existing `.ecproj`. If the project is missing, the retry fails rather than rebuilding it.

## Reference


| Artifact        | Purpose                                   | Link                               |
| --------------- | ----------------------------------------- | ---------------------------------- |
| PRD.md          | Product scope and source of truth         | [PRD.md](PRD.md)                   |
| ROADMAP.md      | How the priority progresses               | [ROADMAP.md](ROADMAP.md)           |
| ARCHITECTURE.md | Layer boundaries and allowed dependencies | [ARCHITECTURE.md](ARCHITECTURE.md) |
| TEST.md         | Test suite guidelines and verification    | [TEST.md](TEST.md)                 |

**Video speed:** edit `TIMELINE_SPEED_FACTOR` in `crates/scripting/src/taxonomy_scripting_constant.rs` to change playback speed; rebuild, and all timeline durations scale (update the pinned scaled test expectations too).
