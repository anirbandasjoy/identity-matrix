"""
OAuth service.
Handles OAuth authentication operations.
"""

from typing import Optional, Dict, Any
from uuid import UUID
from datetime import datetime

import httpx

from app.models.user.user import User
from app.models.user.identity import Identity
from app.models.user.profile import Profile
from app.config.constants import IdentityType, UserStatus
from app.config.settings import settings
from app.core.security import PasswordManager
from app.repositories.user.user_repository import UserRepository
from app.repositories.user.identity_repository import IdentityRepository
from app.repositories.user.profile_repository import ProfileRepository
from app.repositories.user.device_repository import DeviceRepository
from app.services.auth.token_service import TokenService
from app.services.auth.session_service import SessionService
from app.repositories.activity.activity_repository import ActivityRepository
from app.utils.exceptions import UnauthorizedException, ConflictException
from app.schemas.auth.auth_schema import OAuthUserInfo, DeviceRegisterInfo
from app.config.logging_config import get_logger
from app.utils.helpers import DateTimeHelper

logger = get_logger(__name__)


class OAuthService:
    """
    OAuth authentication service.

    Handles:
    - Google OAuth
    - GitHub OAuth
    - OAuth user linking
    """

    def __init__(
        self,
        user_repo: UserRepository,
        identity_repo: IdentityRepository,
        profile_repo: ProfileRepository,
        device_repo: DeviceRepository,
        activity_repo: ActivityRepository,
        token_service: TokenService,
        session_service: SessionService
    ):
        self.user_repo = user_repo
        self.identity_repo = identity_repo
        self.profile_repo = profile_repo
        self.device_repo = device_repo
        self.activity_repo = activity_repo
        self.token_service = token_service
        self.session_service = session_service

    async def get_google_auth_url(self, redirect_uri: str, state: Optional[str] = None) -> str:
        """
        Get Google OAuth authorization URL.

        Args:
            redirect_uri: Redirect URI after authorization
            state: Optional state parameter

        Returns:
            Authorization URL
        """
        base_url = "https://accounts.google.com/o/oauth2/v2/auth"
        params = {
            "client_id": settings.GOOGLE_CLIENT_ID,
            "redirect_uri": redirect_uri,
            "response_type": "code",
            "scope": "openid email profile",
            "access_type": "offline"
        }

        if state:
            params["state"] = state

        query_string = "&".join(f"{k}={v}" for k, v in params.items())
        return f"{base_url}?{query_string}"

    async def get_github_auth_url(self, redirect_uri: str, state: Optional[str] = None) -> str:
        """
        Get GitHub OAuth authorization URL.

        Args:
            redirect_uri: Redirect URI after authorization
            state: Optional state parameter

        Returns:
            Authorization URL
        """
        base_url = "https://github.com/login/oauth/authorize"
        params = {
            "client_id": settings.GITHUB_CLIENT_ID,
            "redirect_uri": redirect_uri,
            "scope": "user:email"
        }

        if state:
            params["state"] = state

        query_string = "&".join(f"{k}={v}" for k, v in params.items())
        return f"{base_url}?{query_string}"

    async def exchange_google_code(
        self,
        code: str,
        redirect_uri: str
    ) -> Dict[str, Any]:
        """
        Exchange Google authorization code for tokens.

        Args:
            code: Authorization code
            redirect_uri: Redirect URI used in authorization

        Returns:
            Token response

        Raises:
            UnauthorizedException: If code exchange fails
        """
        token_url = "https://oauth2.googleapis.com/token"

        data = {
            "code": code,
            "client_id": settings.GOOGLE_CLIENT_ID,
            "client_secret": settings.GOOGLE_CLIENT_SECRET,
            "redirect_uri": redirect_uri,
            "grant_type": "authorization_code"
        }

        async with httpx.AsyncClient() as client:
            response = await client.post(token_url, data=data)

            if response.status_code != 200:
                logger.error(f"Google token exchange failed: {response.text}")
                raise UnauthorizedException("Failed to exchange authorization code")

            return response.json()

    async def exchange_github_code(
        self,
        code: str,
        redirect_uri: str
    ) -> Dict[str, Any]:
        """
        Exchange GitHub authorization code for tokens.

        Args:
            code: Authorization code
            redirect_uri: Redirect URI used in authorization

        Returns:
            Token response

        Raises:
            UnauthorizedException: If code exchange fails
        """
        token_url = "https://github.com/login/oauth/access_token"

        data = {
            "code": code,
            "client_id": settings.GITHUB_CLIENT_ID,
            "client_secret": settings.GITHUB_CLIENT_SECRET,
            "redirect_uri": redirect_uri
        }

        headers = {
            "Accept": "application/json"
        }

        async with httpx.AsyncClient() as client:
            response = await client.post(token_url, data=data, headers=headers)

            if response.status_code != 200:
                logger.error(f"GitHub token exchange failed: {response.text}")
                raise UnauthorizedException("Failed to exchange authorization code")

            return response.json()

    async def get_google_user_info(
        self,
        access_token: str
    ) -> OAuthUserInfo:
        """
        Get Google user info.

        Args:
            access_token: OAuth access token

        Returns:
            OAuth user info

        Raises:
            UnauthorizedException: If request fails
        """
        info_url = "https://www.googleapis.com/oauth2/v2/userinfo"

        headers = {
            "Authorization": f"Bearer {access_token}"
        }

        async with httpx.AsyncClient() as client:
            response = await client.get(info_url, headers=headers)

            if response.status_code != 200:
                logger.error(f"Google user info request failed: {response.text}")
                raise UnauthorizedException("Failed to get user info")

            data = response.json()

            return OAuthUserInfo(
                provider="google",
                provider_user_id=data["id"],
                email=data.get("email"),
                email_verified=data.get("verified_email", False),
                name=data.get("name"),
                given_name=data.get("given_name"),
                family_name=data.get("family_name"),
                picture=data.get("picture"),
                locale=data.get("locale")
            )

    async def get_github_user_info(
        self,
        access_token: str
    ) -> OAuthUserInfo:
        """
        Get GitHub user info.

        Args:
            access_token: OAuth access token

        Returns:
            OAuth user info

        Raises:
            UnauthorizedException: If request fails
        """
        info_url = "https://api.github.com/user"

        headers = {
            "Authorization": f"Bearer {access_token}",
            "Accept": "application/json"
        }

        async with httpx.AsyncClient() as client:
            # Get user info
            response = await client.get(info_url, headers=headers)

            if response.status_code != 200:
                logger.error(f"GitHub user info request failed: {response.text}")
                raise UnauthorizedException("Failed to get user info")

            data = response.json()

            # Get email separately (might not be public)
            email = data.get("email")
            email_verified = False

            if not email:
                email_response = await client.get(
                    "https://api.github.com/user/emails",
                    headers=headers
                )
                if email_response.status_code == 200:
                    emails = email_response.json()
                    primary_email = next((e for e in emails if e.get("primary")), None)
                    if primary_email:
                        email = primary_email.get("email")
                        email_verified = primary_email.get("verified", False)

            return OAuthUserInfo(
                provider="github",
                provider_user_id=str(data["id"]),
                email=email,
                email_verified=email_verified,
                name=data.get("name"),
                login=data.get("login"),
                avatar_url=data.get("avatar_url")
            )

    async def link_or_create_user(
        self,
        oauth_user: OAuthUserInfo,
        device_info: Optional[DeviceRegisterInfo],
        ip_address: str,
        user_agent: str
    ) -> User:
        """
        Link OAuth account to existing user or create new user.

        Args:
            oauth_user: OAuth user info
            device_info: Device information
            ip_address: IP address
            user_agent: User agent

        Returns:
            User
        """
        # Check if OAuth identity exists
        existing_identity = await self.identity_repo.get_by_oauth(
            provider=oauth_user.provider,
            subject_id=oauth_user.provider_user_id
        )

        if existing_identity:
            # Link to existing user
            user = await self.user_repo.get_by_id(existing_identity.user_id)

            if user:
                logger.info(f"OAuth login for existing user {user.id}")
                return user

        # Check if email exists and link
        if oauth_user.email:
            email_identity = await self.identity_repo.get_by_identifier(
                oauth_user.email,
                IdentityType.EMAIL
            )

            if email_identity:
                # Link OAuth to existing account
                user = await self.user_repo.get_by_id(email_identity.user_id)

                if user:
                    # Create OAuth identity
                    oauth_identity = Identity(
                        user_id=user.id,
                        identity_type=IdentityType.OAUTH_GOOGLE if oauth_user.provider == "google" else IdentityType.OAUTH_GITHUB,
                        identifier=oauth_user.email,
                        is_verified=oauth_user.email_verified,
                        oauth_provider=oauth_user.provider,
                        oauth_subject_id=oauth_user.provider_user_id,
                        is_primary=False
                    )

                    await self.identity_repo.create(oauth_identity)

                    logger.info(f"Linked OAuth account to existing user {user.id}")
                    return user

        # Create new user
        user = User(status=UserStatus.ACTIVE)
        user = await self.user_repo.create(user)

        # Create OAuth identity
        identity_type = IdentityType.OAUTH_GOOGLE if oauth_user.provider == "google" else IdentityType.OAUTH_GITHUB

        oauth_identity = Identity(
            user_id=user.id,
            identity_type=identity_type,
            identifier=oauth_user.email or oauth_user.provider_user_id,
            is_verified=oauth_user.email_verified,
            oauth_provider=oauth_user.provider,
            oauth_subject_id=oauth_user.provider_user_id,
            is_primary=True
        )

        await self.identity_repo.create(oauth_identity)

        # Create profile
        display_name = oauth_user.name or oauth_user.given_name or oauth_user.login or "User"

        profile = Profile(
            user_id=user.id,
            display_name=display_name,
            first_name=oauth_user.given_name,
            last_name=oauth_user.family_name,
            locale=oauth_user.locale or "en-US"
        )

        await self.profile_repo.create(profile)

        logger.info(f"Created new user {user.id} via {oauth_user.provider} OAuth")

        return user

    async def oauth_login(
        self,
        provider: str,
        code: str,
        redirect_uri: str,
        device_info: Optional[DeviceRegisterInfo],
        ip_address: str,
        user_agent: str
    ) -> Dict[str, Any]:
        """
        Complete OAuth login flow.

        Args:
            provider: OAuth provider (google/github)
            code: Authorization code
            redirect_uri: Redirect URI
            device_info: Device information
            ip_address: IP address
            user_agent: User agent

        Returns:
            Login response dict
        """
        # Exchange code for tokens
        if provider == "google":
            tokens = await self.exchange_google_code(code, redirect_uri)
            oauth_user = await self.get_google_user_info(tokens["access_token"])
        elif provider == "github":
            tokens = await self.exchange_github_code(code, redirect_uri)
            oauth_user = await self.get_github_user_info(tokens["access_token"])
        else:
            raise UnauthorizedException(f"Unsupported OAuth provider: {provider}")

        # Link or create user
        user = await self.link_or_create_user(
            oauth_user=oauth_user,
            device_info=device_info,
            ip_address=ip_address,
            user_agent=user_agent
        )

        # Create device
        device = Device(
            user_id=user.id,
            device_name=device_info.device_name if device_info else "OAuth Device",
            device_type=device_info.device_type if device_info else "unknown",
            ip_address=ip_address,
            user_agent=user_agent
        )

        device = await self.device_repo.create(device)

        # Create refresh token
        token_payload, _ = await self.token_service.create_refresh_token(
            user_id=user.id,
            device_id=device.id
        )

        # Create session
        session = await self.session_service.create_session(
            user_id=user.id,
            device_id=device.id,
            refresh_token_id=None,
            ip_address=ip_address,
            user_agent=user_agent
        )

        # Create access token
        from app.repositories.rbac.permission_repository import PermissionRepository

        permission_repo = PermissionRepository(self.token_service.refresh_token_repo.session)
        permissions = await permission_repo.get_user_permission_strings(user.id)

        access_token = await self.token_service.create_access_token(
            user_id=user.id,
            permissions=permissions
        )

        # Log activity
        await self.activity_repo.log_activity(
            user_id=user.id,
            action=f"user.oauth_login_{provider}",
            resource_type="session",
            resource_id=session.id,
            ip_address=ip_address,
            user_agent=user_agent
        )

        logger.info(f"User {user.id} logged in via {provider} OAuth")

        return {
            "user": user,
            "access_token": access_token,
            "refresh_token": token_payload,
            "permissions": permissions
        }

    async def link_oauth_account(
        self,
        user_id: UUID,
        provider: str,
        code: str,
        redirect_uri: str
    ) -> Identity:
        """
        Link OAuth account to existing user.

        Args:
            user_id: User ID
            provider: OAuth provider
            code: Authorization code
            redirect_uri: Redirect URI

        Returns:
            Created identity

        Raises:
            ConflictException: If OAuth account already linked
        """
        # Exchange code and get user info
        if provider == "google":
            tokens = await self.exchange_google_code(code, redirect_uri)
            oauth_user = await self.get_google_user_info(tokens["access_token"])
        elif provider == "github":
            tokens = await self.exchange_github_code(code, redirect_uri)
            oauth_user = await self.get_github_user_info(tokens["access_token"])
        else:
            raise UnauthorizedException(f"Unsupported OAuth provider: {provider}")

        # Check if already linked
        existing = await self.identity_repo.get_by_oauth(
            provider=provider,
            subject_id=oauth_user.provider_user_id
        )

        if existing:
            if existing.user_id == user_id:
                raise ConflictException("OAuth account already linked to your account")
            else:
                raise ConflictException("OAuth account already linked to another user")

        # Create identity
        identity_type = IdentityType.OAUTH_GOOGLE if provider == "google" else IdentityType.OAUTH_GITHUB

        identity = Identity(
            user_id=user_id,
            identity_type=identity_type,
            identifier=oauth_user.email or oauth_user.provider_user_id,
            is_verified=oauth_user.email_verified,
            oauth_provider=provider,
            oauth_subject_id=oauth_user.provider_user_id,
            is_primary=False
        )

        return await self.identity_repo.create(identity)


__all__ = ["OAuthService"]
