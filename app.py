import ipaddress
import os
from datetime import datetime
from functools import wraps

import click
from flask import (Flask, abort, flash, g, redirect, render_template, request,
                   session, url_for)
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_wtf.csrf import CSRFProtect
from werkzeug.exceptions import HTTPException
from werkzeug.security import check_password_hash, generate_password_hash

from db import fermer_connexion, get_db

app = Flask(__name__)

# La clé signe le cookie de session. Sans elle, l'appli refuse de démarrer.
app.config["SECRET_KEY"] = os.environ["SECRET_KEY"]
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
# À mettre à 1 quand l'appli sera servie en HTTPS.
app.config["SESSION_COOKIE_SECURE"] = os.environ.get("COOKIE_SECURE") == "1"
app.config["MAX_CONTENT_LENGTH"] = 100 * 1024  # 100 Ko par requête

# Ajoute un jeton secret à chaque formulaire (protection CSRF).
CSRFProtect(app)

# Compte les requêtes par adresse IP (protection contre la force brute).
limiter = Limiter(get_remote_address, app=app, storage_uri="memory://")

app.teardown_appcontext(fermer_connexion)

# Valeurs autorisées. Le serveur refuse tout le reste.
STATUTS = ["émis", "en cours", "résolu", "faux positif"]
CATEGORIES = ["hameçonnage", "logiciel malveillant", "accès non autorisé",
              "fuite de données", "autre"]
ORIGINES = ["SIEM", "antivirus", "signalement d'un utilisateur"]
NIVEAUX = ["faible", "moyen", "élevé"]

# Sert à vérifier un mot de passe même quand l'utilisateur n'existe pas.
HASH_FACTICE = generate_password_hash("aucun-utilisateur")

@app.after_request
def ajouter_entetes(reponse):
    """Ajoute les en-têtes de sécurité à chaque réponse."""
    reponse.headers["Content-Security-Policy"] = (
        "default-src 'self'; form-action 'self'; "
        "frame-ancestors 'none'; object-src 'none'; base-uri 'none'"
    )
    reponse.headers["X-Content-Type-Options"] = "nosniff"
    reponse.headers["X-Frame-Options"] = "DENY"
    reponse.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    reponse.headers["Cross-Origin-Opener-Policy"] = "same-origin"
    reponse.headers["Cross-Origin-Embedder-Policy"] = "require-corp"
    reponse.headers["Cross-Origin-Resource-Policy"] = "same-origin"
    return reponse


# --- Outils -----------------------------------------------------------------

def calculer_priorite(impact, urgence):
    """Additionne les deux niveaux (1 à 3 chacun) pour obtenir la priorité."""
    score = NIVEAUX.index(impact) + 1 + NIVEAUX.index(urgence) + 1
    if score == 6:
        return "critique"
    if score == 5:
        return "élevée"
    if score >= 3:
        return "moyenne"
    return "faible"


# Rend la fonction utilisable dans les pages HTML.
app.jinja_env.globals["calculer_priorite"] = calculer_priorite


def lire_champ(nom):
    """Lit un champ de formulaire, sans espaces autour ni caractère nul."""
    return request.form.get(nom, "").replace("\x00", "").strip()


def valider_ticket():
    """Contrôle le formulaire de création. Renvoie (données, erreurs)."""
    donnees = {nom: lire_champ(nom) for nom in
               ["objet", "categorie", "details", "date_incident",
                "ip_machine", "origine", "impact", "urgence"]}
    erreurs = []

    if not 1 <= len(donnees["objet"]) <= 100:
        erreurs.append("L'objet doit faire entre 1 et 100 caractères.")
    if not 1 <= len(donnees["details"]) <= 5000:
        erreurs.append("Les détails doivent faire entre 1 et 5000 caractères.")
    if donnees["categorie"] not in CATEGORIES:
        erreurs.append("La catégorie est invalide.")
    if donnees["origine"] not in ORIGINES:
        erreurs.append("L'origine de l'alerte est invalide.")
    if donnees["impact"] not in NIVEAUX or donnees["urgence"] not in NIVEAUX:
        erreurs.append("L'impact ou l'urgence est invalide.")

    try:
        datetime.strptime(donnees["date_incident"], "%Y-%m-%dT%H:%M")
    except ValueError:
        erreurs.append("La date de l'incident est invalide.")

    # L'IP est facultative : un demandeur ne la connaît pas toujours.
    if donnees["ip_machine"]:
        try:
            ipaddress.ip_address(donnees["ip_machine"])
        except ValueError:
            erreurs.append("L'adresse IP est invalide.")

    return donnees, erreurs


# --- Utilisateur connecté et droits -----------------------------------------

@app.before_request
def charger_utilisateur():
    """Avant chaque requête, relit l'utilisateur et son rôle dans la base."""
    g.utilisateur = None
    if "utilisateur_id" in session:
        g.utilisateur = get_db().execute(
            "SELECT id, nom, role FROM utilisateurs WHERE id = %s",
            (session["utilisateur_id"],),
        ).fetchone()


def connexion_requise(vue):
    @wraps(vue)
    def verifier(*args, **kwargs):
        if g.utilisateur is None:
            return redirect(url_for("connexion"))
        return vue(*args, **kwargs)
    return verifier


def analyste_requis(vue):
    @wraps(vue)
    @connexion_requise
    def verifier(*args, **kwargs):
        if g.utilisateur["role"] != "analyste":
            abort(403)
        return vue(*args, **kwargs)
    return verifier


# --- Connexion --------------------------------------------------------------

@app.route("/connexion", methods=["GET", "POST"])
@limiter.limit("5 per minute", methods=["POST"])
def connexion():
    if request.method == "POST":
        utilisateur = get_db().execute(
            "SELECT id, mot_de_passe FROM utilisateurs WHERE nom = %s",
            (lire_champ("nom"),),
        ).fetchone()

        hash_attendu = utilisateur["mot_de_passe"] if utilisateur else HASH_FACTICE
        mot_de_passe_ok = check_password_hash(
            hash_attendu, request.form.get("mot_de_passe", ""))

        if utilisateur and mot_de_passe_ok:
            session.clear()
            session["utilisateur_id"] = utilisateur["id"]
            return redirect(url_for("accueil"))

        # Même message dans les deux cas : on ne révèle pas quels noms existent.
        flash("Nom d'utilisateur ou mot de passe incorrect.")

    return render_template("connexion.html")


@app.route("/deconnexion", methods=["POST"])
def deconnexion():
    session.clear()
    return redirect(url_for("connexion"))


# --- Tickets ----------------------------------------------------------------

@app.route("/")
@connexion_requise
def accueil():
    if g.utilisateur["role"] == "analyste":
        return redirect(url_for("liste_tickets"))
    return redirect(url_for("nouveau_ticket"))


@app.route("/tickets/nouveau", methods=["GET", "POST"])
@connexion_requise
def nouveau_ticket():
    donnees = {}

    if request.method == "POST":
        donnees, erreurs = valider_ticket()

        if not erreurs:
            ticket = get_db().execute(
                """
                INSERT INTO tickets (objet, categorie, details, date_incident,
                                     ip_machine, origine, impact, urgence,
                                     demandeur_id)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING id
                """,
                (donnees["objet"], donnees["categorie"], donnees["details"],
                 donnees["date_incident"], donnees["ip_machine"] or None,
                 donnees["origine"], donnees["impact"], donnees["urgence"],
                 g.utilisateur["id"]),
            ).fetchone()
            flash(f"Ticket n° {ticket['id']} créé.")
            return redirect(url_for("accueil"))

        for erreur in erreurs:
            flash(erreur)

    return render_template("nouveau_ticket.html", donnees=donnees,
                           categories=CATEGORIES, origines=ORIGINES,
                           niveaux=NIVEAUX)


@app.route("/tickets")
@analyste_requis
def liste_tickets():
    recherche = request.args.get("q", "").replace("\x00", "").strip()
    tickets = get_db().execute(
        """
        SELECT t.id, t.objet, t.statut, t.impact, t.urgence, t.date_creation,
               d.nom AS demandeur
        FROM tickets t
        JOIN utilisateurs d ON d.id = t.demandeur_id
        WHERE t.objet ILIKE %s
        ORDER BY t.date_creation DESC
        """,
        (f"%{recherche}%",),
    ).fetchall()
    return render_template("liste_tickets.html", tickets=tickets,
                           recherche=recherche)


@app.route("/tickets/<int:ticket_id>")
@analyste_requis
def voir_ticket(ticket_id):
    ticket = get_db().execute(
        """
        SELECT t.*, d.nom AS demandeur, i.nom AS intervenant
        FROM tickets t
        JOIN utilisateurs d ON d.id = t.demandeur_id
        LEFT JOIN utilisateurs i ON i.id = t.intervenant_id
        WHERE t.id = %s
        """,
        (ticket_id,),
    ).fetchone()
    if ticket is None:
        abort(404)
    return render_template("ticket.html", ticket=ticket, statuts=STATUTS)


@app.route("/tickets/<int:ticket_id>/traiter", methods=["POST"])
@analyste_requis
def traiter_ticket(ticket_id):
    statut = lire_champ("statut")
    notes = lire_champ("notes_internes")
    resolution = lire_champ("resolution")
    if statut not in STATUTS or len(notes) > 5000 or len(resolution) > 5000:
        abort(400)

    # Le premier analyste qui traite le ticket en devient l'intervenant.
    resultat = get_db().execute(
        """
        UPDATE tickets
        SET statut = %s, notes_internes = %s, resolution = %s,
            intervenant_id = COALESCE(intervenant_id, %s)
        WHERE id = %s
        """,
        (statut, notes, resolution, g.utilisateur["id"], ticket_id),
    )
    if resultat.rowcount == 0:
        abort(404)
    flash("Ticket mis à jour.")
    return redirect(url_for("voir_ticket", ticket_id=ticket_id))


# --- Erreurs ----------------------------------------------------------------

MESSAGES = {
    400: "La requête est invalide. Recharge la page et réessaie.",
    403: "Tu n'as pas le droit d'accéder à cette page.",
    404: "Cette page n'existe pas.",
    429: "Trop de tentatives. Attends une minute.",
}


@app.errorhandler(HTTPException)
def afficher_erreur(erreur):
    message = MESSAGES.get(erreur.code, "Une erreur est survenue.")
    return render_template("erreur.html", message=message), erreur.code


# --- Commande pour créer un compte ------------------------------------------

@app.cli.command("creer-utilisateur")
@click.argument("nom")
@click.argument("role", type=click.Choice(["demandeur", "analyste"]))
@click.password_option("--mot-de-passe", prompt="Mot de passe")
def creer_utilisateur(nom, role, mot_de_passe):
    """Crée un compte. Il n'y a pas d'inscription depuis le site."""
    if len(mot_de_passe) < 12:
        raise click.ClickException("Il faut au moins 12 caractères.")
    resultat = get_db().execute(
        """
        INSERT INTO utilisateurs (nom, mot_de_passe, role)
        VALUES (%s, %s, %s)
        ON CONFLICT (nom) DO NOTHING
        """,
        (nom, generate_password_hash(mot_de_passe), role),
    )
    if resultat.rowcount == 0:
        raise click.ClickException("Ce nom est déjà pris.")
    click.echo(f"Compte {nom} ({role}) créé.")
