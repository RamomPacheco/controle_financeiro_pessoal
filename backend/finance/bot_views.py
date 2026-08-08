from django.conf import settings
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from . import telegram_bot


@api_view(["POST"])
@permission_classes([AllowAny])
def telegram_webhook(request):
    """Recebe updates do Telegram. Autenticado pelo secret do header, não por JWT."""
    secret = settings.TELEGRAM_WEBHOOK_SECRET
    if secret and request.headers.get("X-Telegram-Bot-Api-Secret-Token") != secret:
        return Response(status=403)

    telegram_bot.handle_update(request.data)
    return Response({"ok": True})
