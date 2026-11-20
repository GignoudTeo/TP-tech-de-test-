"""Tests de la conversion binaire, séparée du calcul des triangles."""

import pytest
from outils import decoder_triangles, encoder_pointset

from triangulateur.triangulation import (
    PointSetNonConforme,
    decoder_pointset,
    encoder_triangles,
)

# 3 points : (0.0, 0.0), (1.0, 0.0), (0.0, 1.0), écrits octet par octet.
POINTSET_3_POINTS = (
    b"\x00\x00\x00\x03"
    b"\x00\x00\x00\x00\x00\x00\x00\x00"
    b"\x3f\x80\x00\x00\x00\x00\x00\x00"
    b"\x00\x00\x00\x00\x3f\x80\x00\x00"
)

# ==========================================
# DÉCODAGE : binaire PointSet -> points
# ==========================================


def test_decoder_pointset_3points():
    """Vérifie que chaque coordonnée est lue au bon endroit (big-endian)."""
    assert decoder_pointset(POINTSET_3_POINTS) == [(0.0, 0.0), (1.0, 0.0), (0.0, 1.0)]


def test_decoder_pointset_vide():
    """Vérifie qu'un PointSet de 0 point est valide et donne une liste vide."""
    assert decoder_pointset(b"\x00\x00\x00\x00") == []


def test_decoder_pointset_aller_retour():
    """Vérifie que décoder ce qui a été encodé redonne les mêmes points."""
    # Valeurs exactement représentables en float 32 bits : pas d'arrondi.
    points = [(-2.25, 1.5), (1e6, -0.125), (0.0, -3.0), (42.5, 7.75)]
    assert decoder_pointset(encoder_pointset(points)) == points


@pytest.mark.parametrize(
    "donnees",
    [
        b"",  # aucun octet
        b"\x00\x00",  # entête tronquée
        b"\x00\x00\x00\x02" + b"\x00" * 8,  # annonce 2 points, en contient 1
        b"\x00\x00\x00\x01" + b"\x00" * 9,  # 1 octet en trop
    ],
    ids=["vide", "entete_tronquee", "points_manquants", "octet_en_trop"],
)
def test_decoder_pointset_non_conforme(donnees):
    """Vérifie que tout binaire mal formé est refusé avec l'erreur dédiée."""
    with pytest.raises(PointSetNonConforme, match="PointSet non conforme"):
        decoder_pointset(donnees)


# ==========================================
# ENCODAGE : PointSet + triangles -> binaire Triangles
# ==========================================


def test_encoder_triangles_octets_exacts():
    """Vérifie octet par octet la partie triangles (big-endian, 4 octets par nombre)."""
    resultat = encoder_triangles(POINTSET_3_POINTS, [(0, 1, 2)])
    assert resultat == (
        POINTSET_3_POINTS
        + b"\x00\x00\x00\x01"  # 1 triangle
        + b"\x00\x00\x00\x00"  # indice 0
        + b"\x00\x00\x00\x01"  # indice 1
        + b"\x00\x00\x00\x02"  # indice 2
    )


def test_encoder_triangles_sans_triangle():
    """Vérifie qu'une liste vide donne le nombre de triangles 0 et rien après."""
    resultat = encoder_triangles(POINTSET_3_POINTS, [])
    assert resultat == POINTSET_3_POINTS + b"\x00\x00\x00\x00"


def test_encoder_triangles_grand_indice():
    """Vérifie qu'un indice sur plusieurs octets garde l'ordre big-endian."""
    resultat = encoder_triangles(b"\x00\x00\x00\x00", [(0, 1, 70000)])
    # 70000 = 0x00011170
    assert resultat.endswith(b"\x00\x01\x11\x70")


def test_encoder_triangles_relu_par_le_client():
    """Vérifie que plusieurs triangles sont relus dans l'ordre par un client."""
    pointset = encoder_pointset([(0, 0), (1, 0), (0, 1), (1, 1)])
    triangles = [(0, 1, 2), (1, 3, 2)]
    resultat = encoder_triangles(pointset, triangles)
    assert resultat.startswith(pointset)
    assert decoder_triangles(resultat) == triangles
