import json

from fastapi import HTTPException, status

from app.config import Settings
from app.models import UserContext


class AuthService:
    def __init__(self, settings: Settings):
        self.settings = settings
        self._token_index = self._load_tokens(settings.auth_tokens)

    def reload(self) -> None:
        self._token_index = self._load_tokens(self.settings.auth_tokens)

    def authenticate(self, authorization_header: str | None) -> UserContext:
        if not self.settings.auth_enabled:
            return UserContext(username="local-dev", role="admin", auth_enabled=False)

        token = self._extract_token(authorization_header)
        if not token:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Missing bearer token",
            )

        context = self._token_index.get(token)
        if not context:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token",
            )

        return UserContext(
            username=context["username"],
            role=context["role"],
            auth_enabled=True,
        )

    def ensure_role(self, user: UserContext, allowed_roles: set[str]) -> UserContext:
        if user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions",
            )
        return user

    def _extract_token(self, authorization_header: str | None) -> str | None:
        if not authorization_header:
            return None

        raw = authorization_header.strip()
        if not raw:
            return None

        parts = raw.split(" ", 1)
        if len(parts) == 2 and parts[0].lower() == "bearer":
            return parts[1].strip() or None

        return raw

    def _load_tokens(self, auth_tokens: str) -> dict[str, dict[str, str]]:
        try:
            parsed = json.loads(auth_tokens)
        except json.JSONDecodeError as exc:
            raise ValueError("AUTH_TOKENS must be valid JSON") from exc

        if not isinstance(parsed, dict):
            raise ValueError("AUTH_TOKENS must be a JSON object")

        token_index: dict[str, dict[str, str]] = {}
        for token, profile in parsed.items():
            if not isinstance(profile, dict):
                continue

            username = str(profile.get("username", "unknown"))
            role = str(profile.get("role", "viewer"))
            if role not in {"viewer", "agent", "admin"}:
                continue

            token_index[str(token)] = {
                "username": username,
                "role": role,
            }

        return token_index
