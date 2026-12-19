# Suno by Ace Data Cloud — CLI

## Install the Ace integration

This integration is maintained by **Ace Data Cloud** and uses your Ace API key. It is not an official client published by the model owner. Check the [PyPI package](https://pypi.org/project/suno-cli/) and its AceDataCloud repository before installing.

```bash
python -m pip install suno-cli
suno --help
suno models
```

The commands above show local help/reference information and do not submit a generation. Then follow **Get API Token** below: register/sign in, initialize General application if needed, copy the General application API key, and store it in the terminal's `ACEDATACLOUD_API_TOKEN` environment variable. Do not use a platform management token.

Generation follows your account's current service access, balance and pricing. Save the returned task ID and query that **same ID**; do not repeat generation while a task is pending.

A successful command or running preview does not prove a completed media result. Check the task's terminal outcome and returned media link. [中文首次使用指南](https://github.com/AceDataCloud/Clis/blob/main/docs/SERVICE_PACKAGES_zh-CN.md) · [Service-name package directory](https://github.com/AceDataCloud/Clis/blob/main/docs/SERVICE_PACKAGES.md)


[![PyPI version](https://img.shields.io/pypi/v/suno-cli.svg)](https://pypi.org/project/suno-cli/)
[![PyPI downloads](https://img.shields.io/pypi/dm/suno-cli.svg)](https://pypi.org/project/suno-cli/)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![CI](https://github.com/AceDataCloud/SunoCli/actions/workflows/ci.yaml/badge.svg)](https://github.com/AceDataCloud/SunoCli/actions/workflows/ci.yaml)

A command-line tool for AI music generation using [Suno](https://suno.ai/) through the [AceDataCloud API](https://platform.acedata.cloud/?utm_source=pypi&utm_medium=referral&utm_campaign=evergreen).

Generate AI music, lyrics, and manage audio projects directly from your terminal — no MCP client required.

## Features

- **Music Generation** — Generate from prompts, custom lyrics, extend, cover, remaster, concat
- **Lyrics** — Generate lyrics, mashup, optimize style descriptions
- **Media Conversion** — Get MP4, WAV, MIDI, timing, extract vocals
- **Task Management** — Query tasks, batch query, wait with polling
- **Custom Models** — Train, inspect, generate with, and archive custom music models
- **Rich Output** — Beautiful terminal tables and panels via Rich
- **JSON Mode** — Machine-readable output with `--json` for piping
- **File Input** — Read lyrics from files with `@filename` syntax

## Quick Start

### 1. Get API Token

1. Open [Ace Data Cloud → Applications](https://platform.acedata.cloud/console/applications?utm_source=pypi&utm_medium=referral&utm_campaign=evergreen). Sign in, or register an account first.
2. Find **General application**. If it has not been created, choose **Initialize General Application**. A general key can use the services available to your account; a dedicated application's key is limited to its service. Check the required service/model access and [current pricing](https://platform.acedata.cloud/models?utm_source=pypi&utm_medium=referral&utm_campaign=evergreen).
3. In **General application → API KEY**, click the copy button marked **1** below. Use the raw token value without quotes, spaces or `Bearer `. A `platform-...` account-management token cannot replace it.

Check the key's service access and balance before submitting; task lookup permission alone does not permit generation. See the [detailed key guide (English)](https://platform.acedata.cloud/documents/platform-credential-create?lang=en&utm_source=pypi&utm_medium=referral&utm_campaign=evergreen).

![Copy an application API key or open Manage Keys](https://raw.githubusercontent.com/AceDataCloud/NanoBananaDify/2522b2f57210597af2db866445319334a1677a23/_assets/tutorial/get-api-key-en.png)

Save the key in the client's credential store or the environment variable shown below. Never put it in a prompt, shared workflow, screenshot, or Git commit. If authentication fails, check the full copied value, application/service access, expiration, usage limit, and balance before creating another key.

### 2. Install

```bash
# Install with pip
pip install suno-cli

# Or with uv (recommended)
uv pip install suno-cli

# Or from source
git clone https://github.com/AceDataCloud/SunoCli.git
cd SunoCli
pip install -e .
```

### 3. Configure

```bash
# Set your API token
export ACEDATACLOUD_API_TOKEN=your_token_here

# Or use .env file
cp .env.example .env
# Edit .env with your token
```

### 4. Generate music

```bash
suno generate "A song for Christmas" --model chirp-v6 --json
```

```json
{
  "success": true,
  "task_id": "c409f30d-4b2f-4ad9-8ae7-f394e367713d",
  "trace_id": "f9ff7920-2b74-4c69-867b-183cd41166fa",
  "data": [
    {
      "id": "15b56d7a-1ad1-4dc6-bc74-79b102caceeb",
      "title": "Room for One More Chair",
      "model": "chirp-v6",
      "audio_url": "https://cdn.acedata2.cloud/suno/15b56d7a-1ad1-4dc6-bc74-79b102caceeb.mp3",
      "state": "succeeded",
      "duration": 231.96
    },
    {
      "id": "555bf85a-907c-4573-b6f3-e816c04aabb9",
      "title": "Always Room for More",
      "model": "chirp-v6",
      "audio_url": "https://cdn.acedata2.cloud/suno/555bf85a-907c-4573-b6f3-e816c04aabb9.mp3",
      "state": "succeeded",
      "duration": 231.2
    }
  ]
}
```

This is the public music guide's V6 response excerpt (delivery fields only); your IDs and songs will differ. Open `data[].audio_url` to listen. Without `--async` this command waits for the generated songs; see the [music guide (English)](https://platform.acedata.cloud/documents/suno-audios-integration?lang=en&utm_source=pypi&utm_medium=referral&utm_campaign=evergreen) for full response fields.

## More examples

```bash
# Generate music from a prompt
suno generate "A happy birthday song with acoustic guitar"

# Generate with custom lyrics
suno custom -l "[Verse]\nHello world\n[Chorus]\nLa la la" -t "Hello" -s "pop, upbeat"

# Read lyrics from a file
suno custom -l @lyrics.txt -t "My Song" -s "rock, powerful"

# Generate lyrics
suno lyrics "A love song about the ocean at sunset"

# Check task status
suno task <task-id>

# Wait for completion with polling
suno wait <task-id> --interval 5

# Get MP4 video
suno mp4 <audio-id>

# List available models
suno models
```

## Commands

### Music Generation

| Command | Description |
|---------|-------------|
| `suno generate <prompt>` | Generate music from a text prompt (Inspiration Mode) |
| `suno custom` | Generate with custom lyrics, title, and style |
| `suno extend <audio_id>` | Extend an existing song from a timestamp |
| `suno cover <audio_id>` | Create a cover/remix version |
| `suno remaster <audio_id>` | Remaster a song to improve quality |
| `suno concat <audio_id>` | Merge extended segments into complete audio |
| `suno generate-persona <audio_id>` | Generate music using a saved persona |
| `suno generate-persona-vox <audio_id>` | Generate music using a persona's vocal style |
| `suno stems <audio_id>` | Separate a song into vocals + instrumental |
| `suno all-stems <audio_id>` | Separate a song into all individual stems |
| `suno replace-section <audio_id>` | Replace a time range with new content |
| `suno upload-extend <audio_id>` | Extend uploaded audio with AI continuation |
| `suno upload-cover <audio_id>` | Create a cover of uploaded audio |
| `suno mashup <id1> <id2>...` | Blend multiple songs into a mashup |
| `suno underpainting <audio_id>` | Add AI accompaniment to uploaded audio |
| `suno overpainting <audio_id>` | Add AI vocals to uploaded audio |
| `suno samples <audio_id>` | Add AI samples to uploaded audio |
| `suno inspo <audio_id>` | Generate a new song inspired by an existing audio |

### Cover with a specified voice

`cover` and `upload-cover` accept `--persona-id` to select a voice. A vocal gender preference is not a substitute for the voice ID, and no extra `vocal_gender` is needed.

Voices created by `suno voice` are private resources. To cover a song with one, create the voice, upload the source song with that voice's `persona_id`, then pass the returned `data.audio_id` and the same persona ID to `upload-cover`. Use the same service channel for voice creation, upload and cover; do not reuse an older audio ID that was not linked to this voice.

The following commands submit API requests; replace the placeholder IDs with the values returned by the preceding step:

```bash
suno voice "https://example.com/voice.mp3" --name "My Voice" --json
suno upload "https://example.com/my-song.mp3" --mode standard --persona-id "<persona_id>" --json
suno upload-cover "<data.audio_id>" --persona-id "<persona_id>" --style "jazz, smooth piano" --async --json
```

`upload --persona-id` requires a nonempty ID and supports only `--mode standard` (the default), not `enhanced`. Save the cover task ID and use `suno task` or `suno wait` with that same ID instead of resubmitting. Voice similarity depends on the reference material and generated result.

### Replace a section and review the full song

Use `--lyric` for the **local new lyrics** in the selected time range, not the whole song. For lyric edits, supply the same local text with `--prompt`; here it is lyrics, not a style or inspiration description. Existing lyric-only requests remain supported, but adding a prompt does not guarantee that the audio will sing every word.

The following submits a billable editing task. Replace the audio ID and times with your completed source song and its actual selection:

```bash
NEW_LYRICS=$'Evening winds across the quiet street\nWe sing the story where the rivers meet'
suno replace-section "<completed-audio-id>" --start 30 --end 50 \
  --lyric "$NEW_LYRICS" --prompt "$NEW_LYRICS" --model chirp-v6 --async --json
suno task "<returned-task-id>" --json
```

`--result-mode full_song` is the default: it returns two complete songs without another `concat`. After completion, inspect the task's `response.data` for the songs' `id`, `audio_url` and `duration`, then listen and select one. For manual selection before joining, use `--result-mode candidates`, choose a candidate's audio ID and run `suno concat "<candidate-audio-id>"`.

Listen to the source and use `suno timing "<completed-audio-id>"` to help select complete musical phrases. Match the new lyrics' length and rhythm to the selection. Full-song results need not match the source duration; `--duration` is only a generation option and cannot lock replacement length. Returned `lyric` is metadata, not a transcription: it may combine full lyrics when source timing is available or be empty otherwise. Neither new words in that field nor task success proves the edit was sung correctly.

For another edit, use the chosen **complete result's audio ID**, not its task ID or an unjoined candidate. Recheck its duration and time range; earlier coordinates can shift. Do not reuse the entire returned lyrics as local input. If words or duration are wrong, check the selection and the other result; retain the task ID, source audio ID, request fields and result audio for support rather than expecting more polling to change completed content.

### Processing request billing

Successful `suno lyrics` requests cost **0.08 Credits** each, even when several lyric candidates are returned. Successful `suno voice` creation costs **0.15 Credits** per request. Successful `suno stems` (`action=stems`) costs **0.56 Credits** per request, with vocals and accompaniment counted together. Failed requests are not charged; applicable consumption discounts follow the actual bill. These prices do not apply to other actions such as `all_stems` or `extract_stem`.

For `suno upload --mode enhanced`, the platform configures a **0.06-Credit reservation** per request. This is not the final upload charge and does not apply to standard uploads.

### Audio and persona availability precheck

Use the song's `audio_id` from a completed Suno task, not its `task_id`. To check a voice instead, pass `--persona-id` from voice creation, using the original application and caller on a creation channel that supports persona checks. Supply exactly one UUID. Both checks call authenticated `POST /suno/availability` synchronously, currently consume no Credits, and do not submit a generation or poll a task.

```bash
suno availability 33333333-3333-4333-8333-333333333333 --json
```

```json
{
  "success": true,
  "task_id": "11111111-1111-4111-8111-111111111111",
  "trace_id": "22222222-2222-4222-8222-222222222222",
  "data": {"id": "33333333-3333-4333-8333-333333333333", "available": true}
}
```

```bash
suno availability --persona-id 33333333-3333-4333-8333-333333333333 --json
```

```json
{
  "success": true,
  "task_id": "11111111-1111-4111-8111-111111111111",
  "trace_id": "22222222-2222-4222-8222-222222222222",
  "data": {"id": "33333333-3333-4333-8333-333333333333", "available": true}
}
```

These are the public guide's example responses; replace its resource UUID with your own. `available: true` is positive evidence, not a guarantee of later generation. A verified private clone whose associated account is offline can return HTTP 200 with `available: false`; recheck later. Unknown availability, including unverifiable ownership or an offline public singer-style creation account, returns `503 availability_unknown`, not false. Song checks still return true only when availability is confirmed.

Invalid or conflicting IDs are rejected locally. Authentication, rate-limit and service errors exit nonzero without automatic retries. Keep returned task/trace IDs for support. `--json` preserves the full successful response; otherwise only `data` is printed. See the [availability guide (English)](https://platform.acedata.cloud/documents/suno-availability-integration?lang=en&utm_source=pypi&utm_medium=referral&utm_campaign=evergreen).

### Audio generation and processing failures

An `audio_id` identifies reference music for operations such as cover, extend and stem separation. A downloadable audio file does not guarantee that its ID remains available for further processing.

| HTTP status | Error code | Meaning |
|-------------|------------|---------|
| 500 | `api_error` | `the account may have been offline` |
| 500 | `suno_processing_unavailable` | Music processing is unavailable. |
| 500 | `suno_model_unavailable` | The selected model is unavailable for this operation. |
| 500 | `suno_processing_failed` | Music processing returned no audio. |

The optional boolean `error.retryable` describes the public operation: `true` permits a later retry with the same parameters, `false` means not to retry unchanged, and an absent field is not permission to resend based on HTTP status or error text. Retry success is billed normally. The CLI displays the error and exits nonzero without automatic retries. If acceptance or delivery is uncertain, query the original `task_id` instead of generating again; retain its `trace_id` for support. A working download link does not prove that processing will succeed.

### Lyrics

| Command | Description |
|---------|-------------|
| `suno lyrics <prompt>` | Generate song lyrics from a prompt |
| `suno mashup-lyrics` | Generate mashup lyrics from two sources |
| `suno optimize-style <prompt>` | Optimize a style description |

### Media Conversion

| Command | Description |
|---------|-------------|
| `suno mp4 <audio_id>` | Get MP4 video version |
| `suno wav <audio_id>` | Get lossless WAV format |
| `suno midi <audio_id>` | Get MIDI data |
| `suno timing <audio_id>` | Get timing/subtitle data |
| `suno vocals <audio_id>` | Extract a VOX voice segment (under 30 seconds) |

For MIDI, first run `suno all-stems` on a completed song and wait for that task to finish. Select the desired track's `data[].id` (or `response.data[].id` in a task query), then pass that track ID to `suno midi`, not the original song ID. See the [MIDI guide (English)](https://platform.acedata.cloud/documents/suno-midi-integration?lang=en&utm_source=pypi&utm_medium=referral&utm_campaign=evergreen).

`vocals` extracts a VOX voice segment, not a full-song stem: provide `--vocal-start` and `--vocal-end` in source-song seconds, with `0 <= start < end` and a duration strictly under 30 seconds. Use `data.id` as the `--vox-audio-id` for `suno persona`, together with the original song ID and the same time range. Use `stems` for full-song vocal separation. See the [VOX guide (English)](https://platform.acedata.cloud/documents/suno-vox-integration?lang=en&utm_source=pypi&utm_medium=referral&utm_campaign=evergreen).

### Task Management

| Command | Description |
|---------|-------------|
| `suno task <task_id>` | Query a single task status |
| `suno tasks <id1> <id2>...` | Query multiple tasks at once |
| `suno wait <task_id>` | Wait for task completion with polling |

Task queries can return HTTP 200 while a generation is pending or has failed. Wait for a nonempty `finished_at`, then inspect `response.success`; failed-task details are in `response.error`. `suno wait` keeps querying the same ID while pending and exits nonzero on a failed task, without submitting another generation. See the [task guide (English)](https://platform.acedata.cloud/documents/suno-tasks-integration?lang=en&utm_source=pypi&utm_medium=referral&utm_campaign=evergreen).

### Custom Models

| Command | Description |
|---------|-------------|
| `suno custom-model-create` | Train a model from 6–24 authorized audio URLs |
| `suno custom-model <model_id>` | Retrieve a custom model |
| `suno custom-models` | List custom models for the current application |
| `suno custom-model-generate <model_id>` | Generate a song with a ready custom model |
| `suno custom-model-delete <model_id>` | Archive a custom model |

### Utilities

| Command | Description |
|---------|-------------|
| `suno persona <audio_id>` | Create a saved voice style |
| `suno personas` | List saved voice styles |
| `suno persona-delete <persona_id>` | Delete a saved voice style |
| `suno voice <audio_url>` | Create a voice style from an external voice recording |
| `suno upload <audio_url>` | Upload external audio for processing |
| `suno availability [audio_id] [--persona-id <uuid>]` | Check exactly one song or persona synchronously |
| `suno models` | List available Suno models |
| `suno actions` | List available API actions |
| `suno lyric-format` | Show lyrics formatting guide |
| `suno config` | Show current configuration |

`suno personas --user-id <user_id>` (`GET /suno/persona`) and
`suno persona-delete <persona_id>` (`DELETE /suno/persona`) are free of charge.
They still require an API token, but no additional billing-exemption header.
Creating a persona with `suno persona <audio_id> --name "My Voice"`
(`POST /suno/persona`) remains billed according to the API pricing rules.

## Global Options

```
--token TEXT    API token (or set ACEDATACLOUD_API_TOKEN env var)
--version       Show version
--help          Show help message
```

Most commands support:

```
--json          Output raw JSON (for piping/scripting)
--model TEXT    Suno model version (default: chirp-v6)
```

`remaster` is the exception to the model default: it omits `model` unless you explicitly pass `--model`, so the API can remaster from the source audio. Use `--variation-category subtle|normal|high` to control remaster strength (API default: `normal`). The response may omit `model`; use the returned audio IDs and URLs. If it times out, query the original task ID and retain its trace ID instead of resubmitting. See the [remaster procedure in the music guide (English)](https://platform.acedata.cloud/documents/suno-audios-integration?lang=en&utm_source=pypi&utm_medium=referral&utm_campaign=evergreen).

The `generate` and `custom` commands also support:

```
--duration INT  Target track length in seconds
```

`--negative-style` maps to the API's `negative_tags` field for custom generation (`suno custom`, which sends `custom: true`) and is also supported by `replace-section`. There is currently no fixed character limit for this field, but overly long input may still fail; keep it concise. The option on `suno generate` is preserved, but that command does not enable custom mode.

```bash
suno custom -l @lyrics.txt -t "My Song" -s "pop, upbeat" --negative-style "metal, harsh vocals"
```

### Processing boundaries and Inspo controls

`extend` and `upload-extend` require a positive `--continue-at`; fractional seconds
such as `30.792` are preserved. Lyrics guide only the new segment after that
boundary, not the earlier song. `samples --end` is required and must exceed
`--start` (default: 0). Replacement start/end are required, start is nonnegative,
and end must exceed start. End times must not exceed the source duration.

`inspo` accepts 1–4 `--audio-url` references without requiring a positional audio
ID. It supports `--instrumental`, `--persona-id`, `--custom` and `--lyric-prompt`;
auto-lyrics apply when custom mode has no lyrics. Use only authorized references.
Persona IDs identify voices, not songs. Persona-based generation and covers use
the voice ID; extension does not use an extra persona ID. Inspo/mashup voice
support depends on the selected service channel.

```bash
suno extend <audio-id> --continue-at 30.792 --lyric "[Verse] New lyrics"
suno replace-section <audio-id> --start 0 --end 10.5 --negative-style "metal"
suno inspo --audio-url https://example.com/authorized.mp3 --instrumental --async --json
```

`duration` is used only by the API's `generate` action (including the CLI's
`generate` and `custom` commands), is an integer from 10–360 seconds, and remains
a target rather than guaranteed output length. For `all-stems`, playable URLs
while processing do not mean every stem is complete; wait for the successful
terminal task outcome before using the complete set.

## Scripting & Piping

The `--json` flag outputs machine-readable JSON suitable for piping:

```bash
# Generate and extract task ID
TASK_ID=$(suno generate "rock song" --json | jq -r '.task_id')

# Wait for completion and get audio URL
suno wait $TASK_ID --json | jq -r '.data[0].audio_url'

# Batch generate from a file of prompts
while IFS= read -r prompt; do
  suno generate "$prompt" --json >> results.jsonl
done < prompts.txt
```

## Available Models

Pass the model ID with `--model`, for example `suno generate "A piano duet at dawn" --model chirp-v6.1-wild --async --json`. Use `suno models` to see the choices supported by your installed CLI.

| Model | Use |
|-------|-----|
| `chirp-v6` | General song generation and editing (default) |
| `chirp-v6-wild` | Experimental styles and arrangements |
| `chirp-v6-mini` | Fast creative iteration |
| `chirp-v6.1` | Clearer vocals and more control over the arrangement |
| `chirp-v6.1-wild` | Explore variations in style and instrumentation |

Existing integrations can still use `chirp-v5-5`, `chirp-v5`, `chirp-v4-5-plus`, `chirp-v4-5`, `chirp-v4`, `chirp-v3-5` and `chirp-v3-0` at their original rates. These are legacy identifiers, not recommended choices for new integrations.

V6 custom mode accepts lyrics up to 5000 characters, style up to 1000 and title up to 100. Inspiration-mode prompts are limited to 500 characters. Actual song length comes from `data[].duration`; a requested duration is not a guarantee.

## Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `ACEDATACLOUD_API_TOKEN` | API token from AceDataCloud | *Required* |
| `ACEDATACLOUD_API_BASE_URL` | API base URL | `https://api.acedata.cloud` |
| `SUNO_DEFAULT_MODEL` | Default model | `chirp-v6` |
| `SUNO_REQUEST_TIMEOUT` | Timeout in seconds | `1800` |

## Development

### Setup Development Environment

```bash
# Clone repository
git clone https://github.com/AceDataCloud/SunoCli.git
cd SunoCli

# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # or `.venv\Scripts\activate` on Windows

# Install with dev dependencies
pip install -e ".[dev,test]"
```

### Run Tests

```bash
# Run unit tests
pytest

# Run with coverage
pytest --cov=suno_cli

# Run integration tests (requires API token)
pytest tests/test_integration.py -m integration
```

### Code Quality

```bash
# Format code
ruff format .

# Lint code
ruff check .

# Type check
mypy suno_cli
```

### Build & Publish

```bash
# Install build dependencies
pip install -e ".[release]"

# Build package
python -m build

# Upload to PyPI
twine upload dist/*
```

## Docker

```bash
# Pull the image
docker pull ghcr.io/acedatacloud/suno-cli:latest

# Run a command
docker run --rm -e ACEDATACLOUD_API_TOKEN=your_token \
  ghcr.io/acedatacloud/suno-cli generate "A happy song"

# Or use docker-compose
docker compose run --rm suno-cli generate "A happy song"
```

## Project Structure

```
SunoCli/
├── suno_cli/               # Main package
│   ├── __init__.py
│   ├── __main__.py        # python -m suno_cli entry point
│   ├── main.py            # CLI entry point
│   ├── core/              # Core modules
│   │   ├── client.py      # HTTP client for Suno API
│   │   ├── config.py      # Configuration management
│   │   ├── exceptions.py  # Custom exceptions
│   │   └── output.py      # Rich terminal formatting
│   └── commands/          # CLI command groups
│       ├── generate.py    # Music generation commands (12 commands)
│       ├── lyrics.py      # Lyrics & style commands
│       ├── media.py       # Media conversion commands
│       ├── persona.py     # Persona & upload commands
│       ├── task.py        # Task management commands
│       └── info.py        # Info & utility commands
├── tests/                  # Test suite (80+ tests)
├── .github/workflows/      # CI/CD (lint, test, publish to PyPI)
├── Dockerfile             # Container image
├── deploy/                # Kubernetes deployment configs
├── .env.example           # Environment template
├── pyproject.toml         # Project configuration
└── README.md
```

## Suno CLI vs MCP Suno

| Feature | Suno CLI | MCP Suno |
|---------|----------|----------|
| Interface | Terminal commands | MCP protocol |
| Usage | Direct shell, scripts, CI/CD | Claude, VS Code, MCP clients |
| Output | Rich tables / JSON | Structured MCP responses |
| Automation | Shell scripts, piping | AI agent workflows |
| Install | `pip install suno-cli` | `pip install mcp-suno` |

Both tools use the same AceDataCloud API and share the same API token.

## API Reference

This tool wraps the [AceDataCloud Suno API](https://platform.acedata.cloud/documents/4da95d9d-7722-4a72-857d-bf6be86036e9?utm_source=pypi&utm_medium=referral&utm_campaign=evergreen):

- [Suno Audios API](https://platform.acedata.cloud/documents/4da95d9d-7722-4a72-857d-bf6be86036e9?utm_source=pypi&utm_medium=referral&utm_campaign=evergreen) — Music generation
- [Suno Lyrics API](https://platform.acedata.cloud/documents/514d82dc-f7ab-4638-9f21-8b9275916b08?utm_source=pypi&utm_medium=referral&utm_campaign=evergreen) — Lyrics generation
- [Suno Tasks API](https://platform.acedata.cloud/documents/b0dd9823-0e01-4c75-af83-5a6e2e05bfed?utm_source=pypi&utm_medium=referral&utm_campaign=evergreen) — Task queries
- [Suno Persona API](https://platform.acedata.cloud/documents/78bb6c62-6ce0-490f-a7df-e89d80ec0583?utm_source=pypi&utm_medium=referral&utm_campaign=evergreen) — Persona management

## Contributing

Contributions are welcome! Please:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing`)
5. Open a Pull Request

## License

MIT License - see [LICENSE](https://github.com/AceDataCloud/Clis/blob/main/suno/LICENSE) for details.

## Links

- [AceDataCloud Platform](https://platform.acedata.cloud/?utm_source=pypi&utm_medium=referral&utm_campaign=evergreen)
- [MCP Suno](https://github.com/AceDataCloud/SunoMCP) — MCP server version
- [Suno Official](https://suno.ai/)

---

Made with ❤️ by [AceDataCloud](https://platform.acedata.cloud/?utm_source=pypi&utm_medium=referral&utm_campaign=evergreen)
