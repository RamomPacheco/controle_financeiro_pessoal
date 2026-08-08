import json
import urllib.error
import urllib.request

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "Registra o webhook do bot do Telegram apontando pra essa API (rodar uma vez, na VPS)."

    def add_arguments(self, parser):
        parser.add_argument("api_base_url", help="URL pública e HTTPS da API, ex.: https://api.seudominio.com")

    def handle(self, *args, **options):
        token = settings.TELEGRAM_BOT_TOKEN
        if not token:
            raise CommandError("TELEGRAM_BOT_TOKEN não configurado no .env.")

        base_url = options["api_base_url"].rstrip("/")
        webhook_url = f"{base_url}/api/bot/telegram/webhook/"

        payload = {"url": webhook_url}
        if settings.TELEGRAM_WEBHOOK_SECRET:
            payload["secret_token"] = settings.TELEGRAM_WEBHOOK_SECRET

        url = f"https://api.telegram.org/bot{token}/setWebhook"
        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=10) as res:
                body = json.loads(res.read().decode("utf-8"))
        except urllib.error.URLError as exc:
            raise CommandError(f"Falha ao chamar a API do Telegram: {exc}") from exc

        if body.get("ok"):
            self.stdout.write(self.style.SUCCESS(f"Webhook configurado: {webhook_url}"))
        else:
            raise CommandError(f"Telegram recusou o webhook: {body}")
