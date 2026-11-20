"""API HTTP du Triangulator (voir `api/triangulator.yml`).

L'adresse du PointSetManager se règle avec la variable d'environnement
`PSM_URL` (par défaut `http://localhost:5000`).
"""

import os
import urllib.error
import urllib.request
import uuid

from flask import Flask, Response, jsonify

from triangulateur.triangulation import PointSetNonConforme, triangulation

app = Flask(__name__)

PSM_URL = os.environ.get("PSM_URL", "http://localhost:5000")


def _erreur(statut, code, message):
    """Construit une réponse d'erreur JSON `{code, message}` conforme à la spec."""
    return jsonify(code=code, message=message), statut


@app.get("/triangulation/<point_set_id>")
def get_triangulation(point_set_id):
    """Récupère le PointSet auprès du PSM et renvoie sa triangulation en binaire."""
    # 1. L'identifiant doit être un UUID, vérifié avant tout appel au PSM.
    try:
        point_set_id = str(uuid.UUID(point_set_id))
    except ValueError:
        return _erreur(400, "INVALID_ID", "Le PointSetID n'est pas un UUID valide.")

    # 2. Récupération du PointSet auprès du PSM.
    url = f"{PSM_URL}/pointset/{point_set_id}"
    try:
        with urllib.request.urlopen(url) as reponse:
            donnees = reponse.read()
    except urllib.error.HTTPError as erreur:
        # HTTPError hérite de URLError : elle doit être traitée en premier.
        if erreur.code == 404:
            return _erreur(404, "NOT_FOUND", "PointSet inconnu du PointSetManager.")
        return _erreur(
            503, "PSM_ERROR", f"Le PointSetManager a répondu {erreur.code}."
        )
    except urllib.error.URLError:
        return _erreur(503, "PSM_UNAVAILABLE", "PointSetManager injoignable.")

    # 3. Triangulation : données corrompues → 503, calcul impossible → 500.
    try:
        resultat = triangulation(donnees)
    except PointSetNonConforme as erreur:
        return _erreur(503, "INVALID_POINTSET", str(erreur))
    except ValueError as erreur:
        return _erreur(500, "TRIANGULATION_FAILED", str(erreur))

    return Response(resultat, mimetype="application/octet-stream")
