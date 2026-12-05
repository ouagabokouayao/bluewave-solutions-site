# Doctrine BlueWave — compétences, extensions et outils

Emplacement imposé par les contrôles du dépôt : un fichier d'instructions à la
racine est interdit et doit rester ignoré par Git. Ce document est donc versionné
ici, sous `.claude/`, répertoire déjà suivi.

**Convention de chargement : il n'est pas lu automatiquement.** Chaque lot doit
commencer par sa lecture. Un ordre de lot peut s'y référer d'une ligne :
« appliquer la doctrine `.claude/doctrine-outils.md` ».

---

## 1. Doctrine de mobilisation des compétences

**Principe : ne jamais travailler à mains nues quand une compétence spécialisée
existe.** Au début de chaque lot, avant d'écrire la première ligne, établir
l'inventaire de ce qui est disponible dans l'environnement d'exécution :

- compétences (`skills`) activées sur le compte et compétences locales du dépôt ;
- extensions (`plugins`) installées ;
- connecteurs, et pour chacun son état réel : connecté, à reconnecter, actif
  dans la session ;
- outils présents dans le conteneur : navigateur automatisable, interpréteurs,
  client Git, client HTTP.

Puis, dans le rapport de fin de lot, **distinguer trois catégories** :

1. **mobilisées** — avec l'usage précis qui en a été fait et ce qu'il a produit ;
2. **disponibles, non mobilisées** — avec la raison (hors périmètre, absence de
   mandat) ;
3. **manquantes** — avec le coût mesuré de leur absence et la démarche
   d'activation.

Une compétence disponible et pertinente qui n'a pas été mobilisée est un défaut
de méthode, pas une économie.

### Compétences à solliciter systématiquement

| besoin | moyen |
|---|---|
| Rendu, accessibilité, débordements, interactions | navigateur automatisable, sur serveur HTTP local — jamais `file://` |
| Revue de sécurité d'un diff | compétence de revue de sécurité, sur un agent distinct |
| Revue de code et simplification | compétences de revue dédiées |
| État GitHub, CI, journaux, annotations | client HTTP GitHub en REST |
| Étalonnage concurrentiel, veille factuelle | recherche web |

### Règle de non-substitution

Un connecteur métier (messagerie, diffusion, CRM) n'est **jamais** appelé sans
mandat explicite du lot en cours, même lorsqu'il est connecté et actif. La
disponibilité technique ne vaut pas autorisation.

---

## 2. La batterie qualité du dépôt est la première compétence

Avant tout outil externe, exécuter les contrôles du dépôt. Ils encodent des
décisions prises antérieurement et valent mieux qu'un outil générique.

Contrôles locaux reproductibles :

```
quality/scripts/quality_check.py            quality/scripts/check_preactivation.py
quality/scripts/check_secrets.py            quality/scripts/check_brand_assets.py
quality/scripts/check_home_conservation.py  quality/scripts/radar_check.py
quality/scripts/update_manifest.py --check  quality/scripts/verify_manifest.py
quality/scripts/build_dist.py               quality/scripts/check_dist.py
quality/scripts/dist_manifest.py --check    quality/scripts/check_profile.py A
quality/tests/experience.test.mjs           quality/tests/actualites-status.test.mjs
python3 -m unittest discover -s quality/tests
```

**Ces contrôles ne couvrent pas tout le workflow.** Le workflow d'intégration
compte davantage d'étapes, dont plusieurs suites de bout en bout qui exigent des
paquets installés depuis le registre npm. Quand ce registre est injoignable,
elles sont inexécutables localement.

**Conséquence impérative :** ne jamais présenter un résultat local vert comme une
garantie que l'intégration passera. Énoncer explicitement quelles étapes n'ont
pas pu être rejouées et pourquoi.

---

## 3. Modification des gardes

Trois gardes protègent le contenu : la conservation du socle, les contrôles de
qualité, et le test de l'accueil.

- **Jamais affaiblir une garde en silence.** Un contrôle supprimé sans
  remplacement est une régression, pas une simplification.
- **Relocaliser plutôt que retirer.** Quand une page change de rôle, le contrôle
  suit le contenu ; il ne disparaît pas avec l'ancienne page.
- **Inscrire chaque modification au registre.** Les fichiers du socle ont une
  empreinte épinglée assortie d'un motif. Toute évolution assumée s'y inscrit,
  datée et motivée. C'est le mécanisme prévu : l'utiliser, pas le contourner.
- **Un contrôle de code n'est pas un registre.** Lorsqu'une règle est écrite en
  dur et non dans une liste d'autorisations, sa modification relève d'une
  décision du donneur d'ordre, jamais d'une initiative d'exécution.
- Les contrôles de secrets, d'intégrité et de posture de prépublication ne sont
  jamais touchés.

---

## 4. Contraintes permanentes de contenu

- **Ne jamais inventer** : client, mission, partenaire, mandat, référence,
  équipe, implantation, financement, label, agrément, certification, résultat.
- **Ne jamais inventer** d'identifiant légal : SIREN, SIRET, RCS, TVA, Kbis,
  immatriculation, capital libéré, agrément.
- Statut factuel à conserver : **SASU en cours de constitution**.
- Les cas d'application sont **illustratifs et non contractuels**. Une
  organisation nommée situe un contexte ; elle n'est ni cliente, ni partenaire,
  ni engagée. Aucun tarif public, aucun logo de tiers.
- **Posture de prépublication** : `noindex, nofollow` sur toutes les pages,
  `robots.txt` fermé, point de collecte nul, lettre de veille et vérification
  anti-robot fermées, zéro mesure d'audience. Aucune ouverture sans ordre
  explicite.
- En cas de doute sur le droit d'exploitation d'une image : ne pas l'utiliser.
  Ne pas réintroduire de visuel interne sans validation.
- Aucune fusion, aucun déploiement, aucune modification DNS sans validation
  propriétaire.

---

## 5. Méthode de mesure

- **Mesurer le contenu, pas la fenêtre.** Comparer la largeur du document à
  celle de la fenêtre dépend de la version du navigateur. Vérifier plutôt, pour
  chaque élément feuille, que son contenu ne dépasse pas sa boîte : le résultat
  est indépendant du moteur de rendu et désigne directement la cause.
- **Largeurs de recette** : 320, 375, 390, 768, 1024 et 1440 px. La plus étroite
  est la plus révélatrice.
- **Servir en HTTP**, jamais en `file://` : ce dernier produit des erreurs de
  console et des échecs de requête qui n'existent pas en conditions réelles et
  masquent les vrais défauts.
- **Distinguer un défaut d'un artefact d'environnement** avant de le signaler :
  vérifier si l'échec se reproduit sur la branche de référence.
- **Un test rouge n'est pas forcément un défaut du code servi.** Chercher la
  dépendance au temps, à l'ordre d'exécution ou à une dépendance absente avant
  de conclure.
- **Ne jamais neutraliser un test** pour obtenir du vert : ni suppression, ni
  mise en sommeil, ni assouplissement d'assertion. Corriger la cause.

---

## 6. Restitution

- Rapport dans la conversation, sans fichier de rapport supplémentaire.
- Les écarts, réserves et limites sont énoncés, pas lissés.
- Une erreur d'analyse antérieure est corrigée explicitement.
- Les captures de recette accompagnent toute modification visuelle, sur
  ordinateur et sur mobile.

---

## 7. Environnement d'exécution — ce qui manque et comment l'ouvrir

L'environnement cloud par défaut n'autorise ni les gestionnaires de paquets ni
aucun domaine. Deux conséquences récurrentes, à signaler plutôt qu'à contourner.

### Registre de paquets

Sans lui, `npm ci` échoue, `node_modules` reste vide, et les suites de bout en
bout du workflow sont inexécutables localement. Ouverture : menu de
l'environnement cloud dans la barre de titre de la session, **Edit**, section
**Network access**, cocher **Allow package managers**. La case couvre les
registres usuels sans avoir à les énumérer.

### Accès Cloudflare

Nécessaire à toute préproduction réelle. Deux éléments, tous deux dans **Edit** :

1. **Network access → Allowed domains** : ajouter l'hôte du Worker de
   préproduction, en laissant **Allow package managers** coché.
2. **Network secrets** : y déposer un jeton d'API à portée restreinte pour
   `api.cloudflare.com`. Enregistrer un secret pour un hôte autorise cet hôte
   du même geste : il est inutile de l'ajouter aussi aux domaines.

Le jeton est saisi par le propriétaire dans le formulaire prévu. Il n'est jamais
demandé, affiché, journalisé ni collé dans une conversation. Une nouvelle
session le prend en compte.

Référence : https://code.claude.com/docs/en/cloud-environments#network-access
