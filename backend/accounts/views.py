from django.contrib.auth import authenticate, get_user_model
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes, throttle_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import SimpleRateThrottle
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken

from .serializers import LoginSerializer, RegisterSerializer, UserSerializer

User = get_user_model()


class AuthThrottle(SimpleRateThrottle):
    """Per-IP limit on login/register attempts (rate in settings: "auth")."""

    scope = "auth"

    def get_cache_key(self, request, view):
        return self.cache_format % {"scope": self.scope, "ident": self.get_ident(request)}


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
@throttle_classes([AuthThrottle])
def login(request):
    serializer = LoginSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    email = serializer.validated_data["email"]
    password = serializer.validated_data["password"]

    user_obj = User.objects.filter(email__iexact=email).only("username").first()
    user = (
        authenticate(request, username=user_obj.username, password=password)
        if user_obj
        else None
    )
    if user is None:
        # One message for both cases so the endpoint doesn't reveal which emails exist.
        return Response({"error": "Неверный email или пароль."}, status=status.HTTP_400_BAD_REQUEST)

    refresh = RefreshToken.for_user(user)
    return Response(
        {
            "message": "Успешный вход!",
            "access": str(refresh.access_token),
            "refresh": str(refresh),
            "user": {"username": user.username, "email": user.email},
        }
    )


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
