from .base import *  # noqa: F401,F403
from .base import env

DEBUG = False

# Ex.: DJANGO_ALLOWED_HOSTS=api.seudominio.com
ALLOWED_HOSTS = env.list("DJANGO_ALLOWED_HOSTS")

# Ex.: CORS_ALLOWED_ORIGINS=https://seudominio.com,https://www.seudominio.com
CORS_ALLOWED_ORIGINS = env.list("CORS_ALLOWED_ORIGINS")
CSRF_TRUSTED_ORIGINS = env.list("CSRF_TRUSTED_ORIGINS", default=CORS_ALLOWED_ORIGINS)

# A VPS fica atrás do Nginx, que termina o TLS e repassa via proxy_set_header
# X-Forwarded-Proto — sem isso o Django não sabe que a conexão original é https.
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_SSL_REDIRECT = env.bool("DJANGO_SECURE_SSL_REDIRECT", default=True)
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True

# 1 dia pra começar; suba pra 31536000 (1 ano) depois de confirmar que o
# HTTPS está estável — HSTS é "pegajoso" no navegador do usuário.
SECURE_HSTS_SECONDS = env.int("DJANGO_SECURE_HSTS_SECONDS", default=86400)
SECURE_HSTS_INCLUDE_SUBDOMAINS = True

# Serve os estáticos do admin (e do DRF browsable API) sem precisar configurar
# um bloco de arquivos estáticos separado no Nginx.
MIDDLEWARE = MIDDLEWARE[:1] + ["whitenoise.middleware.WhiteNoiseMiddleware"] + MIDDLEWARE[1:]
STATIC_ROOT = BASE_DIR / "staticfiles"
STORAGES = {
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage",
    },
}
