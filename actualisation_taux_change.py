import json
import requests
from datetime import datetime
from sqlmodel import Field, SQLModel, create_engine, Session


# 1. Définition du modèle (La table)
class TauxChange(SQLModel, table=True):
    id: int = Field(default=None, primary_key=True)
    monnaie: str = Field(index=True)
    taux: float
    date: datetime = Field(default_factory=datetime.now)


# 2. Configuration de la base de données
engine = create_engine("postgresql://devadmin:azerty@localhost:5432/taux_change")

# Création de la table si elle n'existe pas
SQLModel.metadata.create_all(engine)

# 3. Récupération des données API
url = "https://api.frankfurter.app/latest?from=EUR"
try:
    response = requests.get(url)
    response.raise_for_status()  # Vérifie si la requête a réussi
    data = response.json()

    # Sauvegarde locale JSON
    with open('actualisation_taux_change.json', 'w') as f:
        json.dump(data, f, indent=4)

    # 4. Insertion en base de données avec SQLModel
    with Session(engine) as session:
        date_mtn = datetime.now()
        for monnaie, taux in data['rates'].items():
            # On crée un objet pour chaque ligne
            nouvelle_entree = TauxChange(monnaie=monnaie, taux=taux, date=date_mtn)
            session.add(nouvelle_entree)

        session.commit()
        print(f"Succès : {len(data['rates'])} taux insérés en base.")

except Exception as e:
    print(f"Erreur lors du processus : {e}")