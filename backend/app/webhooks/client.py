"""Webhook delivery client for job notifications."""

from typing import Any

import httpx


async def send_webhook(url: str, payload: dict[str, Any]) -> bool:
	"""POST webhook payload to configured URL.

	Args:
		url: The webhook URL to POST to
		payload: The JSON payload to send

	Returns:
		True if delivery succeeded (2xx or 3xx response), False otherwise
		Note: Webhook failures do NOT fail the job - they are logged separately
	"""
	try:
		async with httpx.AsyncClient(timeout=5.0) as client:
			response = await client.post(url, json=payload)
			# Consider 2xx and 3xx as success
			return response.status_code < 400
	except Exception:
		# Don't fail the job if webhook fails
		return False
