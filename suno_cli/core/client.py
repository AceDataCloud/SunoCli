"""HTTP client for Suno API."""

from typing import Any

import httpx

from suno_cli.core.config import settings
from suno_cli.core.exceptions import SunoAPIError, SunoAuthError, SunoTimeoutError


class SunoClient:
    """HTTP client for AceDataCloud Suno API."""

    def __init__(self, api_token: str | None = None, base_url: str | None = None):
        self.api_token = api_token if api_token is not None else settings.api_token
        self.base_url = base_url or settings.api_base_url
        self.timeout = settings.request_timeout

    def _get_headers(self, accept: str = "application/json") -> dict[str, str]:
        """Get request headers with authentication."""
        if not self.api_token:
            raise SunoAuthError("API token not configured")
        return {
            "accept": accept,
            "authorization": f"Bearer {self.api_token}",
            "content-type": "application/json",
        }

    def request(
        self,
        endpoint: str,
        payload: dict[str, Any] | None = None,
        method: str = "POST",
        timeout: float | None = None,
        idempotency_key: str | None = None,
    ) -> dict[str, Any]:
        """Make an HTTP request to the Suno API.

        Args:
            endpoint: API endpoint path (e.g., "/suno/audios")
            payload: Request parameters or body as dictionary
            method: HTTP method to use
            timeout: Optional timeout override
            idempotency_key: Optional idempotency key for safely retrying requests

        Returns:
            API response as dictionary
        """
        url = f"{self.base_url}{endpoint}"
        request_timeout = timeout or self.timeout
        payload = payload or {}
        method = method.upper()
        accept = payload.pop("accept", "application/json")

        # Remove None values from payload
        payload = {k: v for k, v in payload.items() if v is not None}
        headers = self._get_headers(str(accept))
        if idempotency_key:
            headers["Idempotency-Key"] = idempotency_key

        with httpx.Client() as http_client:
            try:
                if method == "GET":
                    response = http_client.get(
                        url,
                        params=payload,
                        headers=headers,
                        timeout=request_timeout,
                    )
                elif method == "DELETE":
                    response = http_client.delete(
                        url,
                        params=payload,
                        headers=headers,
                        timeout=request_timeout,
                    )
                else:
                    response = http_client.post(
                        url,
                        json=payload,
                        headers=headers,
                        timeout=request_timeout,
                    )

                if response.status_code == 401:
                    raise SunoAuthError("Invalid API token")

                if response.status_code == 403:
                    raise SunoAuthError("Access denied. Check your API permissions.")

                response.raise_for_status()
                return response.json()  # type: ignore[no-any-return]

            except httpx.TimeoutException as e:
                raise SunoTimeoutError(
                    f"Request to {endpoint} timed out after {request_timeout}s"
                ) from e

            except SunoAuthError:
                raise

            except httpx.HTTPStatusError as e:
                raise SunoAPIError(
                    message=e.response.text,
                    code=f"http_{e.response.status_code}",
                    status_code=e.response.status_code,
                ) from e

            except Exception as e:
                if isinstance(e, SunoAPIError | SunoTimeoutError):
                    raise
                raise SunoAPIError(message=str(e)) from e

    # Convenience methods
    def generate_audio(self, **kwargs: Any) -> dict[str, Any]:
        """Generate audio using the audios endpoint."""
        return self.request("/suno/audios", kwargs)

    def generate_lyrics(self, **kwargs: Any) -> dict[str, Any]:
        """Generate lyrics using the lyrics endpoint."""
        return self.request("/suno/lyrics", kwargs)

    def create_persona(self, **kwargs: Any) -> dict[str, Any]:
        """Create a persona using the persona endpoint."""
        return self.request("/suno/persona", kwargs)

    def list_personas(self, **kwargs: Any) -> dict[str, Any]:
        """List available personas."""
        return self.request("/suno/persona", kwargs, method="GET")

    def delete_persona(self, **kwargs: Any) -> dict[str, Any]:
        """Delete a persona."""
        return self.request("/suno/persona", kwargs, method="DELETE")

    def get_mp4(self, **kwargs: Any) -> dict[str, Any]:
        """Get MP4 video for a song."""
        return self.request("/suno/mp4", kwargs)

    def get_mp3(self, **kwargs: Any) -> dict[str, Any]:
        """Get MP3 audio for a song."""
        return self.request("/suno/mp3", kwargs)

    def check_availability(
        self, audio_id: str | None = None, *, persona_id: str | None = None
    ) -> dict[str, Any]:
        return self.request("/suno/availability", {"audio_id": audio_id, "persona_id": persona_id})

    def get_timing(self, **kwargs: Any) -> dict[str, Any]:
        """Get timing/subtitle data for a song."""
        return self.request("/suno/timing", kwargs)

    def get_vox(self, **kwargs: Any) -> dict[str, Any]:
        """Extract vocals from a song."""
        return self.request("/suno/vox", kwargs)

    def get_wav(self, **kwargs: Any) -> dict[str, Any]:
        """Get WAV format of a song."""
        return self.request("/suno/wav", kwargs)

    def get_midi(self, **kwargs: Any) -> dict[str, Any]:
        """Get MIDI data of a song."""
        return self.request("/suno/midi", kwargs)

    def get_style(self, **kwargs: Any) -> dict[str, Any]:
        """Optimize a style prompt."""
        return self.request("/suno/style", kwargs)

    def mashup_lyrics(self, **kwargs: Any) -> dict[str, Any]:
        """Generate mashup lyrics from two sets of lyrics."""
        return self.request("/suno/mashup-lyrics", kwargs)

    def upload_audio(self, **kwargs: Any) -> dict[str, Any]:
        """Upload audio from a URL."""
        return self.request("/suno/upload", kwargs)

    def create_voice(self, **kwargs: Any) -> dict[str, Any]:
        """Create a voice persona from an external audio URL."""
        return self.request("/suno/voices", kwargs)

    def query_task(self, **kwargs: Any) -> dict[str, Any]:
        """Query task status using the tasks endpoint."""
        return self.request("/suno/tasks", kwargs)

    def custom_models(self, idempotency_key: str | None = None, **kwargs: Any) -> dict[str, Any]:
        """Manage custom music models."""
        return self.request(
            "/suno/custom-models",
            kwargs,
            idempotency_key=idempotency_key,
        )


def get_client(token: str | None = None) -> SunoClient:
    """Get a SunoClient instance, optionally overriding the token."""
    if token:
        return SunoClient(api_token=token)
    return SunoClient()
