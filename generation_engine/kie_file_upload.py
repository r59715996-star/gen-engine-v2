"""
Kie AI file upload helpers (base64 upload).
"""

import base64
import time
from pathlib import Path
from typing import Optional

import requests
from requests.exceptions import ConnectionError, ReadTimeout

from .config import (
    KIE_AI_API_KEY,
    KIE_FILE_UPLOAD_BASE_URL,
    KIE_AI_UPLOAD_TIMEOUT_SECONDS,
    KIE_AI_UPLOAD_RETRIES,
    KIE_AI_UPLOAD_BACKOFF_SECONDS,
)


_EXT_TO_MIME = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
}


def upload_file_base64(
    file_path: Path,
    *,
    upload_path: str = "images/user-uploads",
    filename: Optional[str] = None,
) -> str:
    """
    Upload a local file via Kie AI base64 upload.
    Returns the download URL.
    """

    if not KIE_AI_API_KEY:
        raise RuntimeError("KIE_AI_API_KEY not found in environment variables")

    suffix = file_path.suffix.lower()
    mime_type = _EXT_TO_MIME.get(suffix, "application/octet-stream")
    with open(file_path, "rb") as f:
        data = f.read()

    base64_data = base64.b64encode(data).decode("utf-8")
    data_url = f"data:{mime_type};base64,{base64_data}"

    payload = {
        "base64Data": data_url,
        "uploadPath": upload_path,
        "fileName": filename or file_path.name,
    }

    last_error = None
    for attempt in range(1, KIE_AI_UPLOAD_RETRIES + 1):
        try:
            response = requests.post(
                f"{KIE_FILE_UPLOAD_BASE_URL}/api/file-base64-upload",
                headers={
                    "Authorization": f"Bearer {KIE_AI_API_KEY}",
                    "Content-Type": "application/json",
                },
                json=payload,
                timeout=KIE_AI_UPLOAD_TIMEOUT_SECONDS,
            )
            last_error = None
            break
        except (ReadTimeout, ConnectionError) as exc:
            last_error = exc
            if attempt < KIE_AI_UPLOAD_RETRIES:
                time.sleep(KIE_AI_UPLOAD_BACKOFF_SECONDS * attempt)
            else:
                raise RuntimeError("Kie AI file upload timed out") from exc

    if last_error:
        raise RuntimeError("Kie AI file upload failed") from last_error

    if response.status_code != 200:
        raise RuntimeError(f"Kie AI file upload failed: {response.text}")

    body = response.json()
    if not body.get("success", False):
        raise RuntimeError(f"Kie AI file upload error: {body}")

    download_url = body.get("data", {}).get("downloadUrl")
    if not download_url:
        raise RuntimeError(f"Kie AI file upload missing downloadUrl: {body}")

    return download_url
