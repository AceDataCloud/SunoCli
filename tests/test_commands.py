"""Tests for CLI commands."""

import json
import os
import tempfile

import pytest
import respx
from click.testing import CliRunner
from httpx import Response

from suno_cli.main import cli


@pytest.fixture
def runner() -> CliRunner:
    return CliRunner()


# ─── Version / Help ────────────────────────────────────────────────────────


class TestGlobalCommands:
    """Tests for global CLI options."""

    def test_version(self, runner):
        result = runner.invoke(cli, ["--version"])
        assert result.exit_code == 0
        assert "suno-cli" in result.output

    def test_help(self, runner):
        result = runner.invoke(cli, ["--help"])
        assert result.exit_code == 0
        assert "generate" in result.output
        assert "custom" in result.output
        assert "lyrics" in result.output
        assert "personas" in result.output
        assert "persona-delete" in result.output
        assert "voice" in result.output
        assert "availability" in result.output
        assert "custom-model-create" in result.output
        assert "custom-model-generate" in result.output
        assert "custom-model-delete" in result.output
        assert "task" in result.output
        assert "wait" in result.output

    def test_help_generate(self, runner):
        result = runner.invoke(cli, ["generate", "--help"])
        assert result.exit_code == 0
        assert "PROMPT" in result.output
        assert "--model" in result.output
        assert "--instrumental" in result.output

    def test_help_custom(self, runner):
        result = runner.invoke(cli, ["custom", "--help"])
        assert result.exit_code == 0
        assert "--lyric" in result.output
        assert "--title" in result.output
        assert "--style" in result.output

    @pytest.mark.parametrize("command", ["generate", "custom"])
    def test_negative_style_help(self, runner, command):
        result = runner.invoke(cli, [command, "--help"])
        assert result.exit_code == 0
        help_text = " ".join(result.output.split())
        assert "negative_tags; custom mode only" in help_text
        assert "No fixed character limit" in help_text
        assert "keep concise" in help_text


class TestCustomModelCommands:
    """Tests for custom music model commands."""

    @respx.mock
    def test_custom_model_create(self, runner):
        route = respx.post("https://api.acedata.cloud/suno/custom-models").mock(
            return_value=Response(200, json={"data": {"id": "model-123"}, "task_id": "task-123"})
        )
        args = [
            "--token",
            "test-token",
            "custom-model-create",
            "--name",
            "My Indie Model",
            "--callback-url",
            "https://example.com/webhook",
            "--idempotency-key",
            "create-model-123",
            "--json",
        ]
        for index in range(6):
            args.extend(["--audio-url", f"https://example.com/song-{index}.mp3"])

        result = runner.invoke(cli, args)

        assert result.exit_code == 0
        payload = json.loads(route.calls[0].request.content)
        assert payload == {
            "action": "create",
            "name": "My Indie Model",
            "audio_urls": [f"https://example.com/song-{index}.mp3" for index in range(6)],
            "callback_url": "https://example.com/webhook",
        }
        assert route.calls[0].request.headers["Idempotency-Key"] == "create-model-123"

    @pytest.mark.parametrize("count", [5, 25])
    def test_custom_model_create_validates_audio_count(self, runner, count):
        args = [
            "--token",
            "test-token",
            "custom-model-create",
            "--name",
            "My Model",
        ]
        for index in range(count):
            args.extend(["--audio-url", f"https://example.com/song-{index}.mp3"])

        result = runner.invoke(cli, args)

        assert result.exit_code != 0
        assert "between 6 and 24 times" in result.output

    @respx.mock
    def test_custom_model_retrieve(self, runner):
        route = respx.post("https://api.acedata.cloud/suno/custom-models").mock(
            return_value=Response(200, json={"data": {"id": "model-123", "status": "ready"}})
        )

        result = runner.invoke(cli, ["--token", "test-token", "custom-model", "model-123"])

        assert result.exit_code == 0
        assert json.loads(route.calls[0].request.content) == {
            "action": "retrieve",
            "id": "model-123",
        }

    @respx.mock
    def test_custom_models_retrieve_batch(self, runner):
        route = respx.post("https://api.acedata.cloud/suno/custom-models").mock(
            return_value=Response(200, json={"items": []})
        )

        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "custom-models",
                "--limit",
                "10",
                "--offset",
                "5",
                "--status",
                "ready",
            ],
        )

        assert result.exit_code == 0
        assert json.loads(route.calls[0].request.content) == {
            "action": "retrieve_batch",
            "limit": 10,
            "offset": 5,
            "status": "ready",
        }

    @respx.mock
    def test_custom_model_generate(self, runner):
        route = respx.post("https://api.acedata.cloud/suno/custom-models").mock(
            return_value=Response(200, json={"task_id": "task-123"})
        )

        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "custom-model-generate",
                "model-123",
                "--title",
                "Neon Rain",
                "--lyric",
                "[Verse]\nCity lights",
                "--style",
                "indie rock",
                "--json",
            ],
        )

        assert result.exit_code == 0
        assert json.loads(route.calls[0].request.content) == {
            "action": "generate",
            "id": "model-123",
            "title": "Neon Rain",
            "lyric": "[Verse]\nCity lights",
            "style": "indie rock",
        }

    @respx.mock
    def test_custom_model_delete_preserves_capacity_response(self, runner):
        route = respx.post("https://api.acedata.cloud/suno/custom-models").mock(
            return_value=Response(
                200,
                json={"data": {"id": "model-123", "capacity_released": False}},
            )
        )

        result = runner.invoke(
            cli,
            ["--token", "test-token", "custom-model-delete", "model-123", "--json"],
        )

        assert result.exit_code == 0
        assert json.loads(route.calls[0].request.content) == {
            "action": "delete",
            "id": "model-123",
        }
        assert json.loads(result.output)["data"]["capacity_released"] is False


# ─── Generation Commands ───────────────────────────────────────────────────


class TestGenerateCommands:
    """Tests for music generation commands."""

    @respx.mock
    def test_generate_json(self, runner, mock_audio_response):
        respx.post("https://api.acedata.cloud/suno/audios").mock(
            return_value=Response(200, json=mock_audio_response)
        )
        result = runner.invoke(cli, ["--token", "test-token", "generate", "A happy song", "--json"])
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert data["success"] is True
        assert data["task_id"] == "test-task-123"

    @respx.mock
    def test_generate_rich_output(self, runner, mock_audio_response):
        respx.post("https://api.acedata.cloud/suno/audios").mock(
            return_value=Response(200, json=mock_audio_response)
        )
        result = runner.invoke(cli, ["--token", "test-token", "generate", "A happy song"])
        assert result.exit_code == 0
        assert "test-task-123" in result.output

    @pytest.mark.parametrize(
        "model",
        [
            "chirp-v6",
            "chirp-v6-wild",
            "chirp-v6-mini",
            "chirp-v5-5",
            "chirp-v5",
            "chirp-v4-5-plus",
            "chirp-v4-5",
            "chirp-v4",
            "chirp-v3-5",
            "chirp-v3-0",
        ],
    )
    @respx.mock
    def test_generate_with_public_model(self, runner, mock_audio_response, model):
        route = respx.post("https://api.acedata.cloud/suno/audios").mock(
            return_value=Response(200, json=mock_audio_response)
        )
        result = runner.invoke(
            cli, ["--token", "test-token", "generate", "test", "--model", model, "--json"]
        )
        assert result.exit_code == 0
        assert json.loads(route.calls[0].request.content)["model"] == model

    @respx.mock
    def test_generate_instrumental(self, runner, mock_audio_response):
        respx.post("https://api.acedata.cloud/suno/audios").mock(
            return_value=Response(200, json=mock_audio_response)
        )
        result = runner.invoke(
            cli, ["--token", "test-token", "generate", "test", "--instrumental", "--json"]
        )
        assert result.exit_code == 0

    @respx.mock
    def test_generate_with_title_and_style(self, runner, mock_audio_response):
        route = respx.post("https://api.acedata.cloud/suno/audios").mock(
            return_value=Response(200, json=mock_audio_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "generate",
                "test",
                "--title",
                "My Song",
                "--style",
                "upbeat pop",
                "--json",
            ],
        )
        assert result.exit_code == 0
        request_body = json.loads(route.calls[0].request.content)
        assert request_body["title"] == "My Song"
        assert request_body["style"] == "upbeat pop"

    @respx.mock
    def test_generate_advanced_options_map_to_spec_fields(self, runner, mock_audio_response):
        route = respx.post("https://api.acedata.cloud/suno/audios").mock(
            return_value=Response(200, json=mock_audio_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "generate",
                "test",
                "--gender",
                "f",
                "--negative-style",
                "metal",
                "--style-influence",
                "0.7",
                "--audio-weight",
                "0.4",
                "--json",
            ],
        )
        assert result.exit_code == 0
        payload = json.loads(route.calls[0].request.content.decode())
        assert payload["vocal_gender"] == "f"
        assert payload["negative_tags"] == "metal"
        assert payload["style_influence"] == 0.7
        assert payload["audio_weight"] == 0.4

    @pytest.mark.parametrize("command", ["generate", "cover", "extend", "stems"])
    @pytest.mark.parametrize("output_json", [False, True])
    @pytest.mark.parametrize(
        "code,message",
        [
            ("api_error", "the account may have been offline"),
            (
                "suno_processing_unavailable",
                "Music processing is unavailable. Contact support with the trace ID.",
            ),
            (
                "suno_model_unavailable",
                "The selected model is unavailable for this operation. Contact support with the trace ID.",
            ),
            (
                "suno_processing_failed",
                "Music processing returned no audio. Contact support with the trace ID.",
            ),
        ],
    )
    @respx.mock
    def test_audio_errors_are_not_retried(
        self, runner, mock_error_response, mock_audio_response, command, output_json, code, message
    ):
        mock_error_response["error"] = {"code": code, "message": message}
        trace_id = mock_audio_response["trace_id"]
        task_id = mock_audio_response["task_id"]
        mock_error_response["trace_id"] = trace_id
        mock_error_response["task_id"] = task_id
        route = respx.post("https://api.acedata.cloud/suno/audios").mock(
            return_value=Response(500, json=mock_error_response)
        )
        args = ["--token", "test-token", command, "audio-id-1"]
        if command == "cover":
            args.extend(["--style", "jazz"])
        if command == "extend":
            args.extend(["--continue-at", "30.792"])
        if output_json:
            args.append("--json")

        result = runner.invoke(cli, args)

        assert result.exit_code == 1
        assert route.call_count == 1
        assert code in result.output
        assert trace_id in result.output
        assert task_id in result.output
        assert message in " ".join(result.output.split())

    @respx.mock
    def test_generate_lyric_prompt_sent_as_string(self, runner, mock_audio_response):
        route = respx.post("https://api.acedata.cloud/suno/audios").mock(
            return_value=Response(200, json=mock_audio_response)
        )
        lyric_prompt = '{"prompt": "winter song"}'
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "generate",
                "test",
                "--lyric-prompt",
                lyric_prompt,
                "--json",
            ],
        )
        assert result.exit_code == 0
        payload = json.loads(route.calls[0].request.content.decode())
        assert payload["lyric_prompt"] == lyric_prompt

    def test_generate_rejects_out_of_range_unit_float(self, runner):
        result = runner.invoke(
            cli,
            ["--token", "test-token", "generate", "test", "--weirdness", "1.5", "--json"],
        )
        assert result.exit_code != 0
        assert "0<=x<=1" in result.output

    def test_generate_no_token(self, runner):
        result = runner.invoke(cli, ["--token", "", "generate", "test"])
        assert result.exit_code != 0

    @respx.mock
    def test_custom_json(self, runner, mock_audio_response):
        respx.post("https://api.acedata.cloud/suno/audios").mock(
            return_value=Response(200, json=mock_audio_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "custom",
                "-l",
                "[Verse]\nHello world",
                "-t",
                "Hello",
                "-s",
                "pop",
                "--json",
            ],
        )
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert data["success"] is True

    @pytest.mark.parametrize("negative_style", ["metal", "ambient, " * 200])
    @respx.mock
    def test_custom_negative_style_uses_negative_tags_field(
        self, runner, mock_audio_response, negative_style
    ):
        route = respx.post("https://api.acedata.cloud/suno/audios").mock(
            return_value=Response(200, json=mock_audio_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "custom",
                "-l",
                "[Verse]\nHello world",
                "-t",
                "Hello",
                "-s",
                "pop",
                "--negative-style",
                negative_style,
                "--json",
            ],
        )
        assert result.exit_code == 0
        payload = json.loads(route.calls[0].request.content.decode())
        assert payload["action"] == "generate"
        assert payload["custom"] is True
        assert payload["negative_tags"] == negative_style
        assert "negative_style" not in payload

    @respx.mock
    def test_custom_lyrics_from_file(self, runner, mock_audio_response):
        respx.post("https://api.acedata.cloud/suno/audios").mock(
            return_value=Response(200, json=mock_audio_response)
        )
        with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False) as f:
            f.write("[Verse]\nHello from a file\n[Chorus]\nFile song")
            f.flush()
            try:
                result = runner.invoke(
                    cli,
                    [
                        "--token",
                        "test-token",
                        "custom",
                        "-l",
                        f"@{f.name}",
                        "-t",
                        "File Song",
                        "-s",
                        "rock",
                        "--json",
                    ],
                )
                assert result.exit_code == 0
            finally:
                os.unlink(f.name)

    def test_custom_lyrics_file_not_found(self, runner):
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "custom",
                "-l",
                "@nonexistent_file.txt",
                "-t",
                "Test",
                "-s",
                "pop",
            ],
        )
        assert result.exit_code != 0

    @respx.mock
    def test_extend(self, runner, mock_audio_response):
        respx.post("https://api.acedata.cloud/suno/audios").mock(
            return_value=Response(200, json=mock_audio_response)
        )
        result = runner.invoke(
            cli,
            ["--token", "test-token", "extend", "audio-123", "--continue-at", "120", "--json"],
        )
        assert result.exit_code == 0

    @respx.mock
    def test_extend_with_callback_and_async(self, runner, mock_audio_response):
        route = respx.post("https://api.acedata.cloud/suno/audios").mock(
            return_value=Response(200, json=mock_audio_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "extend",
                "audio-123",
                "--continue-at",
                "120",
                "--callback-url",
                "https://example.com/callback",
                "--async",
                "--json",
            ],
        )
        assert result.exit_code == 0
        payload = json.loads(route.calls.last.request.content)
        assert payload["callback_url"] == "https://example.com/callback"
        assert payload["async"] is True

    @respx.mock
    def test_cover(self, runner, mock_audio_response):
        respx.post("https://api.acedata.cloud/suno/audios").mock(
            return_value=Response(200, json=mock_audio_response)
        )
        result = runner.invoke(
            cli,
            ["--token", "test-token", "cover", "audio-123", "-s", "jazz, smooth", "--json"],
        )
        assert result.exit_code == 0

    @respx.mock
    def test_cover_with_callback_and_async(self, runner, mock_audio_response):
        route = respx.post("https://api.acedata.cloud/suno/audios").mock(
            return_value=Response(200, json=mock_audio_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "cover",
                "audio-123",
                "-s",
                "jazz, smooth",
                "--callback-url",
                "https://example.com/callback",
                "--async",
                "--json",
            ],
        )
        assert result.exit_code == 0
        payload = json.loads(route.calls.last.request.content)
        assert payload["callback_url"] == "https://example.com/callback"
        assert payload["async"] is True

    @pytest.mark.parametrize("command", ["cover", "upload-cover"])
    @pytest.mark.parametrize("persona_id", [None, "voice-persona-789"])
    @respx.mock
    def test_cover_persona_payload(self, runner, mock_audio_response, command, persona_id):
        route = respx.post("https://api.acedata.cloud/suno/audios").mock(
            return_value=Response(200, json=mock_audio_response)
        )
        args = [
            "--token",
            "test-token",
            command,
            "audio-123",
            "--style",
            "jazz",
            "--audio-weight",
            "0",
            "--callback-url",
            "https://example.com/callback",
            "--async",
            "--json",
        ]
        if persona_id is not None:
            args += ["--persona-id", persona_id]

        result = runner.invoke(cli, args)

        assert result.exit_code == 0, result.output
        payload = json.loads(route.calls.last.request.content)
        assert payload["action"] == command.replace("-", "_")
        assert payload["audio_id"] == "audio-123"
        assert payload["style"] == "jazz"
        assert payload["audio_weight"] == 0
        assert payload["async"] is True
        assert payload["callback_url"] == "https://example.com/callback"
        assert "vocal_gender" not in payload
        if persona_id is None:
            assert "persona_id" not in payload
        else:
            assert payload["persona_id"] == persona_id
        assert json.loads(result.output) == mock_audio_response

    @respx.mock
    def test_remaster(self, runner, mock_audio_response):
        route = respx.post("https://api.acedata.cloud/suno/audios").mock(
            return_value=Response(200, json=mock_audio_response)
        )
        result = runner.invoke(cli, ["--token", "test-token", "remaster", "audio-123", "--json"])
        assert result.exit_code == 0
        assert json.loads(route.calls[0].request.content) == {
            "action": "remaster",
            "audio_id": "audio-123",
        }
        assert json.loads(result.output) == mock_audio_response

    @pytest.mark.parametrize("variation", ["subtle", "normal", "high"])
    @respx.mock
    def test_remaster_variation(self, runner, mock_audio_response, variation):
        route = respx.post("https://api.acedata.cloud/suno/audios").mock(
            return_value=Response(200, json=mock_audio_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "remaster",
                "audio-123",
                "--variation-category",
                variation,
                "--async",
                "--callback-url",
                "https://example.com/callback",
                "--json",
            ],
        )
        assert result.exit_code == 0
        assert json.loads(route.calls[0].request.content) == {
            "action": "remaster",
            "audio_id": "audio-123",
            "variation_category": variation,
            "async": True,
            "callback_url": "https://example.com/callback",
        }

    @respx.mock
    def test_remaster_invalid_variation(self, runner):
        result = runner.invoke(cli, ["remaster", "audio-123", "--variation-category", "extreme"])
        assert result.exit_code == 2
        assert not respx.calls

    @respx.mock
    def test_concat(self, runner, mock_audio_response):
        respx.post("https://api.acedata.cloud/suno/audios").mock(
            return_value=Response(200, json=mock_audio_response)
        )
        result = runner.invoke(cli, ["--token", "test-token", "concat", "audio-123", "--json"])
        assert result.exit_code == 0

    @respx.mock
    def test_generate_persona(self, runner, mock_audio_response):
        respx.post("https://api.acedata.cloud/suno/audios").mock(
            return_value=Response(200, json=mock_audio_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "generate-persona",
                "audio-123",
                "--persona-id",
                "persona-456",
                "-p",
                "A rock ballad",
                "--json",
            ],
        )
        assert result.exit_code == 0

    @respx.mock
    def test_stems(self, runner, mock_audio_response):
        respx.post("https://api.acedata.cloud/suno/audios").mock(
            return_value=Response(200, json=mock_audio_response)
        )
        result = runner.invoke(cli, ["--token", "test-token", "stems", "audio-123", "--json"])
        assert result.exit_code == 0

    @respx.mock
    def test_replace_section(self, runner, mock_audio_response):
        route = respx.post("https://api.acedata.cloud/suno/audios").mock(
            return_value=Response(200, json=mock_audio_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "replace-section",
                "audio-123",
                "--start",
                "30",
                "--end",
                "60",
                "--result-mode",
                "candidates",
                "-l",
                "[Chorus]\nNew lyrics",
                "-s",
                "rock",
                "--json",
            ],
        )
        assert result.exit_code == 0
        payload = json.loads(route.calls[0].request.content.decode())
        assert payload["replace_section_result_mode"] == "candidates"
        assert payload["lyric"] == "[Chorus]\nNew lyrics"
        assert payload["custom"] is True
        assert "prompt" not in payload

    @pytest.mark.parametrize("result_mode", ["full_song", "candidates"])
    @pytest.mark.parametrize("with_lyric", [False, True])
    @respx.mock
    def test_replace_section_local_prompt(
        self, runner, mock_audio_response, result_mode, with_lyric
    ):
        route = respx.post("https://api.acedata.cloud/suno/audios").mock(
            return_value=Response(200, json=mock_audio_response)
        )
        local_lyrics = (
            "Evening winds across the quiet street\nWe sing the story where the rivers meet"
        )
        options = ["--lyric", local_lyrics] if with_lyric else []
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "replace-section",
                "completed-audio-id",
                "--start",
                "30.5",
                "--end",
                "50",
                "--result-mode",
                result_mode,
                "--prompt",
                local_lyrics,
                "--async",
                "--json",
                *options,
            ],
        )
        assert result.exit_code == 0, result.output
        assert len(respx.calls) == 1
        body = json.loads(route.calls.last.request.content)
        assert body["action"] == "replace_section"
        assert body["audio_id"] == "completed-audio-id"
        assert body["prompt"] == local_lyrics
        assert body["replace_section_start"] == 30.5
        assert body["replace_section_end"] == 50
        assert body["replace_section_result_mode"] == result_mode
        assert body["async"] is True
        if with_lyric:
            assert body["lyric"] == local_lyrics
            assert body["custom"] is True
        else:
            assert "lyric" not in body
            assert "custom" not in body

    @respx.mock
    def test_replace_section_defaults_to_full_song(self, runner, mock_audio_response):
        route = respx.post("https://api.acedata.cloud/suno/audios").mock(
            return_value=Response(200, json=mock_audio_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "replace-section",
                "audio-123",
                "--start",
                "30",
                "--end",
                "60",
                "--json",
            ],
        )
        assert result.exit_code == 0
        payload = json.loads(route.calls[0].request.content.decode())
        assert payload["replace_section_result_mode"] == "full_song"

    @respx.mock
    def test_upload_extend(self, runner, mock_audio_response):
        respx.post("https://api.acedata.cloud/suno/audios").mock(
            return_value=Response(200, json=mock_audio_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "upload-extend",
                "audio-123",
                "-l",
                "[Verse]\nNew verse",
                "--continue-at",
                "60",
                "--json",
            ],
        )
        assert result.exit_code == 0

    @respx.mock
    def test_upload_cover(self, runner, mock_audio_response):
        respx.post("https://api.acedata.cloud/suno/audios").mock(
            return_value=Response(200, json=mock_audio_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "upload-cover",
                "audio-123",
                "-s",
                "jazz, smooth piano",
                "--json",
            ],
        )
        assert result.exit_code == 0

    @respx.mock
    def test_mashup(self, runner, mock_audio_response):
        respx.post("https://api.acedata.cloud/suno/audios").mock(
            return_value=Response(200, json=mock_audio_response)
        )
        result = runner.invoke(
            cli,
            ["--token", "test-token", "mashup", "audio-1", "audio-2", "--json"],
        )
        assert result.exit_code == 0

    @respx.mock
    def test_remaster_with_model(self, runner, mock_audio_response):
        route = respx.post("https://api.acedata.cloud/suno/audios").mock(
            return_value=Response(200, json=mock_audio_response)
        )
        result = runner.invoke(
            cli,
            ["--token", "test-token", "remaster", "audio-123", "--model", "chirp-v5", "--json"],
        )
        assert result.exit_code == 0
        assert json.loads(route.calls[0].request.content)["model"] == "chirp-v5"

    @respx.mock
    def test_concat_with_callback(self, runner, mock_audio_response):
        respx.post("https://api.acedata.cloud/suno/audios").mock(
            return_value=Response(200, json=mock_audio_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "concat",
                "audio-123",
                "--callback-url",
                "https://example.com/callback",
                "--json",
            ],
        )
        assert result.exit_code == 0


# ─── Lyrics Commands ──────────────────────────────────────────────────────


class TestLyricsCommands:
    """Tests for lyrics commands."""

    @respx.mock
    def test_lyrics_json(self, runner, mock_lyrics_response):
        respx.post("https://api.acedata.cloud/suno/lyrics").mock(
            return_value=Response(200, json=mock_lyrics_response)
        )
        result = runner.invoke(cli, ["--token", "test-token", "lyrics", "A love song", "--json"])
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert data["task_id"] == "lyrics-task-123"

    @respx.mock
    def test_lyrics_rich_output(self, runner, mock_lyrics_response):
        respx.post("https://api.acedata.cloud/suno/lyrics").mock(
            return_value=Response(200, json=mock_lyrics_response)
        )
        result = runner.invoke(cli, ["--token", "test-token", "lyrics", "A love song"])
        assert result.exit_code == 0
        assert "lyrics-task-123" in result.output

    @respx.mock
    def test_mashup_lyrics(self, runner, mock_lyrics_response):
        respx.post("https://api.acedata.cloud/suno/mashup-lyrics").mock(
            return_value=Response(200, json=mock_lyrics_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "mashup-lyrics",
                "--lyrics-a",
                "verse A text",
                "--lyrics-b",
                "verse B text",
                "--json",
            ],
        )
        assert result.exit_code == 0

    @respx.mock
    def test_optimize_style(self, runner, mock_style_response):
        respx.post("https://api.acedata.cloud/suno/style").mock(
            return_value=Response(200, json=mock_style_response)
        )
        result = runner.invoke(
            cli, ["--token", "test-token", "optimize-style", "rock music", "--json"]
        )
        assert result.exit_code == 0

    @respx.mock
    def test_optimize_style_rich(self, runner, mock_style_response):
        respx.post("https://api.acedata.cloud/suno/style").mock(
            return_value=Response(200, json=mock_style_response)
        )
        result = runner.invoke(cli, ["--token", "test-token", "optimize-style", "rock music"])
        assert result.exit_code == 0
        assert "upbeat pop rock" in result.output


# ─── Media Commands ───────────────────────────────────────────────────────


class TestAvailabilityCommand:
    @pytest.mark.parametrize("output_json", [False, True])
    @respx.mock
    def test_availability(self, runner, mock_availability_response, output_json):
        audio_id = mock_availability_response["data"]["id"]
        route = respx.post("https://api.acedata.cloud/suno/availability").mock(
            return_value=Response(200, json=mock_availability_response)
        )
        args = ["--token", "test-token", "availability", audio_id]
        if output_json:
            args.append("--json")

        result = runner.invoke(cli, args)

        assert result.exit_code == 0
        assert route.call_count == 1
        request = route.calls.last.request
        assert json.loads(request.content) == {"audio_id": audio_id}
        assert request.headers["authorization"] == "Bearer test-token"
        assert json.loads(result.output) == (
            mock_availability_response if output_json else mock_availability_response["data"]
        )

    @pytest.mark.parametrize("available", [True, False])
    @pytest.mark.parametrize("output_json", [False, True])
    @respx.mock
    def test_persona_availability(self, runner, mock_availability_response, available, output_json):
        mock_availability_response["data"]["available"] = available
        persona_id = mock_availability_response["data"]["id"]
        route = respx.post("https://api.acedata.cloud/suno/availability").mock(
            return_value=Response(200, json=mock_availability_response)
        )
        args = ["--token", "test-token", "availability", "--persona-id", persona_id]
        if output_json:
            args.append("--json")
        result = runner.invoke(cli, args)
        assert result.exit_code == 0, result.output
        assert route.call_count == 1
        assert json.loads(route.calls.last.request.content) == {"persona_id": persona_id}
        assert json.loads(result.output) == (
            mock_availability_response if output_json else mock_availability_response["data"]
        )

    @pytest.mark.parametrize(
        "args",
        [
            ["--persona-id", "not-a-uuid"],
            [
                "33333333-3333-4333-8333-333333333333",
                "--persona-id",
                "33333333-3333-4333-8333-333333333333",
            ],
        ],
    )
    @respx.mock
    def test_persona_availability_rejects_invalid_input(self, runner, args):
        result = runner.invoke(cli, ["availability", *args])
        assert result.exit_code == 2
        assert not respx.calls

    @pytest.mark.parametrize("audio_id", [None, "", "not-a-uuid"])
    @respx.mock
    def test_availability_requires_uuid(self, runner, audio_id):
        args = ["availability"]
        if audio_id is not None:
            args.append(audio_id)

        result = runner.invoke(cli, args)

        assert result.exit_code == 2
        assert not respx.calls

    @respx.mock
    def test_availability_requires_token(self, runner, monkeypatch, mock_availability_response):
        from suno_cli.core.config import settings

        monkeypatch.setattr(settings, "api_token", "")
        result = runner.invoke(
            cli, ["--token", "", "availability", mock_availability_response["data"]["id"]]
        )

        assert result.exit_code == 1
        assert "API token not configured" in result.output
        assert not respx.calls

    @pytest.mark.parametrize("output_json", [False, True])
    @pytest.mark.parametrize("status", [400, 401, 429, 500, 503])
    @respx.mock
    def test_availability_errors_are_not_false_or_retried(
        self, runner, mock_availability_response, mock_error_response, status, output_json
    ):
        mock_error_response["task_id"] = mock_availability_response["task_id"]
        mock_error_response["trace_id"] = mock_availability_response["trace_id"]
        if status in (500, 503):
            mock_error_response["error"] = {
                "code": "availability_unknown",
                "message": "Audio availability could not be confirmed.",
            }
        route = respx.post("https://api.acedata.cloud/suno/availability").mock(
            return_value=Response(status, json=mock_error_response)
        )
        args = ["--token", "test-token", "availability", mock_availability_response["data"]["id"]]
        if output_json:
            args.append("--json")

        result = runner.invoke(cli, args)

        assert result.exit_code == 1
        assert route.call_count == 1
        assert '"available": false' not in result.output
        if status == 401:
            assert "Invalid API token" in result.output
        else:
            assert mock_error_response["error"]["code"] in result.output
            compact_output = "".join(result.output.split())
            assert mock_error_response["task_id"] in compact_output
            assert mock_error_response["trace_id"] in compact_output

    def test_help(self, runner):
        result = runner.invoke(cli, ["availability", "--help"])

        assert result.exit_code == 0
        text = " ".join(result.output.split())
        assert "not the task ID" in text
        assert "not a guarantee" in text
        assert "never false" in text
        assert "--json" in text
        assert "--async" not in text
        assert "--callback-url" not in text


class TestMediaCommands:
    """Tests for media conversion commands."""

    @respx.mock
    def test_mp4(self, runner, mock_media_response):
        respx.post("https://api.acedata.cloud/suno/mp4").mock(
            return_value=Response(200, json=mock_media_response)
        )
        result = runner.invoke(cli, ["--token", "test-token", "mp4", "audio-123"])
        assert result.exit_code == 0
        assert "video_url" in result.output or "mp4" in result.output.lower()

    @respx.mock
    def test_mp3(self, runner):
        respx.post("https://api.acedata.cloud/suno/mp3").mock(
            return_value=Response(
                200,
                json={
                    "success": True,
                    "data": [{"file_url": "https://cdn1.suno.ai/test-audio.mp3"}],
                },
            )
        )
        result = runner.invoke(cli, ["--token", "test-token", "mp3", "audio-123"])
        assert result.exit_code == 0
        assert "https://cdn1.suno.ai/test-audio.mp3" in result.output

    @respx.mock
    def test_wav(self, runner, mock_media_response):
        respx.post("https://api.acedata.cloud/suno/wav").mock(
            return_value=Response(200, json=mock_media_response)
        )
        result = runner.invoke(cli, ["--token", "test-token", "wav", "audio-123"])
        assert result.exit_code == 0

    @respx.mock
    def test_wav_reads_file_url_from_spec_response(self, runner):
        respx.post("https://api.acedata.cloud/suno/wav").mock(
            return_value=Response(
                200,
                json={
                    "success": True,
                    "data": [{"file_url": "https://cdn1.suno.ai/test-audio.wav"}],
                },
            )
        )
        result = runner.invoke(cli, ["--token", "test-token", "wav", "audio-123"])
        assert result.exit_code == 0
        assert "https://cdn1.suno.ai/test-audio.wav" in result.output

    @respx.mock
    def test_midi(self, runner, mock_media_response):
        respx.post("https://api.acedata.cloud/suno/midi").mock(
            return_value=Response(200, json=mock_media_response)
        )
        result = runner.invoke(cli, ["--token", "test-token", "midi", "audio-123"])
        assert result.exit_code == 0

    @respx.mock
    def test_timing(self, runner, mock_media_response):
        respx.post("https://api.acedata.cloud/suno/timing").mock(
            return_value=Response(200, json=mock_media_response)
        )
        result = runner.invoke(cli, ["--token", "test-token", "timing", "audio-123", "--json"])
        assert result.exit_code == 0

    @pytest.mark.parametrize(("start", "end"), [(10, 10), (10, 9), (0, 30), (10, 40.1)])
    @respx.mock
    def test_vocals_rejects_invalid_segment(self, runner, start, end):
        result = runner.invoke(
            cli,
            ["vocals", "audio-123", "--vocal-start", str(start), "--vocal-end", str(end)],
        )
        assert result.exit_code == 2
        assert not respx.calls

    @respx.mock
    def test_vocals_fractional_segment(self, runner, mock_media_response):
        route = respx.post("https://api.acedata.cloud/suno/vox").mock(
            return_value=Response(200, json=mock_media_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "vocals",
                "audio-123",
                "--vocal-start",
                "35.5",
                "--vocal-end",
                "65.4",
                "--json",
            ],
        )
        assert result.exit_code == 0
        payload = json.loads(route.calls[0].request.content)
        assert payload["vocal_start"] == 35.5
        assert payload["vocal_end"] == 65.4

    @respx.mock
    def test_vocals(self, runner, mock_media_response):
        respx.post("https://api.acedata.cloud/suno/vox").mock(
            return_value=Response(200, json=mock_media_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "vocals",
                "audio-123",
                "--vocal-start",
                "0",
                "--vocal-end",
                "20",
            ],
        )
        assert result.exit_code == 0

    @respx.mock
    def test_vocals_reads_vocal_audio_url_from_spec_response(self, runner):
        respx.post("https://api.acedata.cloud/suno/vox").mock(
            return_value=Response(
                200,
                json={
                    "success": True,
                    "data": {"vocal_audio_url": "https://cdn1.suno.ai/test-vocals.m4a"},
                },
            )
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "vocals",
                "audio-123",
                "--vocal-start",
                "0",
                "--vocal-end",
                "20",
            ],
        )
        assert result.exit_code == 0
        assert "https://cdn1.suno.ai/test-vocals.m4a" in result.output


# ─── Task Commands ────────────────────────────────────────────────────────


class TestTaskCommands:
    """Tests for task management commands."""

    @pytest.mark.parametrize("finished_at", [None, "absent"])
    @pytest.mark.parametrize("success", [True, False])
    @pytest.mark.parametrize("output_json", [True, False])
    @respx.mock
    def test_wait_task_outcome(self, runner, monkeypatch, finished_at, success, output_json):
        monkeypatch.setattr("suno_cli.commands.task.time.sleep", lambda _: None)
        pending = {
            "id": "task-123",
            "response": {"success": True, "data": [{"state": "running"}]},
        }
        if finished_at is None:
            pending["finished_at"] = None
        completed = {
            "id": "task-123",
            "finished_at": 1796063763.654,
            "response": {"success": success},
        }
        if not success:
            completed["response"]["error"] = {
                "code": "timeout",
                "message": "timeout while waiting for audio generation",
            }
        route = respx.post("https://api.acedata.cloud/suno/tasks").mock(
            side_effect=[Response(200, json=pending), Response(200, json=completed)]
        )
        args = ["--token", "test-token", "wait", "task-123"]
        if output_json:
            args.append("--json")
        result = runner.invoke(cli, args)
        assert result.exit_code == (0 if success else 1)
        assert route.call_count == 2
        for call in route.calls:
            assert json.loads(call.request.content) == {"action": "retrieve", "id": "task-123"}
        if output_json:
            assert json.loads(result.stdout) == completed
        if not success:
            assert "timeout while waiting for audio generation" in " ".join(result.stderr.split())

    @respx.mock
    def test_task_json(self, runner, mock_task_response):
        route = respx.post("https://api.acedata.cloud/suno/tasks").mock(
            return_value=Response(200, json=mock_task_response)
        )
        result = runner.invoke(cli, ["--token", "test-token", "task", "task-abc", "--json"])
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert data["data"][0]["id"] == "task-123"
        assert json.loads(route.calls.last.request.content) == {
            "action": "retrieve",
            "id": "task-abc",
        }

    @respx.mock
    def test_task_rich_output_accepts_spec_record(self, runner):
        respx.post("https://api.acedata.cloud/suno/tasks").mock(
            return_value=Response(
                200,
                json={
                    "id": "task-abc",
                    "type": "suno.audios",
                    "trace_id": "trace-123",
                    "request": {"id": "task-abc"},
                    "response": {"data": [{"audio_url": "https://cdn1.suno.ai/test.mp3"}]},
                    "created_at": 1714200000,
                    "finished_at": 1714200010,
                },
            )
        )
        result = runner.invoke(cli, ["--token", "test-token", "task", "task-abc"])
        assert result.exit_code == 0
        assert "task-abc" in result.output
        assert "completed" in result.output

    @respx.mock
    def test_task_rich_output(self, runner, mock_task_response):
        respx.post("https://api.acedata.cloud/suno/tasks").mock(
            return_value=Response(200, json=mock_task_response)
        )
        result = runner.invoke(cli, ["--token", "test-token", "task", "task-abc"])
        assert result.exit_code == 0
        assert "task-123" in result.output

    @respx.mock
    def test_tasks_batch(self, runner, mock_task_response):
        route = respx.post("https://api.acedata.cloud/suno/tasks").mock(
            return_value=Response(200, json=mock_task_response)
        )
        result = runner.invoke(
            cli, ["--token", "test-token", "tasks", "task-1", "task-2", "--json"]
        )
        assert result.exit_code == 0
        assert json.loads(route.calls.last.request.content) == {
            "action": "retrieve_batch",
            "ids": ["task-1", "task-2"],
        }


# ─── Persona & Upload Commands ────────────────────────────────────────────


class TestPersonaCommands:
    """Tests for persona and upload commands."""

    @pytest.mark.parametrize(
        "command,billing_note",
        [
            ("persona", "Creation is billed according to the API pricing rules."),
            ("personas", "for free; no billing-exemption header required."),
            ("persona-delete", "for free; no billing-exemption header required."),
        ],
    )
    def test_persona_billing_help(self, runner, command, billing_note):
        result = runner.invoke(cli, [command, "--help"])
        assert result.exit_code == 0
        assert billing_note in " ".join(result.output.split())

    @respx.mock
    def test_persona(self, runner, mock_persona_response):
        respx.post("https://api.acedata.cloud/suno/persona").mock(
            return_value=Response(200, json=mock_persona_response)
        )
        result = runner.invoke(
            cli, ["--token", "test-token", "persona", "audio-123", "-n", "My Voice"]
        )
        assert result.exit_code == 0
        assert "persona-id-456" in result.output

    @respx.mock
    def test_personas(self, runner, mock_persona_list_response):
        route = respx.get("https://api.acedata.cloud/suno/persona").mock(
            return_value=Response(200, json=mock_persona_list_response)
        )
        result = runner.invoke(
            cli, ["--token", "test-token", "personas", "--user-id", "user-123", "--json"]
        )
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert data["count"] == 1
        assert data["items"][0]["persona_id"] == "persona-id-456"
        assert "user_id=user-123" in str(route.calls[0].request.url)

    @respx.mock
    def test_personas_requires_user_id(self, runner):
        result = runner.invoke(cli, ["--token", "test-token", "personas", "--json"])
        assert result.exit_code != 0
        assert "Missing option '--user-id'" in result.output

    @respx.mock
    def test_persona_delete(self, runner):
        respx.delete("https://api.acedata.cloud/suno/persona").mock(
            return_value=Response(200, json={"success": True})
        )
        result = runner.invoke(cli, ["--token", "test-token", "persona-delete", "persona-id-456"])
        assert result.exit_code == 0
        assert "Persona deleted: persona-id-456" in result.output

    def test_vocals_rejects_negative_vocal_start(self, runner):
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "vocals",
                "audio-123",
                "--vocal-start",
                "-1",
                "--vocal-end",
                "30",
            ],
        )
        assert result.exit_code != 0
        assert "x>=0" in result.output

    def test_vocals_rejects_nonpositive_vocal_end(self, runner):
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "vocals",
                "audio-123",
                "--vocal-start",
                "0",
                "--vocal-end",
                "0",
            ],
        )
        assert result.exit_code != 0
        assert "x>0" in result.output

    @respx.mock
    def test_upload(self, runner, mock_upload_response):
        route = respx.post("https://api.acedata.cloud/suno/upload").mock(
            return_value=Response(200, json=mock_upload_response)
        )
        result = runner.invoke(
            cli, ["--token", "test-token", "upload", "https://example.com/audio.mp3"]
        )
        assert result.exit_code == 0
        assert "upload-id-789" in result.output
        payload = json.loads(route.calls[0].request.content.decode())
        assert payload["mode"] == "standard"
        assert "persona_id" not in payload

    @pytest.mark.parametrize("mode_args", [[], ["--mode", "standard"]])
    @respx.mock
    def test_upload_with_persona(self, runner, mock_upload_response, mode_args):
        route = respx.post("https://api.acedata.cloud/suno/upload").mock(
            return_value=Response(200, json=mock_upload_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "upload",
                "https://example.com/audio.mp3",
                *mode_args,
                "--persona-id",
                "voice-persona-789",
                "--callback-url",
                "https://example.com/callback",
                "--json",
            ],
        )

        assert result.exit_code == 0, result.output
        assert json.loads(route.calls.last.request.content) == {
            "audio_url": "https://example.com/audio.mp3",
            "mode": "standard",
            "persona_id": "voice-persona-789",
            "callback_url": "https://example.com/callback",
        }
        assert json.loads(result.output) == mock_upload_response

    @respx.mock
    def test_upload_rejects_persona_in_enhanced_mode(self, runner):
        result = runner.invoke(
            cli,
            [
                "upload",
                "https://example.com/audio.mp3",
                "--mode",
                "enhanced",
                "--name",
                "My Song",
                "--persona-id",
                "voice-persona-789",
            ],
        )

        assert result.exit_code == 2
        assert "only with --mode standard" in result.output
        assert not respx.calls

    @pytest.mark.parametrize("persona_id", ["", "   "])
    @respx.mock
    def test_upload_rejects_empty_persona(self, runner, persona_id):
        result = runner.invoke(
            cli, ["upload", "https://example.com/audio.mp3", "--persona-id", persona_id]
        )

        assert result.exit_code == 2
        assert "Invalid value for --persona-id" in result.output
        assert not respx.calls

    @respx.mock
    def test_upload_reads_audio_id_from_spec_response(self, runner):
        respx.post("https://api.acedata.cloud/suno/upload").mock(
            return_value=Response(200, json={"success": True, "data": {"audio_id": "audio-id-789"}})
        )
        result = runner.invoke(
            cli, ["--token", "test-token", "upload", "https://example.com/audio.mp3"]
        )
        assert result.exit_code == 0
        assert "audio-id-789" in result.output

    @respx.mock
    def test_upload_enhanced_mode(self, runner, mock_upload_response):
        route = respx.post("https://api.acedata.cloud/suno/upload").mock(
            return_value=Response(200, json=mock_upload_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "upload",
                "https://example.com/audio.mp3",
                "--mode",
                "enhanced",
                "--name",
                "My Song",
                "--callback-url",
                "https://example.com/callback",
            ],
        )
        assert result.exit_code == 0
        payload = json.loads(route.calls[0].request.content.decode())
        assert payload["mode"] == "enhanced"
        assert payload["name"] == "My Song"
        assert payload["callback_url"] == "https://example.com/callback"

    def test_upload_enhanced_mode_requires_name(self, runner):
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "upload",
                "https://example.com/audio.mp3",
                "--mode",
                "enhanced",
            ],
        )
        assert result.exit_code != 0
        assert "Invalid value for --name" in result.output

    def test_upload_enhanced_mode_validates_name_length(self, runner):
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "upload",
                "https://example.com/audio.mp3",
                "--mode",
                "enhanced",
                "--name",
                "x" * 101,
            ],
        )
        assert result.exit_code != 0
        assert "Invalid value for --name" in result.output

    @respx.mock
    def test_voice(self, runner, mock_voice_response):
        respx.post("https://api.acedata.cloud/suno/voices").mock(
            return_value=Response(200, json=mock_voice_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "voice",
                "https://example.com/voice.mp3",
                "--name",
                "Cloned Voice",
            ],
        )
        assert result.exit_code == 0
        assert "voice-persona-789" in result.output


# ─── Info Commands ────────────────────────────────────────────────────────


class TestInfoCommands:
    """Tests for informational commands."""

    def test_models(self, runner):
        result = runner.invoke(cli, ["models"])
        assert result.exit_code == 0
        assert "chirp-v5-5" in result.output
        assert "chirp-v5" in result.output
        assert "chirp-v4-5" in result.output
        assert "chirp-v3-0" in result.output

    def test_actions(self, runner):
        result = runner.invoke(cli, ["actions"])
        assert result.exit_code == 0
        assert "generate" in result.output
        assert "extend" in result.output
        assert "cover" in result.output
        assert "concat" in result.output
        assert "custom" not in result.output

    def test_lyric_format(self, runner):
        result = runner.invoke(cli, ["lyric-format"])
        assert result.exit_code == 0
        assert "Verse" in result.output
        assert "Chorus" in result.output
        assert "Bridge" in result.output

    def test_config(self, runner):
        result = runner.invoke(cli, ["config"])
        assert result.exit_code == 0
        assert "API Base URL" in result.output
        assert "acedata.cloud" in result.output


# ─── New Commands (API Sync) ──────────────────────────────────────────────


class TestNewGenerateCommands:
    """Tests for newly added generation commands."""

    @respx.mock
    def test_generate_persona_vox(self, runner, mock_audio_response):
        respx.post("https://api.acedata.cloud/suno/audios").mock(
            return_value=Response(200, json=mock_audio_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "generate-persona-vox",
                "audio-123",
                "--persona-id",
                "per-456",
                "-p",
                "A jazz ballad",
                "--json",
            ],
        )
        assert result.exit_code == 0

    @respx.mock
    def test_all_stems(self, runner, mock_audio_response):
        respx.post("https://api.acedata.cloud/suno/audios").mock(
            return_value=Response(200, json=mock_audio_response)
        )
        result = runner.invoke(cli, ["--token", "test-token", "all-stems", "audio-123", "--json"])
        assert result.exit_code == 0

    @respx.mock
    def test_underpainting(self, runner, mock_audio_response):
        respx.post("https://api.acedata.cloud/suno/audios").mock(
            return_value=Response(200, json=mock_audio_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "underpainting",
                "audio-123",
                "--end",
                "60",
                "--json",
            ],
        )
        assert result.exit_code == 0

    @respx.mock
    def test_overpainting(self, runner, mock_audio_response):
        respx.post("https://api.acedata.cloud/suno/audios").mock(
            return_value=Response(200, json=mock_audio_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "overpainting",
                "audio-123",
                "--start",
                "10",
                "--end",
                "60",
                "--json",
            ],
        )
        assert result.exit_code == 0

    @respx.mock
    def test_samples(self, runner, mock_audio_response):
        respx.post("https://api.acedata.cloud/suno/audios").mock(
            return_value=Response(200, json=mock_audio_response)
        )
        result = runner.invoke(
            cli,
            ["--token", "test-token", "samples", "audio-123", "--end", "30", "--json"],
        )
        assert result.exit_code == 0

    @respx.mock
    def test_generate_with_variation_category(self, runner, mock_audio_response):
        route = respx.post("https://api.acedata.cloud/suno/audios").mock(
            return_value=Response(200, json=mock_audio_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "generate",
                "A happy song",
                "--variation-category",
                "high",
                "--json",
            ],
        )
        assert result.exit_code == 0
        payload = json.loads(route.calls[0].request.content.decode())
        assert payload["variation_category"] == "high"

    @respx.mock
    def test_generate_accepts_arbitrary_gender_and_variation_category(
        self, runner, mock_audio_response
    ):
        route = respx.post("https://api.acedata.cloud/suno/audios").mock(
            return_value=Response(200, json=mock_audio_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "generate",
                "A happy song",
                "--gender",
                "alto",
                "--variation-category",
                "dynamic",
                "--json",
            ],
        )
        assert result.exit_code == 0
        payload = json.loads(route.calls[0].request.content.decode())
        assert payload["vocal_gender"] == "alto"
        assert payload["variation_category"] == "dynamic"

    @respx.mock
    def test_custom_with_advanced_params(self, runner, mock_audio_response):
        respx.post("https://api.acedata.cloud/suno/audios").mock(
            return_value=Response(200, json=mock_audio_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "custom",
                "-l",
                "[Verse]\nHello",
                "-t",
                "Hello",
                "-s",
                "pop",
                "--weirdness",
                "0.5",
                "--style-influence",
                "0.8",
                "--json",
            ],
        )
        assert result.exit_code == 0

    @respx.mock
    def test_custom_forwards_duration(self, runner, mock_audio_response):
        route = respx.post("https://api.acedata.cloud/suno/audios").mock(
            return_value=Response(200, json=mock_audio_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "custom",
                "-l",
                "[Verse]\nHello",
                "-t",
                "Hello",
                "-s",
                "pop",
                "-m",
                "chirp-v5-5",
                "--duration",
                "180",
                "--json",
            ],
        )
        assert result.exit_code == 0
        payload = json.loads(route.calls[0].request.content.decode())
        assert payload["duration"] == 180
        assert payload["action"] == "generate"
        assert payload["custom"] is True

    @respx.mock
    def test_custom_omits_duration_when_not_given(self, runner, mock_audio_response):
        route = respx.post("https://api.acedata.cloud/suno/audios").mock(
            return_value=Response(200, json=mock_audio_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "custom",
                "-l",
                "[Verse]\nHello",
                "-t",
                "Hello",
                "-s",
                "pop",
                "--json",
            ],
        )
        assert result.exit_code == 0
        payload = json.loads(route.calls[0].request.content.decode())
        assert "duration" not in payload

    @respx.mock
    def test_generate_forwards_duration(self, runner, mock_audio_response):
        route = respx.post("https://api.acedata.cloud/suno/audios").mock(
            return_value=Response(200, json=mock_audio_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "generate",
                "A happy song",
                "-m",
                "chirp-v4",
                "--duration",
                "45",
                "--json",
            ],
        )
        assert result.exit_code == 0
        payload = json.loads(route.calls[0].request.content.decode())
        # No mode or model gate on our side — the API owns those rules.
        assert payload["duration"] == 45
        assert payload["model"] == "chirp-v4"

    @respx.mock
    def test_cover_with_audio_weight(self, runner, mock_audio_response):
        respx.post("https://api.acedata.cloud/suno/audios").mock(
            return_value=Response(200, json=mock_audio_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "cover",
                "audio-123",
                "-s",
                "jazz",
                "--audio-weight",
                "0.7",
                "--json",
            ],
        )
        assert result.exit_code == 0

    @respx.mock
    def test_upload_cover_with_audio_weight(self, runner, mock_audio_response):
        respx.post("https://api.acedata.cloud/suno/audios").mock(
            return_value=Response(200, json=mock_audio_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "upload-cover",
                "audio-123",
                "-s",
                "jazz",
                "--audio-weight",
                "0.7",
                "--json",
            ],
        )
        assert result.exit_code == 0


class TestUpdatedMediaCommands:
    """Tests for updated media commands with new parameters."""

    @respx.mock
    def test_mp3_with_callback(self, runner, mock_media_response):
        route = respx.post("https://api.acedata.cloud/suno/mp3").mock(
            return_value=Response(200, json=mock_media_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "mp3",
                "audio-123",
                "--callback-url",
                "https://example.com/cb",
                "--json",
            ],
        )
        assert result.exit_code == 0
        assert json.loads(route.calls.last.request.content) == {
            "audio_id": "audio-123",
            "callback_url": "https://example.com/cb",
        }

    @respx.mock
    def test_wav_with_callback(self, runner, mock_media_response):
        respx.post("https://api.acedata.cloud/suno/wav").mock(
            return_value=Response(200, json=mock_media_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "wav",
                "audio-123",
                "--callback-url",
                "https://example.com/cb",
                "--json",
            ],
        )
        assert result.exit_code == 0

    @respx.mock
    def test_midi_with_callback(self, runner, mock_media_response):
        respx.post("https://api.acedata.cloud/suno/midi").mock(
            return_value=Response(200, json=mock_media_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "midi",
                "audio-123",
                "--callback-url",
                "https://example.com/cb",
                "--json",
            ],
        )
        assert result.exit_code == 0

    @respx.mock
    def test_vocals_with_time_range(self, runner, mock_media_response):
        respx.post("https://api.acedata.cloud/suno/vox").mock(
            return_value=Response(200, json=mock_media_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "vocals",
                "audio-123",
                "--vocal-start",
                "10",
                "--vocal-end",
                "20",
                "--json",
            ],
        )
        assert result.exit_code == 0

    @respx.mock
    def test_vocals_with_callback(self, runner, mock_media_response):
        respx.post("https://api.acedata.cloud/suno/vox").mock(
            return_value=Response(200, json=mock_media_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "vocals",
                "audio-123",
                "--vocal-start",
                "10",
                "--vocal-end",
                "20",
                "--callback-url",
                "https://example.com/cb",
                "--json",
            ],
        )
        assert result.exit_code == 0


class TestUpdatedPersonaCommand:
    """Tests for updated persona command with new parameters."""

    @respx.mock
    def test_persona_with_vox_audio_id(self, runner, mock_persona_response):
        respx.post("https://api.acedata.cloud/suno/persona").mock(
            return_value=Response(200, json=mock_persona_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "persona",
                "audio-123",
                "--name",
                "My Voice",
                "--vox-audio-id",
                "vox-456",
                "--json",
            ],
        )
        assert result.exit_code == 0

    @respx.mock
    def test_persona_with_time_range(self, runner, mock_persona_response):
        respx.post("https://api.acedata.cloud/suno/persona").mock(
            return_value=Response(200, json=mock_persona_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "persona",
                "audio-123",
                "--name",
                "My Voice",
                "--vocal-start",
                "5",
                "--vocal-end",
                "30",
                "--description",
                "Smooth male voice",
                "--json",
            ],
        )
        assert result.exit_code == 0


class TestInspoAndNewOptions:
    """Tests for inspo command and new generate options."""

    @respx.mock
    def test_inspo_controls_without_audio_id(self, runner, mock_audio_response):
        route = respx.post("https://api.acedata.cloud/suno/audios").mock(
            return_value=Response(200, json=mock_audio_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "inspo",
                "--audio-url",
                "https://example.com/authorized.mp3",
                "--instrumental",
                "--persona-id",
                "voice-123",
                "--custom",
                "--lyric-prompt",
                "A song about the sea",
                "--json",
            ],
        )
        assert result.exit_code == 0, result.output
        body = json.loads(route.calls.last.request.content)
        assert "audio_id" not in body
        assert body["audio_urls"] == ["https://example.com/authorized.mp3"]
        assert body["instrumental"] is True
        assert body["persona_id"] == "voice-123"
        assert body["custom"] is True
        assert body["lyric_prompt"] == "A song about the sea"

    @pytest.mark.parametrize("command", ["extend", "upload-extend"])
    @respx.mock
    def test_fractional_extension_boundary(self, runner, mock_audio_response, command):
        route = respx.post("https://api.acedata.cloud/suno/audios").mock(
            return_value=Response(200, json=mock_audio_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                command,
                "audio-123",
                "--continue-at",
                "30.792",
                "--lyric",
                "New lyrics",
                "--json",
            ],
        )
        assert result.exit_code == 0
        assert json.loads(route.calls.last.request.content)["continue_at"] == 30.792

    @pytest.mark.parametrize(
        "args",
        [
            ["extend", "audio-123"],
            ["extend", "audio-123", "--continue-at", "0"],
            ["upload-extend", "audio-123", "--continue-at", "-1", "--lyric", "New lyrics"],
            ["samples", "audio-123"],
            ["samples", "audio-123", "--start", "5", "--end", "5"],
            ["samples", "audio-123", "--start", "-1", "--end", "10"],
            ["replace-section", "audio-123", "--start", "10", "--end", "5"],
            ["inspo"],
        ],
    )
    @respx.mock
    def test_invalid_source_or_time_inputs(self, runner, args):
        result = runner.invoke(cli, ["--token", "test-token", *args])
        assert result.exit_code == 2
        assert not respx.calls

    @respx.mock
    def test_replace_section_negative_tags(self, runner, mock_audio_response):
        route = respx.post("https://api.acedata.cloud/suno/audios").mock(
            return_value=Response(200, json=mock_audio_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "replace-section",
                "audio-123",
                "--start",
                "0",
                "--end",
                "5.5",
                "--negative-style",
                "metal",
                "--json",
            ],
        )
        assert result.exit_code == 0
        body = json.loads(route.calls.last.request.content)
        assert body["negative_tags"] == "metal"
        assert body["replace_section_start"] == 0
        assert body["replace_section_end"] == 5.5

    @respx.mock
    def test_inspo_json(self, runner, mock_audio_response):
        respx.post("https://api.acedata.cloud/suno/audios").mock(
            return_value=Response(200, json=mock_audio_response)
        )
        result = runner.invoke(
            cli,
            ["--token", "test-token", "inspo", "audio-abc123", "--json"],
        )
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert data["task_id"] == "test-task-123"

    @respx.mock
    def test_inspo_rich_output(self, runner, mock_audio_response):
        respx.post("https://api.acedata.cloud/suno/audios").mock(
            return_value=Response(200, json=mock_audio_response)
        )
        result = runner.invoke(
            cli,
            ["--token", "test-token", "inspo", "audio-abc123"],
        )
        assert result.exit_code == 0
        assert "test-task-123" in result.output

    @respx.mock
    def test_inspo_with_model(self, runner, mock_audio_response):
        respx.post("https://api.acedata.cloud/suno/audios").mock(
            return_value=Response(200, json=mock_audio_response)
        )
        result = runner.invoke(
            cli,
            ["--token", "test-token", "inspo", "audio-abc123", "--model", "chirp-v4", "--json"],
        )
        assert result.exit_code == 0

    @respx.mock
    def test_inspo_with_audio_urls(self, runner, mock_audio_response):
        respx.post("https://api.acedata.cloud/suno/audios").mock(
            return_value=Response(200, json=mock_audio_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "inspo",
                "audio-abc123",
                "--audio-url",
                "https://cdn1.suno.ai/example.mp3",
                "--json",
            ],
        )
        assert result.exit_code == 0

    @respx.mock
    def test_generate_with_audio_urls(self, runner, mock_audio_response):
        respx.post("https://api.acedata.cloud/suno/audios").mock(
            return_value=Response(200, json=mock_audio_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "generate",
                "A happy song",
                "--audio-url",
                "https://cdn1.suno.ai/reference.mp3",
                "--json",
            ],
        )
        assert result.exit_code == 0

    @respx.mock
    def test_generate_with_lyric_prompt(self, runner, mock_audio_response):
        respx.post("https://api.acedata.cloud/suno/audios").mock(
            return_value=Response(200, json=mock_audio_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "generate",
                "A happy song",
                "--lyric-prompt",
                '{"prompt": "write a happy birthday verse"}',
                "--json",
            ],
        )
        assert result.exit_code == 0
