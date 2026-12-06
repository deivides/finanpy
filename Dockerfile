# Finanpy - imagem da aplicação (PRD Sprint 10).
# Mesma versão de Python do .venv de desenvolvimento.
FROM python:3.14-slim

ENV PYTHONDONTWRITEBYTECODE=1     PYTHONUNBUFFERED=1     PIP_NO_CACHE_DIR=1     PIP_DISABLE_PIP_VERSION_CHECK=1     SQLITE_PATH=/app/data/db.sqlite3

WORKDIR /app

# Dependências primeiro, para aproveitar o cache das camadas.
# O requirements.txt é UTF-16 (gerado no PowerShell); o pip detecta pelo BOM.
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

# Arquivos estáticos (admin do Django) em STATIC_ROOT; pasta do banco.
RUN python manage.py collectstatic --noinput     && mkdir -p /app/data

EXPOSE 8000

# Aplica as migrations e sobe o servidor de desenvolvimento do Django,
# como define a tarefa 10.2.4 (um servidor de produção, como o gunicorn,
# seria uma dependência nova, fora do escopo do PRD).
CMD ["sh", "-c", "python manage.py migrate --noinput && python manage.py runserver 0.0.0.0:8000"]
