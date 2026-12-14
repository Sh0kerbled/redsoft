import hashlib

from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth.hashers import make_password
from django.core.exceptions import ObjectDoesNotExist
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes, throttle_classes
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import SimpleRateThrottle
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenRefreshView

from .serializers import LoginSerializer, RegisterSerializer, UserSerializer

User = get_user_model()


class AuthThrottle(SimpleRateThrottle):
    """Per-IP limit on login/register attempts (rate in settings: "auth").

    get_ident() honours X-Forwarded-For only as far as REST_FRAMEWORK["NUM_PROXIES"]
    allows (0 unless TRUST_X_FORWARDED_FOR is on), so the header can't be spoofed
    to get a fresh bucket per request.
    """

    scope = "auth"

    def get_cache_key(self, request, view):
        return self.cache_format % {"scope": self.scope, "ident": self.get_ident(request)}


class LoginEmailThrottle(SimpleRateThrottle):
    """Per-account limit on login attempts, whatever IP they come from."""

    scope = "auth_email"

    def get_cache_key(self, request, view):
        email = request.data.get("email") if hasattr(request.data, "get") else None
        if not isinstance(email, str) or not email.strip():
            return None  # the serializer rejects it; nothing to key on
        digest = hashlib.sha256(email.strip().lower().encode()).hexdigest()
        return self.cache_format % {"scope": self.scope, "ident": digest}


@api_view(["POST"])
@permission_classes([AllowAny])
@throttle_classes([AuthThrottle])
def register(request):
    serializer = RegisterSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    serializer.save()
    return Response({"message": "Регистрация прошла успешно"}, status=status.HTTP_201_CREATED)


@api_view(["POST"])
@permission_classes([AllowAny])
@throttle_classes([AuthThrottle, LoginEmailThrottle])
def login(request):
    serializer = LoginSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    email = serializer.validated_data["email"]
    password = serializer.validated_data["password"]

    try:
        # Unique ignoring case (DB constraint), so .get() can't find two.
        user_obj = User.objects.only("username").get(email__iexact=email)
    except User.DoesNotExist:
        # Hash anyway so an unknown email costs the same time as a wrong
        # password and can't be told apart by timing.
        make_password(password)
        user = None
    else:
        user = authenticate(request, username=user_obj.username, password=password)
    if user is None:
        # One message for both cases so the endpoint doesn't reveal which emails exist.
        return Response({"error": "Неверный email или пароль."}, status=status.HTTP_400_BAD_REQUEST)

    refresh = RefreshToken.for_user(user)
    return Response(
        {
            "message": "Успешный вход!",
            "access": str(refresh.access_token),
            "refresh": str(refresh),
            "user": {
                "username": user.username,
                "email": user.email,
                "is_staff": user.is_staff,
                "is_superuser": user.is_superuser,
            },
        }
    )


class SafeTokenRefreshView(TokenRefreshView):
    """Refresh that answers 401 (not 500) for a token whose user no longer exists."""

    def post(self, request, *args, **kwargs):
        try:
            return super().post(request, *args, **kwargs)
        except ObjectDoesNotExist:
            raise AuthenticationFailed("No active account found for the given token.", "no_active_account")


@api_view(["GET"])
def me(request):
    return Response(UserSerializer(request.user).data)


@api_view(["POST"])
@permission_classes([AllowAny])
def logout(request):
    """Revoke the refresh token so it can't mint new access tokens."""
    try:
        RefreshToken(request.data.get("refresh", "")).blacklist()
    except TokenError:
        pass  # already invalid or expired: nothing to revoke
    return Response(status=status.HTTP_205_RESET_CONTENT)
