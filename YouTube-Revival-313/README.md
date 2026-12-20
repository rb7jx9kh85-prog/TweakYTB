# YouTube Revival 313

Tweak expérimental compilé et installé sur un iPhone2,1 ARMv7 sous iPhone OS 3.1.3 (7E18). L’application Apple et le lecteur restent en place. La lecture concerne les fichiers autorisés hébergés par le Mac. Les notices YouTube distantes sans source locale restent indisponibles à la lecture.

## Essai rapide

Double-cliquer sur Demarrer.command sur le Mac M3. Le script utilise l’IPv4 Wi-Fi privée et le port 4000. Il crée la préférence locale ch.revival.youtube313.plist, sans la transférer. Si le réseau change, conserver une sauvegarde de la préférence et la régénérer avec config.py. Ctrl-C arrête le service. Réserver ce service HTTP à un réseau privé de confiance.

Sans clé, le lanceur charge au démarrage le [flux Apple](https://www.youtube.com/feeds/videos.xml?channel_id=UCE_M8A5yxnLfW0KghEeajjw) et deux notices oEmbed de juin 2009 ([Andru Edwards](https://www.youtube.com/watch?v=E4aQpczZC00), [watchTechNews](https://www.youtube.com/watch?v=jMJkYB3CBSQ)). La recherche filtre cette sélection en mémoire et le catalogue local. Les populaires classent cette sélection par vues, les suggestions utilisent la chaîne. Les miniatures passent par le Mac avec validation HTTPS et cache de 32 JPEG. Les notices distantes restent indisponibles à la lecture. Sans Internet les sources locales restent utilisables. Le lancement direct de server.py sans --public ni clé utilise seulement les fichiers locaux.

## Rapport sur le Mac M3 et le téléphone

| Périmètre | Résultat |
|---|---|
| USB en lecture seule | iPhone2,1 ARMv7 3.1.3 7E18, Melder 0.9.9, com.apple.youtube, exécutable YouTube dans /Applications/YouTube.app |
| Installation USB | SSH via iproxy, Substrate 0.9.7114, installation dpkg, désinstallation puis réinstallation. Empreinte du binaire Apple inchangée. Melder non testé pour installer le paquet. |
| Compatibilité des tweaks | TubeFixer actif empêchait les redirections. Filtre limité à l’app Google sur le téléphone de test après sauvegarde. TubeRepair a retrouvé son filtre original. Le deb ne modifie aucun des deux. |
| Paquet final | Injection confirmée, HTTP 200, parseur natif sans erreur pour une liste de 22 lignes et une fiche. SHA-256 des fichiers installés identiques au contenu du deb. |
| Recherche physique instrumentée | YTSearchRequest appelé dans YouTube avec iPhone 3GS 2009. Trois lignes renvoyées au délégué dont deux notices indisponibles et une mire lisible. Saisie au clavier et rendu visuel à confirmer. |
| Lecteur physique instrumenté | Requêtes Range des deux mires. Sur Big Buck Bunny, saut à 300 s puis progression jusqu’à 304,4 s. Sur Endurance, pause stable à 2,7 s, reprise, saut de 5,6 à 1194,6 s et progression jusqu’à 1201,7 s. Essais par extraits, quelques retours prématurés à la fiche pendant les essais. |
| Navigation et erreurs sur 3GS | GET des quatre miniatures locales, chaînes et suggestions locales. Fiche indisponible sans requête vidéo. Arrêt du serveur observé comme erreur -1004, processus toujours actif. Relance après redémarrage du serveur. |
| Limites | Commandes automatisées par URL youtube: et par instrumentation temporaire du lecteur, retirée du paquet final. Pas de confirmation visuelle du plein écran, des boutons, du retour aux résultats ni de confirmation auditive. Historique, favoris, commentaires et playlists non validés. Aucun autre modèle testé. |
| HTTP depuis le Mac sur son IPv4 Wi-Fi | 17 notices YouTube, recherche iPhone 3GS 2009 avec deux fiches réelles et une mire, JPEG, 15 publications Apple, 14 suggestions de la chaîne pour une fiche |
| FFmpeg par HTTP | Trois mires, décodage avec son à 2, 6 et 1200 secondes respectivement. Extrait du film à 130 secondes. Aucun test visuel ou sonore sur le 3GS. |
| Simulation | Trois tests unittest, dont recherche API v3 simulée et erreur 502. Pas de clé API utilisée. |

Le film facultatif [Big Buck Bunny](https://peach.blender.org/about/) © 2008 Blender Foundation / www.bigbuckbunny.org est sous [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/). Extraire le MP4 de [l’archive officielle](https://download.blender.org/peach/bigbuckbunny_movies/BigBuckBunny_320x180.mp4.zip) puis lancer `python3 prepare.py bunny313001 --file BigBuckBunny_320x180.mp4` pour le transcoder. Aucun média inclus dans Git.

## Démarrage sur le Mac

Depuis ce dossier, avec Python 3.9+, FFmpeg et FFprobe incluant libx264 et AAC, générer trois mires originales. La dernière conversion peut prendre plusieurs minutes.

```sh
python3 prepare.py test3130001
python3 prepare.py test3130002 --height 360
python3 prepare.py long3130001
python3 check.py 127.0.0.1
```

Le test démarre et arrête son propre serveur. Pour le téléphone, remplacer l’adresse d’exemple par l’IPv4 privée réelle du Mac sur le Wi-Fi commun.

```sh
python3 config.py 192.168.1.20 > ch.revival.youtube313.plist
python3 server.py 192.168.1.20
```

Vérifier depuis le réseau http://192.168.1.20:4000/feeds/api/videos?q=iPhone+3GS+2009 puis http://192.168.1.20:4000/getvideo/test3130001 . Arrêt par Ctrl-C. HTTP en clair sans authentification, réservé à un LAN de confiance isolé, sans redirection de port. Restreindre le pare-feu au téléphone. Recherches et contenus non sensibles uniquement. Aucun compte, cookie transféré par le hook, clé API . Accès distant au catalogue YouTube désactivé par défaut.

Pour remplacer une mire, arrêter le serveur et utiliser par exemple `python3 prepare.py test3130002 --file /chemin/film.mp4 --height 360`. Adapter la notice dans catalog.json et garder les identifiants. Employer uniquement des fichiers dont le transcodage et la diffusion locale sont autorisés. Relancer les tests de référence avec les mires originales. Les médias préparés restent dans media/, quatre emplacements réutilisés, aucun cache à la demande. Les fichiers temporaires sont nettoyés en sortie normale. Déplacer hors de media/ les trois fichiers du même identifiant pour retirer une vidéo. Les notices sans source affichent INDISPONIBLE et omettent media:content.

## Sources consultées et hypothèses

Lecture statique des clones, aucun code externe exécuté ou intégré.

| Source | Licence repérée | Observation |
|---|---|---|
| [TubeRepair](https://github.com/bag-xml/TubeRepair/tree/3ed7992) | aucune explicite repérée | src/tweak/src/Tweak.x intercepte NSURL et NSMutableURLRequest, distingue HTTP GData Apple et requêtes Google |
| [TubeRepair-Client](https://github.com/ObscureMosquito/TubeRepair-Client/tree/364c39a) | aucune explicite repérée | filtre Apple com.apple.youtube et Google, NSURL URLWithString pour HTTPS |
| [Modified](https://github.com/ShahAndI123/Modified-Tuberepair-for-ios-2-6-built-in-YT-best-for-pre-iphone-4/tree/d6d11d6) | GPL v3 | serveur Python, /getvideo/ avec ou sans résolution, aucun extracteur repris |
| [tuberepair-python](https://github.com/kendoodoo/tuberepair-python/tree/dd86dc3) | GPL v3 | routes standardfeeds, videos, related, users/.../uploads et modèles Atom Media RSS MP4 yt:format 3 et 8 |
| [TubeReplacer](https://github.com/Preloading/TubeReplacer/tree/05bbe5b) | GPL v3 | architecture de remplacement côté client étudiée séparément, hors cible |

Sur 7E18, le framework YouTube génère notamment des recherches HTTP vers iphone-wu.apple.com/feeds/api/videos/ avec q, start-index, max-results et format=2,3. Le transport historique a signalé YTDeviceAuthenticator Code=1. Revival intercepte loadRequest:withDelegate:accountAuthRequired: sur YTFeedRequest pour les recherches publiques YTSearchRequest. Il construit une requête locale indépendante sans compte, en-têtes privés ni cookies. Les demandes de compte suivent le chemin Apple. Le parseur natif parseData: traite Atom et Media RSS. Pour les listes, les objets YTVideo déjà analysés sont transmis au délégué avant le filtrage de didParseData qui masquait les notices sans source. Le lecteur choisit la référence MP4 de profil 3. Ces interfaces privées sont spécifiques au build testé.

## Compilation isolée et contrôle

Lancer `sh build.sh` avec les Command Line Tools, ld-classic, ldid et dpkg. Le SDK local par défaut est ~/theos/sdks/iPhoneOS9.3.sdk (variable IOS_SDK). Aucun SDK distribué. Le script compile Revival.m sans ARC et contrôle le paquet gzip, son architecture et son minimum 3.1.3. ld-classic avertit que la cible est ancienne et identifie plusieurs stubs .tbd du SDK comme simulateur. Le Mach-O produit est ARMv7 et dépend de Foundation, CoreFoundation, libobjc et libSystem. MSHookMessageEx est résolu dynamiquement. Aucun changement de Xcode.

### Installation et retour arrière à valider

1. Exécuter `sh mac.sh`. Confirmer le 3GS et son build. Vérifier sur l’appareil firmware, mobilesubstrate, MSHookMessageEx, les bibliothèques et symboles importés indiqués par build.sh. Arrêter si une dépendance manque.
2. Dans repo, contrôler `shasum -a 256 -c SHA256SUMS` avec une somme obtenue indépendamment. Examiner le deb avec dpkg-deb -I et -c. Deux fichiers seulement dans /Library/MobileSubstrate/DynamicLibraries, Revival.plist et Revival.dylib. Aucun script de maintenance. En présence de TubeFixer, sauvegarder son filtre et désactiver son injection pour com.apple.youtube avant l’essai. Restaurer le filtre sauvegardé au retrait si cette modification a été faite.
3. Fermer YouTube. Sauvegarder les deux chemins et /var/mobile/Library/Preferences/ch.revival.youtube313.plist s’ils existent. Interrompre en cas de conflit ou version déjà installée. Copier la préférence générée dans ce dernier chemin, propriétaire mobile, mode 0644. Transférer le deb par USB et installer localement avec Melder après vérification des actions proposées. Aucun changement de paquet essentiel ou du jailbreak.
4. Ouvrir YouTube depuis SpringBoard, rechercher iPhone 3GS 2009, choisir Mire A pour tester la tonalité et l’image. Suivre la matrice ci-dessous.
5. Pour annuler, fermer YouTube, retirer uniquement ch.revival.youtube313 avec Melder ou `dpkg -r ch.revival.youtube313`. Retirer la préférence créée pour le test ou restaurer sa sauvegarde. Vérifier les chemins, puis relancer YouTube.

Après validation, exécuter `python3 index.py packages/youtube-revival313_0.1.0_iphoneos-arm.deb` avec dpkg-scanpackages. Sans argument, le script génère un dépôt vide. Les index fournis référencent le paquet expérimental. Release est non signé. Ne pas ajouter ce dépôt à un client exigeant une signature sans le signer. Avant toute diffusion, signer Release avec une clé de publication maîtrisée, par exemple `gpg --armor --detach-sign -o repo/Release.gpg repo/Release`. Vérifier la signature avec une empreinte connue indépendamment, puis SHA256 de Packages et du deb sur le Mac avant transfert local. Ne désactiver aucune validation. Compatibilité Melder à éprouver.

## Matrice de recette

| Étape | Contrôle serveur | Recette manuelle complémentaire |
|---|---|---|
| Installation | deb contrôlé sur Mac | vérifier firmware, Substrate existant et dépendances dans Melder, interrompre si modification Essential |
| Lancement | config.py écrit Host | placer la plist dans /var/mobile/Library/Preferences/ avec propriétaire mobile, rouvrir l’app Apple, confirmer le processus et le filtre |
| Recherche et détails | check.py cherche iPhone 3GS 2009, suit la fiche et le JPEG | titre Mire A, vignette et fiche lisibles |
| Lecture | MP4 faststart, HEAD, 206, 416 et décodage FFmpeg | image, tonalité 440 Hz, pause, reprise et déplacement |
| Suite | Mire B 360p et Endurance 1202 s | seconde lecture, déplacement à 20 min et fin |
| Onglets | sélection, populaires, uploads, related | affichage, navigation et historique après relance |
| Erreurs | Archive indisponible, 404 et 400 | notice explicite, serveur arrêté, retour sans plantage |
| Retrait | arrêter le serveur | retirer uniquement ch.revival.youtube313 et sa plist de préférences, vérifier retour initial et app intacte |



## Découverte YouTube facultative

Activer YouTube Data API v3 sur un projet Google et limiter la clé à cette API. Dans Terminal sur le Mac, avec zsh, saisir la clé localement à l’invite masquée. Remplacer l’IP par celle du Mac.

```zsh
read -rs 'YOUTUBE_API_KEY?Clé YouTube Data API v3 '
YOUTUBE_API_KEY="$YOUTUBE_API_KEY" python3 server.py 192.168.1.20
unset YOUTUBE_API_KEY
```

Les recherches sont alors transmises à Google depuis le Mac. Tous les clients du LAN ayant accès au port peuvent consommer le quota. Limiter ce port au téléphone. Les résultats locaux précèdent jusqu’à 50 résultats YouTube. Les onglets de sélection utilisent mostPopular. Cache mémoire de 32 réponses pendant cinq minutes. Une erreur API renvoie HTTP 502. Relancer sans clé pour revenir au mode local.

Les fiches YouTube sont marquées INDISPONIBLE pour la lecture native et contiennent un lien officiel pour navigateur compatible. Les miniatures sont relayées par le Mac. Le catalogue distant ne fournit aucun fichier au lecteur Apple. Tests simulés avec `python3 -m unittest -v`. Documentation [search.list](https://developers.google.com/youtube/v3/docs/search/list) et [videos.list](https://developers.google.com/youtube/v3/docs/videos/list).
