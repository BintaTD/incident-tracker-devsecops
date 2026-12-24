FROM python:3.13-slim

WORKDIR /app

# Les dépendances d'abord : Docker les garde en cache tant qu'elles ne changent pas.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && pip uninstall -y pip

COPY app.py db.py ./
COPY templates templates
COPY static static

# L'appli ne tourne pas en root.
RUN useradd --no-create-home appli
USER appli

EXPOSE 8000

# Un seul processus : le compteur de tentatives de connexion est en mémoire.
CMD ["gunicorn", "--bind", "0.0.0.0:8000", "--workers", "1", "--threads", "4", "--no-control-socket", "app:app"]
