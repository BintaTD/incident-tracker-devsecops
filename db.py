import os

import psycopg
from flask import g
from psycopg.rows import dict_row


def get_db():
    """Ouvre la connexion à PostgreSQL, une seule fois par requête."""
    if "db" not in g:
        g.db = psycopg.connect(
            host=os.environ["DB_HOST"],
            dbname=os.environ["DB_NAME"],
            user=os.environ["DB_USER"],
            password=os.environ["DB_PASSWORD"],
            row_factory=dict_row,  # une ligne = un dictionnaire
            autocommit=True,       # chaque requête SQL est enregistrée aussitôt
        )
    return g.db


def fermer_connexion(erreur=None):
    """Appelée par Flask à la fin de chaque requête."""
    db = g.pop("db", None)
    if db is not None:
        db.close()
