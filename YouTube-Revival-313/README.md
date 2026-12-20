# YouTube Revival 313

Prototype pour l’application Apple déjà présente dans /Applications/YouTube.app, iPhone2,1, OS 3.1.3 7E18. Serveur local de démonstration. L’intégration native reste expérimentale. Aucun paquet installable validé.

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

Pour remplacer une mire, arrêter le serveur et utiliser par exemple `python3 prepare.py test3130002 --file /chemin/film.mp4 --height 360`. Adapter la notice dans catalog.json et garder les identifiants. Employer uniquement des fichiers dont le transcodage et la diffusion locale sont autorisés. Relancer les tests de référence avec les mires originales. Les médias préparés restent dans media/, trois emplacements réutilisés, aucun cache à la demande. Les fichiers temporaires sont nettoyés en sortie normale. Déplacer hors de media/ les trois fichiers du même identifiant pour retirer une vidéo. Les notices sans source affichent INDISPONIBLE et omettent media:content.

## Sources consultées et hypothèses

Lecture statique des clones, aucun code externe exécuté ou intégré.

| Source | Licence repérée | Observation |
|---|---|---|
| [TubeRepair](https://github.com/bag-xml/TubeRepair/tree/3ed7992) | aucune explicite repérée | src/tweak/src/Tweak.x intercepte NSURL et NSMutableURLRequest, distingue HTTP GData Apple et requêtes Google |
| [TubeRepair-Client](https://github.com/ObscureMosquito/TubeRepair-Client/tree/364c39a) | aucune explicite repérée | filtre Apple com.apple.youtube et Google, NSURL URLWithString pour HTTPS |
| [Modified](https://github.com/ShahAndI123/Modified-Tuberepair-for-ios-2-6-built-in-YT-best-for-pre-iphone-4/tree/d6d11d6) | GPL v3 | serveur Python, /getvideo/ avec ou sans résolution, aucun extracteur repris |
| [tuberepair-python](https://github.com/kendoodoo/tuberepair-python/tree/dd86dc3) | GPL v3 | routes standardfeeds, videos, related, users/.../uploads et modèles Atom Media RSS MP4 yt:format 3 et 8 |
| [TubeReplacer](https://github.com/Preloading/TubeReplacer/tree/05bbe5b) | GPL v3 | architecture de remplacement côté client étudiée séparément, hors cible |

Le bundle, le chemin réseau et les formats acceptés par 7E18 restent à confirmer en lecture seule sur appareil. Hypothèse de travail : NSURLConnection transporte les GET HTTP publics gdata.youtube.com. Le hook reconstruit une requête limitée pour les flux, sans recopier les en-têtes. HTTPS et authentification restent intacts. Le lecteur doit suivre media:content vers /getvideo/ID. Un autre transport, une validation préalable du client ou un besoin de 3GP pourraient bloquer ce parcours. Aucun émulateur de connexion. Les onglets populaires utilisent l’ordre éditorial local et les suggestions le même auteur. Historique laissé à Apple, OAuth, favoris, commentaires et playlists différés.

## Compilation isolée et contrôle

Sur une installation Theos indépendante avec compilateur Apple compatible ARMv7, SDK autorisé iPhoneOS3.1.3.sdk dans THEOS/sdks, outils Mach-O, ldid, dpkg et Substrate, exporter THEOS puis lancer `sh build.sh`. Aucun remplacement de Xcode. Le script demande une cible et un minimum 3.1.3, contrôle filtre, architecture, version minimale et compression gzip, puis affiche les bibliothèques. Comparer otool -L et les symboles importés aux bibliothèques réellement présentes avant distribution. Si une condition échoue, arrêter la distribution. Aucun besoin prévu de Sileo, AppSync ou PreferenceLoader.

Après validation, exécuter `python3 index.py packages/youtube-revival313_0.1.0_iphoneos-arm.deb` avec dpkg-scanpackages. Sans argument, le script génère un dépôt vide. Les index fournis sont vides et non signés. Avant toute diffusion, signer Release avec une clé de publication maîtrisée, par exemple `gpg --armor --detach-sign -o repo/Release.gpg repo/Release`. Vérifier la signature avec une empreinte connue indépendamment, puis SHA256 de Packages et du deb sur le Mac avant transfert local. Ne désactiver aucune validation. Compatibilité Melder à éprouver.

## Matrice de recette

| Étape | Contrôle serveur | À vérifier sur le vrai 3GS |
|---|---|---|
| Installation | aucun deb disponible | vérifier firmware, Substrate existant et dépendances dans Melder, interrompre si modification Essential |
| Lancement | config.py écrit Host | placer la plist dans /var/mobile/Library/Preferences/ avec propriétaire mobile, rouvrir l’app Apple, confirmer le processus et le filtre |
| Recherche et détails | check.py cherche iPhone 3GS 2009, suit la fiche et le JPEG | titre Mire A, vignette et fiche lisibles |
| Lecture | MP4 faststart, HEAD, 206, 416 et décodage FFmpeg | image, tonalité 440 Hz, pause, reprise et déplacement |
| Suite | Mire B 360p et Endurance 1202 s | seconde lecture, déplacement à 20 min et fin |
| Onglets | sélection, populaires, uploads, related | affichage, navigation et historique après relance |
| Erreurs | Archive indisponible, 404 et 400 | notice explicite, serveur arrêté, retour sans plantage |
| Retrait | arrêter le serveur | retirer uniquement ch.revival.youtube313 et sa plist de préférences, vérifier retour initial et app intacte |

Aucun accès USB, test de Melder, compilation Apple ou contrôle du LAN physique dans le cloud Linux.

## Découverte YouTube facultative

Activer YouTube Data API v3 sur un projet Google et limiter la clé à cette API. Dans Terminal sur le Mac, avec zsh, saisir la clé localement à l’invite masquée. Remplacer l’IP par celle du Mac.

```zsh
read -rs 'YOUTUBE_API_KEY?Clé YouTube Data API v3 '
YOUTUBE_API_KEY="$YOUTUBE_API_KEY" python3 server.py 192.168.1.20
unset YOUTUBE_API_KEY
```

Les recherches sont alors transmises à Google depuis le Mac. Tous les clients du LAN ayant accès au port peuvent consommer le quota. Limiter ce port au téléphone. Les résultats locaux précèdent jusqu’à 50 résultats YouTube. Les onglets de sélection utilisent mostPopular. Cache mémoire de 32 réponses pendant cinq minutes. Une erreur API renvoie HTTP 502. Relancer sans clé pour revenir au mode local.

Les fiches YouTube sont marquées INDISPONIBLE pour la lecture native et contiennent un lien officiel pour navigateur compatible. Les miniatures HTTPS peuvent échouer sur 3.1.3. Le catalogue distant ne fournit aucun fichier au lecteur Apple. Tests simulés avec `python3 -m unittest -v`. Documentation [search.list](https://developers.google.com/youtube/v3/docs/search/list) et [videos.list](https://developers.google.com/youtube/v3/docs/videos/list).
