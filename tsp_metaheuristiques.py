import csv
import math
import random
from collections import deque

# lire le fichier csv
villes = []
with open("algeria_20_cities_xy.csv", encoding="utf-8") as f:
    for ligne in csv.DictReader(f):
        villes.append((ligne["city"], float(ligne["x_km"]), float(ligne["y_km"])))

n = len(villes)
depart = next(i for i, v in enumerate(villes) if v[0] == "Algiers")
autres = [i for i in range(n) if i != depart]   # villes sans alger
m = len(autres)

# matrice des distances
D = [[math.hypot(villes[a][1] - villes[b][1], villes[a][2] - villes[b][2])
      for b in range(n)] for a in range(n)]

# tous les echanges possibles entre deux positions
mouvements = [(i, j) for i in range(m) for j in range(i + 1, m)]


# distance totale (alger -> villes -> alger)
def cout(sol):
    trajet = [depart] + sol
    total = 0
    for i in range(len(trajet) - 1):
        total += D[trajet[i]][trajet[i + 1]]
    return total + D[trajet[-1]][depart]


# solution au hasard
def solution_aleatoire():
    sol = autres[:]
    random.shuffle(sol)
    return sol


# echanger deux villes
def echanger(sol, i, j):
    voisin = sol[:]
    voisin[i], voisin[j] = voisin[j], voisin[i]
    return voisin


# meilleur voisin (on peut ignorer des mouvements interdits)
def meilleur_voisin(sol, interdits=()):
    best_v, best_c, best_m = None, float("inf"), None
    for mv in mouvements:
        if mv in interdits:
            continue
        v = echanger(sol, mv[0], mv[1])
        c = cout(v)
        if c < best_c:
            best_v, best_c, best_m = v, c, mv
    return best_v, best_c, best_m


# 1) recherche aleatoire
def recherche_aleatoire(nb_iter=100000):
    meilleur = solution_aleatoire()
    meilleur_cout = cout(meilleur)
    for _ in range(nb_iter):
        s = solution_aleatoire()
        c = cout(s)
        if c < meilleur_cout:               # garder le meilleur
            meilleur, meilleur_cout = s, c
    return meilleur, meilleur_cout


# 2) recherche locale
def recherche_locale(nb_iter=1000):
    courant = solution_aleatoire()
    meilleur, meilleur_cout = courant[:], cout(courant)
    for _ in range(nb_iter):
        courant, c, _ = meilleur_voisin(courant)    # on prend le meilleur voisin
        if c < meilleur_cout:                       # garder le meilleur vu
            meilleur, meilleur_cout = courant[:], c
    return meilleur, meilleur_cout


# 3) hill climbing escalade
def hill_climbing():
    courant = solution_aleatoire()
    c_courant = cout(courant)
    while True:
        voisin, c, _ = meilleur_voisin(courant)
        if c < c_courant:                   # on monte seulement si c'est mieux
            courant, c_courant = voisin, c
        else:                               # sinon on s'arrete (minimum local)
            break
    return courant, c_courant


# 4) recuit simule
def recuit_simule(p0=0.8, alpha=0.995, t_min=0.01, par_palier=100):
    courant = solution_aleatoire()
    c_courant = cout(courant)
    meilleur, meilleur_cout = courant[:], c_courant

    
    deltas = []
    for _ in range(200):
        i, j = random.sample(range(m), 2)
        d = cout(echanger(courant, i, j)) - c_courant
        if d > 0:
            deltas.append(d)
    t = -(sum(deltas) / len(deltas)) / math.log(p0)

    while t > t_min:
        for _ in range(par_palier):
            i, j = random.sample(range(m), 2)       # voisin au hasard
            voisin = echanger(courant, i, j)
            c = cout(voisin)
            delta = c - c_courant
            # accepter si mieux, sinon avec la probabilite e^(-delta/t)
            if delta < 0 or math.exp(-delta / t) >= random.random():
                courant, c_courant = voisin, c
                if c_courant < meilleur_cout:
                    meilleur, meilleur_cout = courant[:], c_courant
        t = alpha * t                               # refroidissement
    return meilleur, meilleur_cout


# 5) tabu search
def tabu_search(nb_iter=500, taille_tabou=10):
    courant = solution_aleatoire()
    meilleur, meilleur_cout = courant[:], cout(courant)
    tabou = deque(maxlen=taille_tabou)      # garde les derniers mouvements dans liiiste tabou 
    for _ in range(nb_iter):
        courant, c, mv = meilleur_voisin(courant, tabou)    # sans les mouvements tabous
        tabou.append(mv)
        if c < meilleur_cout:
            meilleur, meilleur_cout = courant[:], c
    return meilleur, meilleur_cout


# selection par tournoi
def tournoi(pop, couts, k=3):
    choisis = random.sample(range(len(pop)), k)
    return pop[min(choisis, key=lambda i: couts[i])]


# croisement ox (garde une permutation valide)
def croisement(p1, p2):
    a, b = sorted(random.sample(range(m), 2))
    enfant = [None] * m
    enfant[a:b + 1] = p1[a:b + 1]                   # morceau du parent 1
    reste = [v for v in p2 if v not in enfant[a:b + 1]]
    k = 0
    for i in range(m):                              # le reste vient du parent 2
        if enfant[i] is None:
            enfant[i] = reste[k]
            k += 1
    return enfant


# 6) algorithme genetique
def algo_genetique(taille_pop=100, nb_gen=500, p_croisement=0.8, p_mutation=0.1):
    pop = [solution_aleatoire() for _ in range(taille_pop)]
    meilleur, meilleur_cout = None, float("inf")
    for _ in range(nb_gen):
        couts = [cout(s) for s in pop]
        i_best = couts.index(min(couts))
        if couts[i_best] < meilleur_cout:           # garder le meilleur
            meilleur, meilleur_cout = pop[i_best][:], couts[i_best]
        nouvelle = [meilleur[:]]                    # le meilleur passe direct
        while len(nouvelle) < taille_pop:
            p1 = tournoi(pop, couts)
            p2 = tournoi(pop, couts)
            if random.random() < p_croisement:      # croisement
                enfant = croisement(p1, p2)
            else:
                enfant = p1[:]
            if random.random() < p_mutation:        # mutation : echange de 2 villes
                i, j = random.sample(range(m), 2)
                enfant = echanger(enfant, i, j)
            nouvelle.append(enfant)
        pop = nouvelle
    return meilleur, meilleur_cout


# afficher un resultat
def afficher(nom, sol, c):
    print("\n" + nom)
    print(" -> ".join(villes[i][0] for i in [depart] + sol) + " -> " + villes[depart][0])
    print("distance totale : %.2f km" % c)


methodes = [
    ("recherche aleatoire", recherche_aleatoire),
    ("recherche locale", recherche_locale),
    ("hill climbing", hill_climbing),
    ("recuit simule", recuit_simule),
    ("tabu search", tabu_search),
    ("algorithme genetique", algo_genetique),
]

resume = []
for nom, fonction in methodes:
    sol, c = fonction()
    afficher(nom, sol, c)
    resume.append((nom, c))

# comparaison finale
print("\ncomparaison :")
for nom, c in sorted(resume, key=lambda x: x[1]):
    print("%-22s %.2f km" % (nom, c))
