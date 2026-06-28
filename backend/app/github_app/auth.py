"""GitHub App authentication: JWT generation and installation token management."""

import logging
import time
from pathlib import Path

import httpx
import jwt

from app.config import settings

logger = logging.getLogger(__name__)

# Cache for installation tokens: {installation_id: (token, expiry_timestamp)}
_token_cache: dict[int, tuple[str, float]] = {}


def _load_private_key() -> str:
    """Load the GitHub App private key from file.
    
    Raises:
        RuntimeError: If key file not found or unreadable
    """
    key_path = Path(settings.github_app_private_key_path)
    if not key_path.exists():
        raise RuntimeError(
            f"GitHub App private key not found at {key_path}. "
            "Ensure the file exists and GHAUTO_GITHUB_APP_PRIVATE_KEY_PATH is correct."
        )
    try:
        return key_path.read_text()
    except (IOError, OSError) as exc:
        raise RuntimeError(f"Failed to read GitHub App private key: {exc}") from exc


def _generate_jwt() -> str:
    """Generate a JWT for GitHub App authentication.
    
    GitHub requires JWTs to be signed with the app's private key.
    JWTs are valid for maximum 10 minutes.
    
    Returns:
        Signed JWT string
    
    Raises:
        RuntimeError: If app_id is not configured or key loading fails
    """
    if not settings.github_app_id:
        raise RuntimeError(
            "GitHub App ID not configured. Set GHAUTO_GITHUB_APP_ID."
        )
    
    private_key = _load_private_key()
    now = int(time.time())
    
    payload = {
        "iat": now,                      # Issued at
        "exp": now + 600,               # Expires in 10 minutes (GitHub max)
        "iss": str(settings.github_app_id),  # App ID as issuer - must be string
    }
    
    return jwt.encode(payload, private_key, algorithm="RS256")


async def get_installation_token() -> str:
    """Get a fresh GitHub installation token.
    
    Tokens are automatically cached and refreshed.
    GitHub installation tokens expire after 1 hour.
    We cache for 50 minutes and refresh with 10 minutes to spare.
    
    Returns:
        Fresh installation access token string
    
    Raises:
        RuntimeError: If GitHub App is not configured or token request fails
    """
    if not settings.github_app_id or not settings.github_app_installation_id:
        raise RuntimeError(
            "GitHub App not configured. "
            "Set GHAUTO_GITHUB_APP_ID and GHAUTO_GITHUB_APP_INSTALLATION_ID."
        )
    
    cache_key = settings.github_app_installation_id
    now = time.time()
    
    # Return cached token if still valid
    if cache_key in _token_cache:
        cached_token, cached_expiry = _token_cache[cache_key]
        if now < cached_expiry:
            logger.debug("Returning cached GitHub App installation token")
            return cached_token
    
    # Generate new JWT
    logger.info("Generating new GitHub App JWT and installation token")
    jwt_token = _generate_jwt()
    
    # Request installation token from GitHub
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                f"https://api.github.com/app/installations/{settings.github_app_installation_id}/access_tokens",
                headers={
                    "Authorization": f"Bearer {jwt_token}",
                    "Accept": "application/vnd.github+json",
                },
            )
            
            if response.status_code != 201:
                raise RuntimeError(
                    f"Failed to get installation token: {response.status_code} - {response.text}"
                )
            
            token_data = response.json()
            access_token = token_data.get("token")
            expires_at = token_data.get("expires_at")
            
            if not access_token or not expires_at:
                raise RuntimeError(
                    f"Invalid token response from GitHub: {token_data}"
                )
            
            # Parse expires_at and cache for 50 minutes
            from datetime import datetime
            expiry_time = datetime.fromisoformat(expires_at.replace("Z", "+00:00"))
            # Cache for 50 minutes (10 min buffer before GitHub's 1 hour expiry)
            expiry_timestamp = expiry_time.timestamp() - 600
            
            _token_cache[cache_key] = (access_token, expiry_timestamp)
            logger.info("Successfully obtained new GitHub App installation token")
            
            return access_token
    
    except httpx.HTTPStatusError as exc:
        raise RuntimeError(
            f"HTTP error getting installation token: {exc.response.status_code} - {exc.response.text}"
        ) from exc
    except httpx.RequestError as exc:
        raise RuntimeError(f"Request error getting installation token: {exc}") from exc


def invalidate_token_cache() -> None:
    """Clear the token cache.
    
    Call this after configuration changes to force token refresh.
    """
    _token_cache.clear()
    logger.info("GitHub App token cache invalidated")
