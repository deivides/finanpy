# Finanpy - imagem da aplicação (PRD RNF20, Sprint 20).
# Uma imagem só: produção (gunicorn, docker-compose.prod.yml) e o
# desenvolvimento opcional (docker-compose.yml sobrescreve o comando com o
# runserver). Mesma versão de Python do .venv de desenvolvimento.
FROM python:3.14-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    SQLITE_PATH=/app/data/db.sqlite3 \
    WEB_CONCURRENCY=3

WORKDIR /app

# Dependências primeiro, para aproveitar o cache das camadas.
COPY requirements.txt .
RUN pip install -r requirements.txt

# Usuário sem privilégios para rodar a aplicação.
RUN groupadd --system finanpy \
    && useradd --system --gid finanpy --home-dir /app --no-create-home finanpy

COPY --chown=finanpy:finanpy . .

# Estáticos com nome versionado e compressão (whitenoise) em STATIC_ROOT;
# pasta do SQLite (usado só sem POSTGRES_DB). A chave abaixo existe só
# para o collectstatic rodar no build; a de verdade vem do ambiente.
RUN SECRET_KEY=collectstatic-only-build-key DEBUG=False \
    python manage.py collectstatic --noinput \
    && mkdir -p /app/data \
    && chown -R finanpy:finanpy /app/staticfiles /app/data

USER finanpy

EXPOSE 8000

# Saudável quando /health/ responde 200 (banco acessível, RNF25). O Host é
# o primeiro de ALLOWED_HOSTS e o X-Forwarded-Proto evita o redirect para
# HTTPS, como numa requisição que chega pelo Caddy.
HEALTHCHECK --interval=30s --timeout=5s --start-period=40s --retries=3 \
    CMD python -c "import os, sys, urllib.request; host = (os.environ.get('ALLOWED_HOSTS') or 'localhost').split(',')[0].strip().lstrip('.') or 'localhost'; req = urllib.request.Request('http://127.0.0.1:8000/health/', headers={'Host': host, 'X-Forwarded-Proto': 'https'}); sys.exit(0 if urllib.request.urlopen(req, timeout=4).status == 200 else 1)"

# Ao subir: migrations, tabela do cache (RNF28; idempotente) e o gunicorn
# com WEB_CONCURRENCY workers (padrão 3) e log de acesso em stdout.
CMD ["sh", "-c", "python manage.py migrate --noinput && python manage.py createcachetable && exec gunicorn core.wsgi:application --bind 0.0.0.0:8000 --workers ${WEB_CONCURRENCY:-3} --access-logfile - --error-logfile -"]
