from axes.handlers.proxy import AxesProxyHandler
from axes.helpers import get_credentials
from django.conf import settings
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer, TokenRefreshSerializer
from rest_framework_simplejwt.tokens import RefreshToken


def _set_refresh_cookie(response: Response, refresh_token: str) -> None:
    response.set_cookie(
        key=settings.REFRESH_COOKIE_NAME,
        value=refresh_token,
        httponly=True,
        secure=settings.REFRESH_COOKIE_SECURE,
        samesite="Lax",
        domain=settings.REFRESH_COOKIE_DOMAIN,
        max_age=int(settings.SIMPLE_JWT["REFRESH_TOKEN_LIFETIME"].total_seconds()),
        path="/api/auth/",
    )


class LoginView(APIView):
    """POST {username, password} -> {access}. Refresh token vai só no cookie httpOnly."""

    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "login"

    def post(self, request):
        credentials = get_credentials(username=request.data.get("username"))
        if AxesProxyHandler.is_locked(request, credentials):
            # Checado ANTES de autenticar: django.contrib.auth.authenticate() engole a
            # PermissionDenied que o axes levantaria internamente (comportamento
            # documentado do Django), então não dava pra distinguir isso via except.
            # Usuário único (app pessoal) — vale diferenciar de senha errada pra você
            # não ficar tentando a senha certa achando que ela parou de funcionar.
            minutes = int(settings.AXES_COOLOFF_TIME.total_seconds() // 60)
            return Response(
                {"detail": f"Muitas tentativas de login. Aguarde {minutes} minutos e tente de novo."},
                status=429,
            )

        serializer = TokenObtainPairSerializer(data=request.data, context={"request": request})
        try:
            serializer.is_valid(raise_exception=True)
        except Exception:
            # Mensagem genérica: não revela se o usuário existe ou não.
            return Response({"detail": "Usuário ou senha inválidos."}, status=401)

        data = serializer.validated_data
        response = Response({"access": str(data["access"])})
        _set_refresh_cookie(response, str(data["refresh"]))
        return response


class RefreshView(APIView):
    """Lê o refresh token do cookie httpOnly, devolve novo access token e rotaciona o cookie."""

    permission_classes = [AllowAny]

    def post(self, request):
        raw_refresh = request.COOKIES.get(settings.REFRESH_COOKIE_NAME)
        if not raw_refresh:
            return Response({"detail": "Sessão expirada, faça login novamente."}, status=401)

        serializer = TokenRefreshSerializer(data={"refresh": raw_refresh})
        try:
            serializer.is_valid(raise_exception=True)
        except TokenError:
            response = Response({"detail": "Sessão expirada, faça login novamente."}, status=401)
            response.delete_cookie(settings.REFRESH_COOKIE_NAME, domain=settings.REFRESH_COOKIE_DOMAIN, path="/api/auth/")
            return response

        data = serializer.validated_data
        response = Response({"access": data["access"]})
        new_refresh = data.get("refresh")
        if new_refresh:
            _set_refresh_cookie(response, str(new_refresh))
        return response


class LogoutView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        raw_refresh = request.COOKIES.get(settings.REFRESH_COOKIE_NAME)
        if raw_refresh:
            try:
                RefreshToken(raw_refresh).blacklist()
            except TokenError:
                pass
        response = Response({"detail": "Logout realizado."})
        response.delete_cookie(settings.REFRESH_COOKIE_NAME, domain=settings.REFRESH_COOKIE_DOMAIN, path="/api/auth/")
        return response


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response({"username": request.user.username})
