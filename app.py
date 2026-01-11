from typing import Union
from fastapi import FastAPI, HTTPException
from datetime import datetime
from sqlmodel import Field, SQLModel, create_engine, Session, text, select

# On réutilise les mêmes paramètres que ton script d'insertion
engine = create_engine("postgresql://devadmin:azerty@localhost:5432/taux_change")

app = FastAPI()

# On redéclare le modèle pour que FastAPI le connaisse
class TauxChange(SQLModel, table=True):
    id: int = Field(default=None, primary_key=True)
    monnaie: str = Field(index=True)
    taux: float
    date: datetime = Field(default_factory=datetime.now)

@app.get("/health")
def health_check():
    health_status = {
        "status": "ok",
        "database": "disconnected",
        "timestamp": datetime.now().isoformat()
    }

    try:
        # On ouvre une session et on exécute une requête ultra simple
        with Session(engine) as session:
            # text("SELECT 1") est la requête la plus légère possible pour tester une connexion
            session.exec(text("SELECT 1"))
            health_status["database"] = "connected"
    except Exception as e:
        # Si la BDD est éteinte ou le mot de passe faux, on change le statut
        health_status["status"] = "error"
        health_status["database"] = f"error: {str(e)}"
        # On retourne un code 503 (Service Unavailable) car l'app ne peut pas fonctionner sans BDD
        raise HTTPException(status_code=503, detail=health_status)

    return health_status

@app.get("/taux/{monnaie}")
def selection_taux(monnaie: str):
    monnaie_upper = monnaie.upper()

    with Session(engine) as session:
        statement = select(TauxChange).where(TauxChange.monnaie == monnaie_upper)

        # 2. On exécute et on récupère le premier résultat (le plus récent)
        # On trie par ID descendant pour avoir le dernier taux inséré
        statement = statement.order_by(TauxChange.id.desc())
        resultat = session.exec(statement).first()

        # 3. Si on ne trouve rien, on renvoie une erreur 404
        if not resultat:
            raise HTTPException(status_code=404, detail=f"Monnaie '{monnaie_upper}' non trouvée")

        return {
            "monnaie": resultat.monnaie,
            "taux": resultat.taux
        }

@app.get("/taux")
def selection_tout_taux():
    with Session(engine) as session:
        # 1. On trouve d'abord quelle est la date la plus récente dans la table
        # Cela évite de mélanger les taux d'aujourd'hui avec ceux d'hier
        subquery = select(TauxChange.date).order_by(TauxChange.id.desc()).limit(1)
        derniere_date = session.exec(subquery).first()

        if not derniere_date:
            raise HTTPException(status_code=404, detail="Aucune donnée trouvée")

        # 2. ON UTILISE .all() pour récupérer TOUTES les lignes
        # On filtre par la date trouvée plus haut pour avoir le dernier "snapshot"
        statement = select(TauxChange).where(TauxChange.date == derniere_date).order_by(TauxChange.monnaie.asc())
        resultats = session.exec(statement).all() # <--- Très important : .all() et non .first()

        # 3. On construit la liste complète
        reponse = []
        for r in resultats:
            reponse.append({
                "monnaie": r.monnaie,
                "taux": r.taux
            })

        return reponse

@app.get("/taux_brut")
def tout_sans_filtre():
    with Session(engine) as session:
        # On prend tout, sans condition
        return session.exec(select(TauxChange)).all()
