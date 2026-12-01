# RETEX — Triangulator

Pour l'implémentation, je me suis fait aider par un assistant IA (Claude Code),
avec une règle : il pouvait écrire du code, mais il
n'avait le droit ni de modifier un test ni de prendre une décision seul. Tous
les changements de tests faits après le rendu 2 sont notés, avec leur raison,
dans [`EVOLUTION_TESTS.md`](EVOLUTION_TESTS.md).

## Ce qui a bien marché

Le point dont je suis le plus content : aucun test existant n'a dû être corrigé
pour passer. Les 29 tests rouges du rendu 2 sont passés au vert tels quels. Ils
fixaient des choses précises (messages d'erreur, codes HTTP, format binaire), et
ça a suffi pour guider l'implémentation.

Le plus délicat était qu'une triangulation n'est pas unique : un carré a deux
diagonales possibles. Je ne voulais pas figer une seule réponse. Sur les petits
cas, les tests comparent donc les triangles triés (`triangles_normalises`) et
acceptent toutes les solutions valides. Sur les gros, ils vérifient des
propriétés : le bon nombre de triangles, tous les points utilisés, pas de
triangle plat, la bonne aire totale, pas de chevauchement. Ces tests marchent
quel que soit l'algorithme, et c'est ce qui m'a laissé libre de le choisir
ensuite.

Mocker le PointSetManager (en remplaçant `urllib.request.urlopen`) m'a permis de
tester tous les cas réseau sans lancer de serveur : PSM injoignable, 404, données
corrompues, réponse vide. Les tests restent rapides et donnent toujours le même
résultat.

Les cas limites prévus dans le plan se sont révélés être les bons, et ils ont
tous servi : 0, 1 ou 2 points, points alignés, doublons, entête qui ne correspond
pas aux données.

Enfin, les tests m'ont obligé à bien séparer les erreurs 500 et 503. Un PointSet
valide mais vide (500) et des données corrompues (503) levaient tous les deux une
`ValueError`. Pour que les tests passent, il a fallu créer une sous-classe,
`PointSetNonConforme`.

## Ce qui a moins bien marché

Mon plan était trop vague par endroits. « Les Triangles est bien le résultat
attendu » ne dit pas comment le vérifier quand plusieurs réponses sont correctes.
J'ai dû le comprendre en écrivant les tests.

J'ai aussi oublié des choses qui étaient pourtant écrites :

- le sujet demande de mesurer la performance de la triangulation **et** de la
  conversion binaire, mais je n'avais prévu que la triangulation ;
- je testais « PSM injoignable » et « PSM qui répond 404 », mais pas le cas où le
  PSM répond avec une erreur (sa spec prévoit un 503 quand sa base est en panne).
  C'est le rapport de couverture qui me l'a montré.

Ces deux cas ont été ajoutés pendant l'implémentation.

Et j'avais choisi mes seuils de performance au hasard. J'avais fixé 60 s pour
100 000 points sans rien mesurer. Au final le code met 0,4 s, donc ce test ne
servait presque à rien. Je l'ai resserré à 5 s, à partir de vraies mesures.

## Choix techniques

**Big-endian pour le format binaire** (`struct` avec `">"`). Le sujet ne dit pas
dans quel ordre écrire les octets. J'ai pris le big-endian parce que c'est l'ordre
habituel des protocoles réseau, et un test vérifie les octets un par un pour que
ce choix soit écrit quelque part.

**Une triangulation par balayage, pas Delaunay.** Les points sont triés de gauche
à droite, puis chacun est relié aux côtés de l'enveloppe convexe qu'il « voit ».
C'est simple et rapide (O(n log n)), mais les triangles peuvent être très
allongés. Ce n'est pas un problème ici, puisque le sujet demande seulement une
triangulation valide.

**Le décodage et l'encodage sont des fonctions publiques** (`decoder_pointset`,
`encoder_triangles`), pour pouvoir les tester et les chronométrer à part.

## Limites connues

- Les tests vérifient qu'une triangulation est valide, pas qu'elle est « belle ».
  Des triangles très allongés passent sans problème.
- Les seuils de performance dépendent de la machine. Sur un ordinateur plus lent,
  un test de perf peut échouer alors que le code n'a pas changé.
- Les tests de l'API dépendent d'un détail du code : le mock ne fonctionne que si
  le code appelle bien `urllib.request.urlopen` en passant par le module.

## Ce que je ferais autrement

- J'écrirais le plan sous forme de contrats : pour chaque cas, l'entrée exacte et
  la sortie attendue (code HTTP, message d'erreur), au lieu de phrases générales.
- Je relirais le sujet et les deux specs OpenAPI ligne par ligne pour en tirer la
  liste des cas, au lieu de partir de mon intuition. Mes deux oublis y étaient
  écrits.
- Je testerais le format binaire seul dès le départ. Quand un test échoue, on sait
  tout de suite si le problème vient du format ou de l'algorithme.
- Je ne fixerais plus de seuil de perf sans avoir mesuré. Je ferais d'abord un
  test qui mesure, puis je mettrais les seuils une fois le code écrit.

## Mon expérience personnelle

Avant ce TP, je n'avais pas l'habitude d'écrire des tests. J'en avais très peu
fait, et quand j'en écrivais, c'était sans vraiment y faire attention. Le
« test first » était complètement nouveau pour moi.

Au début, c'était difficile. Écrire des tests pour un code qui n'existe pas encore
oblige à réfléchir à tout ce qu'il doit faire, et surtout à tout ce qui peut mal
se passer, sans pouvoir l'essayer.

On le voit déjà entre mon plan et le rendu de la séance 4 : les tests que j'ai
finalement écrits sont assez différents de ce que j'avais prévu dans `PLAN.md`.
Certains cas ont changé de sens (les doublons), d'autres n'étaient pas de vrais
cas d'échec, et j'ai dû ajouter des outils auxquels je n'avais pas pensé
(vérifier qu'aucun triangle n'en chevauche un autre, accepter plusieurs bonnes
réponses).

Je n'ai pas pu penser à tout, et `EVOLUTION_TESTS.md` le montre : j'ai dû ajouter
plusieurs tests pendant l'implémentation (perf de la conversion, PSM qui répond
une erreur, coordonnées NaN ou infinies…). Le cas NaN est le plus parlant : sans
test, le code renvoyait un résultat faux sans aucune erreur, et je ne l'aurais
jamais vu.

C'est justement ce qui a changé ma façon de voir les tests. Pour moi, ce n'est
plus une vérification qu'on fait à la fin, mais une façon de réfléchir à ce que
le code doit faire avant de l'écrire. Et le fait que les tests évoluent n'est
pas un échec. C'est normal, tant que chaque changement est justifié.

Je ne me trouve pas spécialement bon en tests, mais ça va beaucoup mieux grâce au
cours et à ce TP. Je sais qu'il me reste encore beaucoup de chemin à parcourir
dans le monde du test.
