"""
Kie AI API helpers for Market models (createTask + recordInfo polling).
"""

import json
import time
from typing import Optional, Sequence

import requests

from .config import (
    KIE_AI_API_KEY,
    KIE_AI_BASE_URL,
    KIE_AI_TIMEOUT_SECONDS,
    KIE_AI_TASK_INTERNAL_ERROR_RETRIES,
    KIE_AI_TASK_INTERNAL_ERROR_BACKOFF_SECONDS,
)


def _require_api_key() -> None:
    if not KIE_AI_API_KEY:
        raise RuntimeError("KIE_AI_API_KEY not found in environment variables")


def create_kie_task(
    *,
    model: str,
    input_params: dict,
    callback_url: Optional[str] = None,
    progress_callback_url: Optional[str] = None,
) -> str:
    """
    Create a task via Kie AI Market createTask endpoint.
    Returns the taskId string.
    """

    _require_api_key()

    payload = {
        "model": model,
        "input": input_params,
    }
    if callback_url:
        payload["callBackUrl"] = callback_url
    if progress_callback_url:
        payload["progressCallBackUrl"] = progress_callback_url

    response = requests.post(
        f"{KIE_AI_BASE_URL}/jobs/createTask",
        headers={
            "Authorization": f"Bearer {KIE_AI_API_KEY}",
            "Content-Type": "application/json",
        },
        json=payload,
        timeout=KIE_AI_TIMEOUT_SECONDS,
    )

    if response.status_code != 200:
        raise RuntimeError(f"Kie AI createTask failed: {response.text}")

    body = response.json()
    if "code" in body and body.get("code") != 200:
        raise RuntimeError(f"Kie AI createTask error: {body}")

    task_id = (
        body.get("data", {}).get("taskId")
        or body.get("taskId")
        or body.get("id")
    )
    if not task_id:
        raise RuntimeError(f"Kie AI createTask missing taskId: {body}")

    return task_id


def poll_kie_task_result(
    task_id: str,
    *,
    poll_interval: int = 5,
    max_wait: int = 600,
) -> Sequence[str]:
    """
    Poll Kie AI recordInfo endpoint until task completes.
    Returns a list of result URLs.
    """

    _require_api_key()

    status_url = f"{KIE_AI_BASE_URL}/jobs/recordInfo"
    internal_error_retries = 0

    while True:
        start_time = time.time()
        while time.time() - start_time < max_wait:
            response = requests.get(
                status_url,
                headers={"Authorization": f"Bearer {KIE_AI_API_KEY}"},
                params={"taskId": task_id},
                timeout=KIE_AI_TIMEOUT_SECONDS,
            )

            if response.status_code != 200:
                raise RuntimeError(f"Kie AI status check failed: {response.text}")

            body = response.json()
            if "code" in body and body.get("code") != 200:
                raise RuntimeError(f"Kie AI status error: {body}")

            data = body.get("data", {})
            state = data.get("state")

            if state == "success":
                result_json = data.get("resultJson")
                if not result_json:
                    raise RuntimeError(f"Kie AI success without resultJson: {body}")

                if isinstance(result_json, str):
                    try:
                        result_json = json.loads(result_json)
                    except json.JSONDecodeError as exc:
                        raise RuntimeError(f"Invalid resultJson: {result_json}") from exc

                result_urls = result_json.get("resultUrls") or result_json.get("result_url")
                if not result_urls:
                    raise RuntimeError(f"Kie AI missing resultUrls: {result_json}")

                if isinstance(result_urls, str):
                    return [result_urls]
                return result_urls

            if state in ("fail", "failed"):
                fail_msg = data.get("failMsg") or data.get("failCode") or "Unknown error"
                if "internal error" in str(fail_msg).lower():
                    if internal_error_retries < KIE_AI_TASK_INTERNAL_ERROR_RETRIES:
                        internal_error_retries += 1
                        time.sleep(KIE_AI_TASK_INTERNAL_ERROR_BACKOFF_SECONDS * internal_error_retries)
                        start_time = time.time()
                        continue
                raise RuntimeError(f"Kie AI task failed: {fail_msg}")

            time.sleep(poll_interval)

        if internal_error_retries >= KIE_AI_TASK_INTERNAL_ERROR_RETRIES:
            raise RuntimeError("Kie AI task failed after internal error retries")
        raise TimeoutError(f"Kie AI task timed out after {max_wait} seconds")
