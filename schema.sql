CREATE TABLE utilisateurs (
    id           INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    nom          TEXT NOT NULL UNIQUE,
    mot_de_passe TEXT NOT NULL,  -- haché, jamais en clair
    role         TEXT NOT NULL CHECK (role IN ('demandeur', 'analyste'))
);

CREATE TABLE tickets (
    id             INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    date_creation  TIMESTAMP NOT NULL DEFAULT (now() AT TIME ZONE 'Europe/Paris'),
    demandeur_id   INTEGER NOT NULL REFERENCES utilisateurs (id),
    intervenant_id INTEGER REFERENCES utilisateurs (id),
    statut         TEXT NOT NULL DEFAULT 'émis'
                   CHECK (statut IN ('émis', 'en cours', 'résolu', 'faux positif')),

    objet          VARCHAR(100) NOT NULL,
    categorie      TEXT NOT NULL,
    details        TEXT NOT NULL,
    date_incident  TIMESTAMP NOT NULL,
    ip_machine     INET,
    origine        TEXT NOT NULL,

    impact         TEXT NOT NULL CHECK (impact IN ('faible', 'moyen', 'élevé')),
    urgence        TEXT NOT NULL CHECK (urgence IN ('faible', 'moyen', 'élevé')),

    notes_internes TEXT NOT NULL DEFAULT '',
    resolution     TEXT NOT NULL DEFAULT ''
);
