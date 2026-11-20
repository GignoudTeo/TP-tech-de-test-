"""Tests de performance de la triangulation, exclus de `make unit_test`."""

import random
import struct
import time

import pytest
from outils import decoder_triangles

from triangulateur.triangulation import (
    decoder_pointset,
    encoder_triangles,
    triangulation,
)

GRAINE = 42
TAILLES = [10, 100, 1000, 10000, 100000]


def seuil_conversion(nb_points):
    """Temps maximal accepté pour une conversion binaire de N points.

    Mesuré à environ 0,003 s pour 10 000 points et 0,07 s pour 100 000 :
    les seuils gardent une marge d'environ x15 pour les machines plus lentes.
    """
    return 0.1 if nb_points <= 10000 else 1.0


def generer_pointset_aleatoire(nb_points):
    """Génère un PointSet binaire valide et reproductible de N points."""
    generateur = random.Random(GRAINE)
    data = [struct.pack(">I", nb_points)]  # Entête : nombre de points
    for _ in range(nb_points):
        x = generateur.uniform(0.0, 100.0)
        y = generateur.uniform(0.0, 100.0)
        data.append(struct.pack(">ff", x, y))
    return b"".join(data)


@pytest.mark.perf
@pytest.mark.parametrize("nb_points", [10, 100, 1000, 10000, 100000])
def test_performance_triangulation(nb_points):
    """Mesure le temps de triangulation selon le nombre de points."""
    point_set_bytes = generer_pointset_aleatoire(nb_points)

    start_time = time.perf_counter()
    result = triangulation(point_set_bytes)
    execution_time = time.perf_counter() - start_time

    # Contrôlé hors chronomètre : un résultat vide ne doit pas passer pour rapide.
    assert decoder_triangles(result)

    # Assertions de temps (les seuils seront à ajuster selon votre algo final)
    if nb_points <= 1000:
        assert execution_time < 0.5
    elif nb_points <= 10000:
        assert execution_time < 5.0
    else:
        # Mesuré à environ 0,4 s pour 100 000 points : marge d'environ x12.
        assert execution_time < 5.0


@pytest.mark.perf
@pytest.mark.parametrize("nb_points", TAILLES)
def test_performance_decodage_pointset(nb_points):
    """Mesure le temps de lecture d'un PointSet binaire selon sa taille."""
    point_set_bytes = generer_pointset_aleatoire(nb_points)

    start_time = time.perf_counter()
    points = decoder_pointset(point_set_bytes)
    execution_time = time.perf_counter() - start_time

    # Contrôlé hors chronomètre : tous les points doivent avoir été lus.
    assert len(points) == nb_points
    assert execution_time < seuil_conversion(nb_points)


@pytest.mark.perf
@pytest.mark.parametrize("nb_points", TAILLES)
def test_performance_encodage_triangles(nb_points):
    """Mesure le temps d'écriture du binaire Triangles selon la taille."""
    point_set_bytes = generer_pointset_aleatoire(nb_points)
    # Une triangulation de N points compte au plus 2N triangles : on encode
    # ce pire cas. Les triplets n'ont pas besoin d'être de vrais triangles,
    # seul l'encodage est mesuré.
    triangles = [(i, i + 1, i + 2) for i in range(2 * nb_points)]

    start_time = time.perf_counter()
    result = encoder_triangles(point_set_bytes, triangles)
    execution_time = time.perf_counter() - start_time

    # Contrôlé hors chronomètre : la taille doit correspondre au format.
    assert len(result) == len(point_set_bytes) + 4 + 12 * len(triangles)
    assert execution_time < seuil_conversion(nb_points)
