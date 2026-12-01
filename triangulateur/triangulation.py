"""Triangulation d'un ensemble de points 2D, entrée et sortie au format binaire.

Formats (big-endian) :
- PointSet : nombre de points (`>I`), puis pour chaque point x et y (`>ff`).
- Triangles : le PointSet à l'identique, puis le nombre de triangles (`>I`),
  puis pour chaque triangle les indices de ses 3 sommets (`>III`).

Algorithme : triangulation par balayage. Les points sont triés de gauche à
droite ; chaque nouveau point est hors de l'enveloppe convexe déjà construite,
on le relie donc à toutes les arêtes de l'enveloppe qu'il « voit ».
Coût : O(n log n) pour le tri, puis O(n) pour la construction.
"""

import struct
from math import isfinite


class PointSetNonConforme(ValueError):
    """Le binaire reçu ne respecte pas le format PointSet (données corrompues)."""


def decoder_pointset(donnees):
    """Renvoie la liste des points (x, y) contenus dans un PointSet binaire.

    Lève PointSetNonConforme si l'entête est absente ou si la taille des
    données ne correspond pas au nombre de points annoncé.
    """
    if len(donnees) < 4:
        raise PointSetNonConforme("PointSet non conforme : entête incomplète")
    (nb_points,) = struct.unpack_from(">I", donnees)
    if len(donnees) != 4 + 8 * nb_points:
        raise PointSetNonConforme(
            f"PointSet non conforme : l'entête annonce {nb_points} points "
            f"mais les données font {len(donnees)} octets"
        )
    coordonnees = struct.unpack_from(f">{2 * nb_points}f", donnees, 4)
    return list(zip(coordonnees[0::2], coordonnees[1::2], strict=True))


def _orientation(a, b, c):
    """Renvoie >0 si c est à gauche de a→b, <0 s'il est à droite, 0 si aligné."""
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def _calculer_triangles(points):
    """Renvoie les triangles (triplets d'indices dans `points`).

    Les doublons sont ignorés : seul le premier indice d'un point est utilisé.
    Lève ValueError si une coordonnée est NaN ou infinie, s'il y a moins de
    3 points distincts ou s'ils sont tous alignés.
    """
    # 0. Un point NaN ou infini n'a pas de position : calcul impossible.
    if not all(isfinite(x) and isfinite(y) for x, y in points):
        raise ValueError("Coordonnées invalides : NaN ou infini")

    # 1. Doublons : on garde le premier indice de chaque point distinct.
    premiers = {}
    for indice, point in enumerate(points):
        premiers.setdefault(point, indice)
    if len(premiers) < 3:
        raise ValueError(
            f"Taille insuffisante : {len(premiers)} point(s) distinct(s), il en faut 3"
        )

    # 2. Tri de gauche à droite (puis de bas en haut à x égal).
    ordre = sorted(premiers.values(), key=points.__getitem__)

    # 3. Premiers points : on avance tant qu'ils sont sur la même droite.
    a, b = points[ordre[0]], points[ordre[1]]
    k = 2
    while k < len(ordre) and _orientation(a, b, points[ordre[k]]) == 0:
        k += 1
    if k == len(ordre):
        raise ValueError("Points alignés : aucun triangle n'est possible")

    # Le premier point hors de la droite forme un éventail avec les points alignés.
    sommet = ordre[k]
    triangles = [(ordre[i], ordre[i + 1], sommet) for i in range(k - 1)]

    # 4. Enveloppe convexe en liste chaînée circulaire, sens anti-horaire.
    chaine = ordre[:k]
    if _orientation(a, b, points[sommet]) < 0:
        chaine.reverse()
    enveloppe = [*chaine, sommet]
    suivant = [0] * len(points)
    precedent = [0] * len(points)
    for j, s in enumerate(enveloppe):
        suivant[s] = enveloppe[(j + 1) % len(enveloppe)]
        precedent[s] = enveloppe[j - 1]

    # 5. Ajout des points restants : chacun voit des arêtes de l'enveloppe
    #    autour du dernier point ajouté ; on crée un triangle par arête visible.
    #    Une arête est visible si le point est strictement à sa droite
    #    (un point aligné ne donne pas de triangle plat).
    dernier = sommet
    for nouveau in ordre[k + 1 :]:
        p = points[nouveau]
        haut = dernier
        while _orientation(points[haut], points[suivant[haut]], p) < 0:
            triangles.append((haut, suivant[haut], nouveau))
            haut = suivant[haut]
        bas = dernier
        while _orientation(points[precedent[bas]], points[bas], p) < 0:
            triangles.append((precedent[bas], bas, nouveau))
            bas = precedent[bas]
        # Les sommets entre `bas` et `haut` sont désormais à l'intérieur.
        suivant[bas] = nouveau
        precedent[nouveau] = bas
        suivant[nouveau] = haut
        precedent[haut] = nouveau
        dernier = nouveau

    return triangles


def encoder_triangles(pointset, triangles):
    """Renvoie le binaire Triangles : le PointSet `pointset`, puis les triangles.

    `pointset` est le PointSet binaire (recopié tel quel), `triangles` une
    liste de triplets d'indices de sommets.
    """
    indices = [i for triangle in triangles for i in triangle]
    return pointset + struct.pack(f">I{len(indices)}I", len(triangles), *indices)


def triangulation(donnees):
    """Triangule un PointSet binaire et renvoie le résultat au format Triangles.

    La réponse commence par le PointSet reçu, inchangé.
    Lève PointSetNonConforme (sous-classe de ValueError) si le binaire est
    invalide, et ValueError si la triangulation est impossible (coordonnée
    NaN ou infinie, moins de 3 points distincts, points tous alignés).
    """
    points = decoder_pointset(donnees)
    return encoder_triangles(donnees, _calculer_triangles(points))
