"""Media conversion commands."""

from uuid import UUID

import click

from suno_cli.core.client import get_client
from suno_cli.core.exceptions import SunoError
from suno_cli.core.output import print_error, print_json, print_success


def _get_first_file_url(result: dict, *keys: str) -> str:
    data = result.get("data", {})
    if isinstance(data, list):
        data = data[0] if data else {}
    if isinstance(data, dict):
        for key in keys:
            value = data.get(key)
            if value:
                return str(value)
    return ""


@click.command()
@click.argument("audio_id")
@click.option("--json", "output_json", is_flag=True, help="Output raw JSON.")
@click.pass_context
def mp4(ctx: click.Context, audio_id: str, output_json: bool) -> None:
    """Get an MP4 video version of a generated song.

    AUDIO_ID is the ID of the song.
    """
    client = get_client(ctx.obj.get("token"))
    try:
        result = client.get_mp4(audio_id=audio_id)
        if output_json:
            print_json(result)
        else:
            url = result.get("data", {}).get("video_url", "")
            if url:
                print_success(f"MP4 URL: {url}")
            else:
                print_json(result)
    except SunoError as e:
        print_error(e.message)
        raise SystemExit(1) from e


@click.command()
@click.argument("audio_id")
@click.option("--callback-url", default=None, help="Webhook callback URL.")
@click.option(
    "--async",
    "async_mode",
    is_flag=True,
    default=False,
    help="Submit asynchronously; returns a task_id to poll instead of waiting.",
)
@click.option("--json", "output_json", is_flag=True, help="Output raw JSON.")
@click.pass_context
def mp3(
    ctx: click.Context, audio_id: str, callback_url: str | None, async_mode: bool, output_json: bool
) -> None:
    """Get an MP3 audio version of a generated song.

    AUDIO_ID is the ID of the song.
    """
    client = get_client(ctx.obj.get("token"))
    try:
        result = client.get_mp3(
            audio_id=audio_id, callback_url=callback_url, **({"async": True} if async_mode else {})
        )
        if output_json:
            print_json(result)
        else:
            url = _get_first_file_url(result, "file_url", "audio_url")
            if url:
                print_success(f"MP3 URL: {url}")
            else:
                print_json(result)
    except SunoError as e:
        print_error(e.message)
        raise SystemExit(1) from e


@click.command()
@click.argument("audio_id")
@click.option("--callback-url", default=None, help="Webhook callback URL.")
@click.option(
    "--async",
    "async_mode",
    is_flag=True,
    default=False,
    help="Submit asynchronously; returns a task_id to poll instead of waiting.",
)
@click.option("--json", "output_json", is_flag=True, help="Output raw JSON.")
@click.pass_context
def wav(
    ctx: click.Context, audio_id: str, callback_url: str | None, async_mode: bool, output_json: bool
) -> None:
    """Get lossless WAV format of a generated song.

    AUDIO_ID is the ID of the song.
    """
    client = get_client(ctx.obj.get("token"))
    try:
        result = client.get_wav(
            audio_id=audio_id, callback_url=callback_url, **({"async": True} if async_mode else {})
        )
        if output_json:
            print_json(result)
        else:
            url = _get_first_file_url(result, "file_url", "audio_url")
            if url:
                print_success(f"WAV URL: {url}")
            else:
                print_json(result)
    except SunoError as e:
        print_error(e.message)
        raise SystemExit(1) from e


@click.command()
@click.argument("audio_id")
@click.option("--callback-url", default=None, help="Webhook callback URL.")
@click.option(
    "--async",
    "async_mode",
    is_flag=True,
    default=False,
    help="Submit asynchronously; returns a task_id to poll instead of waiting.",
)
@click.option("--json", "output_json", is_flag=True, help="Output raw JSON.")
@click.pass_context
def midi(
    ctx: click.Context, audio_id: str, callback_url: str | None, async_mode: bool, output_json: bool
) -> None:
    """Get MIDI data from a separated instrument track.

    AUDIO_ID is the selected track's data[].id from a completed all-stems task.
    """
    client = get_client(ctx.obj.get("token"))
    try:
        result = client.get_midi(
            audio_id=audio_id, callback_url=callback_url, **({"async": True} if async_mode else {})
        )
        if output_json:
            print_json(result)
        else:
            url = _get_first_file_url(result, "file_url", "midi_url")
            if url:
                print_success(f"MIDI URL: {url}")
            else:
                print_json(result)
    except SunoError as e:
        print_error(e.message)
        raise SystemExit(1) from e


@click.command(
    epilog=(
        "AUDIO_ID is the song UUID from a completed Suno task, not the task ID. "
        "Success provides positive evidence, not a guarantee of later processing. "
        "Alternatively, use --persona-id with the original application and caller on a "
        "creation channel that supports persona checks. A verified private clone can be "
        "unavailable (false); unknown availability is an error, never false."
    )
)
@click.argument("audio_id", type=click.UUID, required=False)
@click.option("--persona-id", type=click.UUID, help="Check a voice instead of a song.")
@click.option("--json", "output_json", is_flag=True, help="Output raw JSON.")
@click.pass_context
def availability(
    ctx: click.Context, audio_id: UUID | None, persona_id: UUID | None, output_json: bool
) -> None:
    """Check audio or persona availability synchronously."""
    if (audio_id is None) == (persona_id is None):
        raise click.UsageError("Provide either AUDIO_ID or --persona-id, not both.")
    client = get_client(ctx.obj.get("token"))
    try:
        result = client.check_availability(
            audio_id=str(audio_id) if audio_id is not None else None,
            persona_id=str(persona_id) if persona_id is not None else None,
        )
        print_json(result if output_json else result["data"])
    except SunoError as e:
        print_error(e.message)
        raise SystemExit(1) from e


@click.command()
@click.argument("audio_id")
@click.option("--json", "output_json", is_flag=True, help="Output raw JSON.")
@click.pass_context
def timing(ctx: click.Context, audio_id: str, output_json: bool) -> None:
    """Get timing and subtitle data for a generated song.

    AUDIO_ID is the ID of the song.
    """
    client = get_client(ctx.obj.get("token"))
    try:
        result = client.get_timing(audio_id=audio_id)
        if output_json:
            print_json(result)
        else:
            print_json(result.get("data", result))
    except SunoError as e:
        print_error(e.message)
        raise SystemExit(1) from e


@click.command("vocals")
@click.argument("audio_id")
@click.option(
    "--vocal-start",
    type=click.FloatRange(min=0),
    required=True,
    help="Start time of the vocal in the audio (seconds).",
)
@click.option(
    "--vocal-end",
    type=click.FloatRange(min=0, min_open=True),
    required=True,
    help="End time of the vocal in the audio (seconds).",
)
@click.option("--callback-url", default=None, help="Webhook callback URL.")
@click.option(
    "--async",
    "async_mode",
    is_flag=True,
    default=False,
    help="Submit asynchronously; returns a task_id to poll instead of waiting.",
)
@click.option("--json", "output_json", is_flag=True, help="Output raw JSON.")
@click.pass_context
def extract_vocals(
    ctx: click.Context,
    audio_id: str,
    vocal_start: float,
    vocal_end: float,
    callback_url: str | None,
    async_mode: bool,
    output_json: bool,
) -> None:
    """Extract a VOX voice segment shorter than 30 seconds.

    AUDIO_ID is the original song ID; times are relative to its start.
    """
    if vocal_end <= vocal_start:
        raise click.BadParameter("--vocal-end must be greater than --vocal-start.")
    if vocal_end - vocal_start >= 30:
        raise click.BadParameter("The vocal segment must be shorter than 30 seconds.")
    client = get_client(ctx.obj.get("token"))
    try:
        result = client.get_vox(
            audio_id=audio_id,
            vocal_start=vocal_start,
            vocal_end=vocal_end,
            callback_url=callback_url,
            **({"async": True} if async_mode else {}),
        )
        if output_json:
            print_json(result)
        else:
            url = _get_first_file_url(result, "vocal_audio_url", "audio_url")
            if url:
                print_success(f"Vocals URL: {url}")
            else:
                print_json(result)
    except SunoError as e:
        print_error(e.message)
        raise SystemExit(1) from e
