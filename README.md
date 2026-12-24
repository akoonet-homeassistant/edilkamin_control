<img src="custom_components/edilkamin_control/brand/icon.png" alt="Edilkamin Control" width="96" align="right">

# Edilkamin Control

[![HACS Default](https://img.shields.io/badge/HACS-Default-41BDF5.svg)](https://hacs.xyz/)
![Version](https://img.shields.io/github/v/release/akoonet-homeassistant/edilkamin_control)

🇫🇷 [Français](#français) · 🇬🇧 [English](#english)

---

## Français

Programmation et pilotage d'un poêle à granulés **Edilkamin** dans Home Assistant, pour un poêle commandé par un **ESP32 en Bluetooth / MQTT** (firmware dérivé de [netmb/Edilkamin_BT](https://github.com/netmb/Edilkamin_BT)).

L'intégration remplace une série d'automatisations : elle applique des programmations horaires (consigne, Marche / Stand-by, puissance, ventilations, silence), respecte les réglages faits à la main, vérifie que le poêle a bien pris les ordres, et envoie un **planning de secours** à l'ESP32 pour que le poêle continue de suivre ses horaires si Home Assistant s'arrête.

Elle n'intervient pas sur le poêle lui-même : tout passe par les entités publiées par le firmware.

![Carte](docs/screenshots/carte.png)

**Sommaire** : [Avertissement](#️-avertissement) · [Fonctions](#fonctions) · [Prérequis](#prérequis) · [Installation](#installation) · [Carte](#carte) · [Référence](#référence)

### ⚠️ Avertissement

- **Utilisation à vos risques et périls.** Ce projet est fourni « tel quel », sans aucune garantie. Il pilote un poêle à granulés, y compris son allumage et son extinction, et demande d'installer un firmware sur un ESP32. Il ne remplace ni les sécurités du poêle, ni son entretien, ni un détecteur de monoxyde de carbone. Vérifiez son comportement en étant présent avant de vous y fier.
- **Responsabilité.** L'auteur dégage toute responsabilité en cas de bug, de panne, de perte de données ou de tout autre dommage lié à son utilisation.
- **Projet indépendant.** L'auteur n'est pas affilié à Edilkamin. Ce projet n'est ni approuvé ni soutenu par cette société.
- **Compatibilité.** Une mise à jour de Home Assistant ou du firmware peut empêcher le projet de fonctionner. Consultez les notes de version avant de mettre à jour.

### Fonctions

#### Programmations

- **Programmations** (10 au maximum) : nom, début, fin (début = fin : toute la journée, plage pouvant passer minuit), jours de la semaine et jours fériés, consigne, mode Marche, Stand-by ou Arrêt, puissance (Auto ou P1 à P5), ventilation 1, ventilation 2, silence (Relax). En cas de chevauchement, la programmation la plus haute dans la liste l'emporte.
- **Mode Arrêt** : le poêle est éteint au début de la plage (une seule fois) et la programmation ne l'allume pas pendant la plage ; consigne, puissance, ventilations et silence ne servent pas. Rallumé à la main, il reste allumé jusqu'au prochain changement. Placée en haut de la liste, une programmation en Arrêt l'emporte sur les autres (vacances, par exemple) ; « Si absent » peut aussi désigner une programmation en Arrêt pour éteindre le poêle quand la maison est vide. Le planning de secours de l'ESP32 applique aussi ce mode à partir du firmware 2026.12.1 ; avec un firmware plus ancien, une programmation en Arrêt n'y est pas envoyée (elle serait prise pour du Stand-by).
- **Allumage et extinction** : passage hors programmation → programmation, réactivation de la programmation, forçage, et début ou fin de plage quand le poêle est éteint alors que la programmation est en Marche, ou en Stand-by avec une température sous la consigne. Hors programmation, le poêle est éteint (une seule fois, au changement).
- **Programmation forcée** : une programmation appliquée tout de suite, jusqu'au prochain début ou fin de plage.
- **Jours fériés** : avec le calendrier de l'intégration Jours fériés (Holiday) de Home Assistant, une programmation peut être cochée « Jours fériés ». Un jour férié, seules les programmations cochées s'appliquent, à la place de celles du jour de la semaine ; si aucune n'est cochée, le jour de la semaine s'applique. Sans ce calendrier, la case ne peut pas être cochée.
- **Si absent** : avec une ou plusieurs entités de présence (alarme, personnes, zone, interrupteur…), chaque programmation peut être remplacée par une autre quand la maison est vide.

#### Réglages faits à la main

- **Dérogation de consigne** : une consigne changée à la main est gardée jusqu'au prochain changement de la programmation (début ou fin de plage, autre programmation appliquée, forçage, passage hors programmation) ou jusqu'à une modification de la consigne en cours.
- **Réglages manuels** : ventilations, puissance, stand-by ou marche/arrêt changés à la main (carte, tableau de bord, application, assistant vocal ou télécommande) ne sont plus renvoyés jusqu'au prochain début ou fin de plage. Bouton « Rendre la main ». Une puissance que le poêle remet de lui-même à « Auto » hors de la phase de marche (arrêt, allumage, extinction), et les valeurs relues au retour de l'ESP32, ne comptent pas comme réglage manuel. La puissance de la programmation est renvoyée dès que le poêle passe en marche.
- **Silence manuel** : Relax activé à la main est prioritaire jusqu'à minuit.

#### Fenêtres ouvertes

Quand une fenêtre ou une porte surveillée reste ouverte plus longtemps que le délai avant coupure (0 à 60 min), le poêle est coupé s'il est allumé (ou s'il est à l'arrêt en Stand-by, pour qu'il ne se rallume pas seul quand la pièce refroidit) et la programmation ne l'allume plus. Une fois toutes les fenêtres refermées, la programmation reprend après le délai avant reprise (0 à 60 min) ; en Stand-by, le poêle n'est rallumé que si l'ambiante est sous la consigne, sinon l'intégration l'allume dès qu'elle y passe pendant la plage. Si la programmation est désactivée, le poêle est rallumé s'il l'était avant. Rallumer le poêle à la main fenêtre ouverte lève la coupure jusqu'à la fermeture. La carte affiche un bandeau pendant l'attente et la coupure. Si Home Assistant est arrêté pendant la coupure, le planning de secours de l'ESP32 peut rallumer le poêle.

![Fenêtres ouvertes](docs/screenshots/fenetres_ouvertes.png)

#### Fiabilité

- **Vérification** : 4 minutes après un changement de plage, ce que le poêle renvoie est comparé à la programmation et les ordres perdus sont renvoyés une fois (inscrit dans le journal). Après chaque ordre d'allumage de la programmation, si le poêle est toujours à l'arrêt 4 minutes plus tard (et sous la consigne en Stand-by), l'ordre est renvoyé, 2 fois au plus.
- **Retour de l'ESP32** : si un changement a eu lieu pendant une coupure, tout est renvoyé 1 minute après son retour.
- **Planning de secours** : publié en MQTT (message retenu) à chaque modification.
- **Mode observation** : l'intégration calcule tout mais n'envoie rien au poêle, ni le planning de secours à l'ESP32 ; les ordres sont inscrits dans le journal. Pratique pour la faire tourner à côté d'automatisations existantes avant de basculer.

#### Granulés et allumages

- **Réservoir de granulés** : heures de chauffe depuis le remplissage, durée du dernier réservoir, durée moyenne, autonomie estimée, seuil d'alerte, réserve signalée par le poêle. Tout est regroupé dans le menu de la tuile Granulés de la carte. Un suivi déjà tenu par une automatisation est repris une fois au premier démarrage, s'il est trouvé : `sensor.…poele…heures_depuis_remplissage`, `input_text.…poele…durees_reservoirs`, `input_number.…poele…dernier_chargement` et `input_number.…poele…seuil_alerte_reservoir` (la reprise est notée dans le journal).
- **[Suivi Stock Pellet](https://github.com/cyclope205/suivi-stock-pellet)** (facultatif, s'il est installé) : le bouton « Réservoir rempli » enregistre la consommation dans Suivi Stock Pellet, une consommation saisie dans Suivi Stock Pellet remet le compteur du réservoir à zéro, et l'autonomie du stock est calculée. Si ce sac est ensuite annulé ou supprimé dans Suivi Stock Pellet, le remplissage est annulé : le réservoir revient à son état d'avant.
- **Historique des allumages** : les allumages des 3 derniers jours (heure d'allumage, d'arrêt, durée, total et moyenne), d'après le compteur d'allumages du poêle. Affiché par la tuile Allumages de la carte. L'historique déjà tenu par une automatisation (listes « jj/mm hh:mm ; … » en `input_text`) est repris et suivi.
- **Historique des alarmes** : les 10 dernières alarmes du poêle (libellé, début, fin, durée), enregistrées à partir de l'alarme publiée par l'ESP32. Affiché par la tuile Alarme en cours de la carte. L'historique commence à l'installation de la version 2026.11.18.

### Prérequis

- Home Assistant 2024.11 ou plus récent (l'icône de l'intégration s'affiche à partir de 2026.3).
- Un ESP32 [Wemos D1 Mini ESP32](https://amzn.eu/d/00g3VR9p) (ou équivalent) près du poêle, avec le firmware Edilkamin Control (voir ci-dessous). Le firmware d'origine [netmb/Edilkamin_BT](https://github.com/netmb/Edilkamin_BT) est aussi pris en charge (non testé), sans planning de secours ni ventilation 2.
- Un serveur MQTT (par exemple l'app Mosquitto de Home Assistant) et l'intégration MQTT : l'ESP32 publie toutes les entités du poêle en MQTT (thermostat, statut, Stand-by ; ventilation 2, Relax et Chrono si disponibles).

### Installation

Trois étapes : le firmware de l'ESP32, l'intégration, puis sa configuration.

#### 1. Firmware de l'ESP32

**Installation et mise à jour en un clic** depuis le navigateur (Chrome ou Edge sur ordinateur, ESP32 branché en USB) :

**👉 [https://akoonet-homeassistant.github.io/edilkamin_control/webflash/](https://akoonet-homeassistant.github.io/edilkamin_control/webflash/)**

![Installation du firmware](docs/screenshots/installation_firmware.png)

- **Première installation** : garder le bouton **BOOT** de l'ESP32 appuyé en branchant le câble USB, cliquer sur **Installer**, répondre **oui** à « Effacer l'appareil ». Ensuite, se connecter au Wi-Fi `Edilkamin_BT_AP` pour saisir le Wi-Fi de la maison et le serveur MQTT, puis mettre le poêle en mode appairage Bluetooth. L'appareil « Edilkamin » apparaît dans Home Assistant (MQTT).
- **Page web** : `http://<adresse de l'ESP32>/` affiche l'état du poêle et de l'ESP32, ainsi que le planning de secours reçu de Home Assistant (depuis le firmware 2026.11.5) (identifiant `admin`). Depuis le firmware 2026.11.6, elle sert aussi de **télécommande** : marche/arrêt (arrêt confirmé par un second appui), consigne, puissance, ventilations, Stand-by et Silence, même quand Home Assistant est absent. Un changement de consigne fait depuis la page est gardé par l'intégration jusqu'au prochain changement de plage. Elle est désactivée tant qu'aucun mot de passe n'est défini (entité « Mot de passe de la page web » de l'appareil Edilkamin ; `-` la désactive). La page est en HTTP : à utiliser sur le réseau local. L'adresse IP est publiée en MQTT (entité « ESP32 adresse IP », lien « Visiter » sur l'appareil).
- **Nouveautés du firmware** : voir [docs/firmware-changelog.md](docs/firmware-changelog.md).
- **Bluetooth** : le poêle n'accepte qu'une connexion Bluetooth à la fois, partagée avec la télécommande et l'application Edilkamin. Depuis le firmware 2026.11.3, l'ESP32 lit la température en premier et se déconnecte dès que toutes les valeurs sont relues. Il se reconnecte toutes les 2 minutes ; depuis le firmware 2026.11.7, il relit aussi le poêle 15 s après chaque ordre, et toutes les 30 s pendant l'allumage, le préchauffage et l'extinction. Les capteurs « Occupation du Bluetooth » (% du temps sur 15 min) et « Durée de connexion Bluetooth » de l'appareil Edilkamin permettent de le suivre.
- **Mise à jour** : depuis le firmware 2026.11.2, le firmware se met à jour **à distance** depuis Home Assistant : **Paramètres → Mises à jour → Firmware de l'ESP32 → Installer** (entité de l'intégration). L'ESP32 télécharge le fichier, vérifie sa somme de contrôle (MD5) et redémarre ; en cas d'échec, il reste sur la version précédente. Un fichier `.bin` peut aussi être envoyé depuis la page web de l'ESP32.
- **Passage à la 2026.11.2** : cette version change la répartition de la mémoire (deux emplacements de programme). Elle s'installe **une dernière fois par USB** en répondant **non** à « Effacer l'appareil » : le Wi-Fi est conservé. Au redémarrage, l'ESP32 ouvre le Wi-Fi `Edilkamin_BT_AP` : s'y connecter, ouvrir **Setup** et ressaisir seulement le serveur MQTT. Le planning de secours est renvoyé par l'intégration. Les réglages (MQTT, mot de passe de la page) sont désormais enregistrés comme le Wi-Fi et survivent aux prochaines mises à jour.
- **Wi-Fi de secours** (firmware 2026.12.2) : un second réseau se règle sur la page web de l'ESP32 (cadre « WiFi de secours », nom et mot de passe) ou dans le portail `Edilkamin_BT_AP`. L'ESP32 l'utilise quand le réseau principal est injoignable (au démarrage, ou plus d'1 min en marche) et revient au principal dès qu'il le voit à nouveau (recherche toutes les 15 min). Le réseau utilisé apparaît sur la page et dans le capteur « ESP32 réseau WiFi ».

![WiFi de secours](docs/screenshots/page_web_wifi_secours.png)

- **WiFi et MQTT depuis Home Assistant** (firmware 2026.12.4) : WiFi principal, WiFi de secours et serveur MQTT se changent depuis les options de l'intégration (voir **4. WiFi et MQTT de l'ESP32**), avec essai et retour à l'ancien réglage.

![Page web de l'ESP32](docs/screenshots/page_web_esp32.png)

**Sans la page d'installation** (installation manuelle avec [esptool](https://docs.espressif.com/projects/esptool/)), avec les fichiers du dossier [`webflash`](webflash) :

| Fichier | Adresse |
|---|---|
| [`bootloader.bin`](https://github.com/akoonet-homeassistant/edilkamin_control/raw/main/webflash/bootloader.bin) | `0x1000` |
| [`partitions.bin`](https://github.com/akoonet-homeassistant/edilkamin_control/raw/main/webflash/partitions.bin) | `0x8000` |
| [`boot_app0.bin`](https://github.com/akoonet-homeassistant/edilkamin_control/raw/main/webflash/boot_app0.bin) | `0xe000` |
| [`firmware.bin`](https://github.com/akoonet-homeassistant/edilkamin_control/raw/main/webflash/firmware.bin) | `0x10000` |

```bash
# Première installation
esptool.py --chip esp32 erase_flash
esptool.py --chip esp32 write_flash 0x1000 bootloader.bin 0x8000 partitions.bin 0xe000 boot_app0.bin 0x10000 firmware.bin
# Passage à la 2026.11.2 (Wi-Fi conservé, serveur MQTT à ressaisir)
esptool.py --chip esp32 write_flash 0x1000 bootloader.bin 0x8000 partitions.bin 0xe000 boot_app0.bin 0x10000 firmware.bin
# Mise à jour (réglages conservés)
esptool.py --chip esp32 write_flash 0x10000 firmware.bin
```

#### 2. Intégration (HACS)

Edilkamin Control fait partie des dépôts **HACS par défaut** : aucun dépôt personnalisé à ajouter.

[![Ouvrir dans HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=akoonet-homeassistant&repository=edilkamin_control&category=integration)

1. HACS → rechercher **Edilkamin Control** → **Télécharger**, puis redémarrer Home Assistant.
2. Paramètres → Appareils et services → **Ajouter une intégration** → Edilkamin Control.

Si vous aviez ajouté le dépôt dans les **Dépôts personnalisés** de HACS, vous pouvez retirer cette entrée : l'intégration installée et sa configuration sont conservées.

#### 3. Configuration

| | |
|---|---|
| ![Étape 1](docs/screenshots/configuration_1.png) | ![Étape 2](docs/screenshots/configuration_2.png) |

1. Choisir le thermostat du poêle.
2. Vérifier les entités trouvées sur le même appareil et choisir les options :
   - **Compteur d'allumages du poêle** : trouvé automatiquement ; sert à l'historique des allumages.
   - **Historique des allumages existant / des arrêts existant** (`input_text`, facultatifs) : listes « jj/mm hh:mm » tenues par une automatisation, la plus récente en premier (« - » = en cours, « ? » = arrêt non vu). Trouvées automatiquement (`input_text.poele_…allumages` et `…arrets`) ; elles alimentent la tuile Allumages dès l'installation.

     ![Options de l'historique](docs/screenshots/options_historique.png)
   - **Présence** (une ou plusieurs entités : alarme, personnes, zone, interrupteur…) : maison vide quand **toutes** les entités indiquent l'absence (alarme en mode absence ou vacances, personne absente, zone vide, interrupteur coupé). Une seule entité présente suffit pour une maison occupée ; une entité indisponible ne compte pas.

     ![Options de présence](docs/screenshots/options_presence.png)
   - **Fenêtres et portes surveillées** (facultatif, capteurs binaires de type fenêtre, porte, ouverture ou porte de garage), **délai avant coupure** et **délai avant reprise** (0 à 60 min chacun).

     ![Options des fenêtres](docs/screenshots/options_fenetres.png)
   - **Calendrier des jours fériés** (facultatif) : calendrier de l'intégration Jours fériés (Holiday) de Home Assistant, à ajouter avant dans Paramètres → Appareils et services → Ajouter une intégration → « Holiday » (pays et région, Alsace-Moselle comprise). Il rend la case « Jours fériés » des programmations utilisable.

     ![Option des jours fériés](docs/screenshots/options_jours_feries.png)

   - **Sujet MQTT du planning de secours** : proposé d'après l'identifiant de l'ESP32 (`edilkamin/<id>/schedule`). Vide = pas d'envoi.
   - **Manifeste du firmware ESP32** (facultatif) : adresse du fichier `ota.json` de la mise à jour à distance. Vide = page d'installation du projet ; peut pointer vers Home Assistant (`/local/…`) ou un autre serveur.
   - **Format du planning de secours** : `v2` (jusqu'à 10 plages, jours et silence, firmware 2026.11.1 ou plus récent) ou `v1` pour le firmware akoonet-13 (5 plages).
   - **Suivi Stock Pellet** et **sacs versés par remplissage** (affichés seulement si Suivi Stock Pellet est installé).
   - **Mode observation**.

Toutes les options se modifient ensuite par **Configurer** → **Réglages de l'intégration**.

#### 4. WiFi et MQTT de l'ESP32 depuis Home Assistant

**Configurer** → **ESP32 : WiFi et MQTT** (intégration 2026.12.5, firmware 2026.12.4 ou plus récent) : WiFi principal, WiFi de secours (nom vide = aucun) et serveur MQTT (adresse, port, utilisateur, mot de passe).

- Les noms des réseaux et le serveur sont lus sur l'ESP32. Seuls les champs modifiés sont envoyés ; un mot de passe laissé vide garde l'actuel.
- Ordre d'application : WiFi de secours, puis serveur MQTT (essai 10 s), puis WiFi principal (essai 30 s). Un réglage qui ne fonctionne pas est annulé et l'ESP32 revient à l'ancien ; le résultat s'affiche dans une notification.
- Les mots de passe ne sont enregistrés ni dans Home Assistant ni sur le serveur MQTT (message non retenu) ; ils circulent en clair sur le réseau local si le serveur MQTT n'utilise pas TLS.
- Un serveur MQTT différent de celui de Home Assistant demande de cocher « Je change aussi le serveur MQTT de Home Assistant » : sur un autre serveur, l'ESP32 n'apparaît plus dans Home Assistant tant que Home Assistant n'utilise pas aussi ce serveur.

![ESP32 : WiFi et MQTT](docs/screenshots/options_esp32_wifi_mqtt.png)

### Carte

La carte est chargée par l'intégration, rien à ajouter dans les ressources. Pour l'ajouter : tableau de bord en modification → **+** → onglet **Par carte** → rechercher « Edilkamin ». Si elle n'apparaît pas après une mise à jour, vider le cache du navigateur (Ctrl + F5, ou dans l'application : Paramètres → Application compagnon → Débogage → Réinitialiser le cache du frontend).

```yaml
type: custom:edilkamin-control-card
climate: climate.poele
```

#### Affichage

| Thème clair | Thème sombre |
|---|---|
| ![Carte](docs/screenshots/carte.png) | ![Carte sombre](docs/screenshots/carte_sombre.png) |

- **Présentation « Vitrine »** (2026.12.8) : le poêle à gauche (flamme quand il chauffe, rien dans la vitre à l'arrêt ou en veille), à droite l'état, la consigne en grand entre − et +, la température actuelle, la puissance et les ventilations. Police ronde (Nunito, chargée depuis Google Fonts ; sans Internet, police ronde du système ou police de Home Assistant). Les couleurs suivent le thème clair ou sombre de Home Assistant.
- **Bouton marche/arrêt à 3 états** (2026.12.5) : **Allumé** (chauffe, allumage ou extinction), **En veille** (arrêté par son Stand-by, consigne atteinte : il se rallumera seul quand la pièce refroidira) ou **Éteint** (il ne repartira qu'au prochain changement de plage ou rallumé à la main). Le bouton **Éteindre** (allumé ou en veille) ou **Allumer** (éteint) est toujours à la même place, dans Ventilation & modes, à côté de Stand-by et Silence (2026.12.9) ; si cette partie est masquée, il s'affiche sous le poêle. Un appui demande « Éteindre ? » ou « Allumer ? », le second envoie l'ordre. Un arrêt par le Stand-by se reconnaît au thermostat qui reste sur « Chauffage » jusqu'à la fin de l'extinction ; au démarrage de Home Assistant, l'intégration relit l'historique des 24 dernières heures pour retrouver une mise en veille.

  ![Allumé, En veille, Éteint](docs/screenshots/bouton_etats.png)
- **Thermomètre** : un capteur de température choisi dans l'éditeur s'affiche sous le titre (« Salon : 21,6°C ») ; un appui ouvre sa fiche.
- **Image du poêle** : choisie dans l'éditeur visuel de la carte. Les flammes, les ventilateurs et l'écran s'animent selon l'état du poêle.

| Edilkamin Bild 9+ (défaut) | Dessin simple | Image personnelle |
|---|---|---|
| ![Bild 9+](docs/screenshots/image_bild9.png) | ![Dessin simple](docs/screenshots/image_dessin_simple.png) | ![Image personnelle](docs/screenshots/image_personnelle.png) |

#### Éditeur

- **Parties affichées** : en haut de l'éditeur, des interrupteurs affichent ou masquent les parties Poêle, Réglages manuels, Programmation (liste des programmations) et Suivi, ainsi que le graphique des 24 dernières heures dans Suivi. L'accès aux programmations reste toujours affiché : lien « Gérer › » dans le titre Programmation, ou bouton « Gérer les programmations » quand la partie Poêle est masquée.
- **Options de l'intégration** : un bouton en haut de l'éditeur de la carte ouvre directement les options de l'intégration (fenêtres, présence, historique, planning de secours…), communes à toutes les cartes. Enregistrer la carte avant : l'éditeur se ferme.

<img src="docs/screenshots/editeur.png" alt="Éditeur" width="360">

#### Programmations

- **Activée / Désactivée** (titre Programmation) : un appui active ou désactive toute la programmation.
- **Gérer ›** (titre Programmation) ouvre le menu : liste, modification, création et suppression.
- **Bande des plages** (2026.12.8) : les programmations défilent en cartes, la plage en cours en premier (« EN COURS »), avec nom, horaires, jours, étiquettes courtes (puissance, ventilations hors Auto, Marche / Stand-by, Silence) et consigne réglable par − / +. Un appui sur une carte ouvre sa modification (c'est là que se trouve l'interrupteur d'activation ; une plage inactive est pâlie). Au doigt : glisser ; à la souris : molette, glisser, flèches ‹ › au survol ou points sous la bande.
- **Replier / déployer** : un appui sur le titre « Programmation » (flèche ▸ / ▾) replie la bande sur la plage en cours et, à côté, la suivante (« ENSUITE » et son heure : celle qui démarre à la fin de la plage en cours, même quand une programmation est forcée ; jours de la semaine pris en compte). L'état est retenu sur chaque appareil.

  <img src="docs/screenshots/programmation_repliee.png" alt="Programmation repliée" width="420">
- Dans le menu des programmations, les étiquettes d'une programmation (Puissance, V1, V2, Marche / Stand-by / Arrêt, Silence, Si absent) changent la valeur à chaque appui. Une programmation en Arrêt n'affiche que son mode et « Si absent », et « Arrêt » à la place de la consigne ; dans la fiche de modification, le mode se choisit entre Marche, Stand-by et Arrêt. « Si absent » (affichée quand une présence est configurée) indique la programmation appliquée à la place quand la maison est vide, ou « inchangée » si la programmation s'applique quand même.
- **Classement** : dans le menu des programmations, les flèches ▲ ▼ changent l'ordre (la plus haute l'emporte en cas de chevauchement).
- **Heures** : début et fin se règlent avec − / + par pas de 5 minutes (appui long pour défiler) ; un appui sur l'heure ouvre le sélecteur.
- **Jours fériés** : bouton sous les jours de la semaine. Il est grisé tant qu'aucun calendrier de jours fériés n'est choisi dans les options de l'intégration ; la liste affiche alors « + fériés ».

  <img src="docs/screenshots/jours_feries.png" alt="Jours fériés" width="360">

| Programmations | Modification | Nouvelle |
|---|---|---|
| ![Liste](docs/screenshots/menu_liste.png) | ![Modification](docs/screenshots/menu_edition.png) | ![Nouvelle](docs/screenshots/menu_nouvelle.png) |

#### Ventilation & modes

- **Ventil. 1** : le premier choix, **Arrêt**, active le mode Relax du poêle (ventilateur 1 coupé) ; choisir une vitesse le désactive.
- **Silence** (2026.12.8) : coupe les 2 ventilateurs (Relax pour V1, Arrêt pour V2). Le désactiver remet V2 à sa vitesse d'avant (retenue sur l'appareil, sinon Auto).

#### Suivi

- **Jauges** (2026.12.8) : Granulés (2026.12.10 : décompte jusqu'à l'alerte « Réservoir bientôt vide » — seuil d'alerte moins la chauffe depuis le remplissage, avec une décimale ; une fois le seuil passé, tuile ambre et dépassement affiché, par exemple « +0,4 h après alerte » ; sans seuil ni compteur, autonomie estimée), Allumages (nombre du jour), Alarme (coche verte, ou point d'exclamation rouge et nom de l'alarme).
- **Tuile Allumages** : un appui ouvre les allumages des 3 derniers jours, regroupés par jour.

![Allumages](docs/screenshots/menu_allumages.png)

- **Tuile Granulés** : un appui ouvre le menu du réservoir, avec le bouton de remplissage (« J'ai versé 1 sac » avec Suivi Stock Pellet). Le bouton propose la date et l'heure actuelles, à valider ; pour un sac versé plus tôt et oublié, il suffit de les modifier (10 jours au plus) : le sac est enregistré dans Suivi Stock Pellet à cette date et le compteur du réservoir repart de cette heure-là, d'après l'historique de Home Assistant (la chauffe d'avant devient la durée du réservoir précédent).

![Granulés](docs/screenshots/menu_granules.png)

![Granulés, sac versé plus tôt](docs/screenshots/menu_granules_heure.png)

- **Tuile Alarme en cours** : un appui ouvre les 10 dernières alarmes, avec date et heure de début et de fin.

![Alarmes](docs/screenshots/menu_alarmes.png)

#### Options de la carte

| Option | Défaut | Rôle |
|---|---|---|
| `climate` | obligatoire | Thermostat du poêle |
| `mode` | `full` | `planning` : affiche seulement le menu des programmations (pour une vue dédiée, YAML seulement) |
| `title` | Poêle | Titre |
| `temperature_entity` | — | Thermomètre affiché sous le titre (capteur de température) |
| `temperature_name` | nom de l'entité | Nom affiché devant la température du thermomètre |
| `relight_delta` | `1` | Écart sous la consigne auquel le poêle se rallume en veille (ligne « relance sous ») |
| `image` | `bild9` | `bild9` (Edilkamin Bild 9+), `generic` (dessin simple) ou adresse d'une image (ex. `/local/poele.svg`) |
| `image_window` | — | Vitre d'une image personnelle, en % d'un cadre 140 × 212 : `x`, `y`, `width`, `height` |
| `image_calibration` | `false` | Affiche le cadre de la vitre pour la régler |
| `show_header`, `show_modes`, `show_planning`, `show_tracking` | `true` | Parties affichées : Poêle, Réglages manuels, Programmation (liste), Suivi ; réglables dans l'éditeur |
| `show_graph` | `true` | Graphique de la partie Suivi ; réglable dans l'éditeur |
| `status`, `fan2`, `relax`, `standby`, `real_power`, `real_fan1`, `real_fan2`, `pellet`, `ignitions`, `alarm`, `alarm_label` | détection | Entités du firmware, si la détection automatique ne les trouve pas |

### Référence

#### Entités

Les identifiants dépendent du nom de l'entrée (ici « Poêle »).

**Générales**

| Entité | Rôle |
|---|---|
| `switch.poele_programmation` | Programmation activée |
| `select.poele_programmation_forcee` | Automatique, ou programmation forcée jusqu'au prochain changement de plage |
| `sensor.poele_etat_du_poele` | État du poêle : `on` (allumé), `standby` (en veille : arrêté par son Stand-by, il repartira seul), `off` (éteint) |
| `sensor.poele_programmation_en_cours` | Programmation appliquée (attributs `profile`, `substitution`, `occupied`, `presence` (état de chaque entité de présence), `resync`, `observe`, `holiday_calendar`, `holiday_today`, `holidays`) |
| `sensor.poele_prochain_changement` | Prochain début ou fin de plage |
| `sensor.poele_dernier_allumage` | Dernier allumage (attribut `history` : allumages des 3 derniers jours, début et arrêt) |
| `sensor.poele_derniere_alarme` | Début de la dernière alarme (attribut `history` : 10 dernières alarmes, libellé, début et fin) |
| `update.poele_firmware_de_l_esp32` | Firmware de l'ESP32 : version installée, dernière version, installation à distance (firmware 2026.11.2 ou plus récent ; le sujet MQTT du planning de secours doit être renseigné) |
| `switch.poele_derogation_de_consigne` | Dérogation de consigne (attribut `reference`) |
| `switch.poele_reglages_manuels` | Réglages manuels ; le couper = « Rendre la main » |
| `switch.poele_priorite_silence_manuel` | Silence activé à la main, prioritaire jusqu'à minuit |
| `sensor.poele_chauffe_depuis_le_remplissage` | Heures de chauffe depuis le dernier remplissage |
| `sensor.poele_duree_moyenne_d_un_reservoir` | Moyenne des 10 derniers réservoirs (attribut `durations`) |
| `sensor.poele_autonomie_du_reservoir` | Heures de chauffe restantes estimées (à partir de 2 réservoirs mesurés) |
| `sensor.poele_autonomie_du_stock` | Heures de chauffe permises par le stock (Suivi Stock Pellet) |
| `number.poele_seuil_d_alerte_du_reservoir` | Seuil en heures (0 = désactivé) |
| `binary_sensor.poele_reservoir_bientot_vide` | Seuil dépassé |
| `binary_sensor.poele_coupure_fenetre_ouverte` | Poêle coupé par une fenêtre ouverte (attributs `open_windows`, `since`, `cut_at`, `resume_at`, `was_on`, `manual_override`). Créé seulement si des fenêtres sont choisies dans les options |
| `button.poele_reservoir_rempli` | Remet le compteur du réservoir à zéro |

**Par programmation** (exemple « Soirée », attribut `profile` = position dans la liste)

| Entité | Rôle |
|---|---|
| `switch.poele_soiree_active` | Programmation activée (attribut `days`, 0 = lundi) |
| `text.poele_soiree_nom` | Nom |
| `time.poele_soiree_debut`, `time.poele_soiree_fin` | Début et fin |
| `number.poele_soiree_consigne` | Consigne |
| `select.poele_soiree_mode` | Marche, Stand-by ou Arrêt |
| `select.poele_soiree_puissance` | Auto ou Man. P1 à P5 |
| `select.poele_soiree_ventilation_1`, `select.poele_soiree_ventilation_2` | Ventilations |
| `switch.poele_soiree_silence` | Relax |
| `select.poele_soiree_si_absent` | Programmation appliquée quand la maison est vide (si une présence est configurée) |

#### Services

| Service | Rôle |
|---|---|
| `edilkamin_control.add_profile` | Crée une programmation (`name`, `start`, `end`, `days`, `setpoint`, `mode`, `power`, `fan1`, `fan2`, `relax`, `active`) |
| `edilkamin_control.remove_profile` | Supprime la programmation `profile` (position) |
| `edilkamin_control.set_profile_days` | Jours d'une programmation (`days`, 0 = lundi … 6 = dimanche, 7 = jours fériés) |
| `edilkamin_control.move_profile` | Change la position d'une programmation (priorité) |
| `edilkamin_control.reservoir_filled` | Remet le compteur du réservoir à zéro. `at` (facultatif) : heure du remplissage s'il a été fait plus tôt (10 jours au plus), le compteur repart de cette heure-là d'après l'historique ; `log_stock` : enregistre aussi le sac dans Suivi Stock Pellet |
| `edilkamin_control.undo_reservoir_filled` | Annule le dernier remplissage (appui par erreur) : chauffe et durées des réservoirs d'avant, chauffe depuis conservée |
| `edilkamin_control.set_reservoir` | Corrige le réservoir à la main : `hours` (chauffe depuis le remplissage) et/ou `durations` (durées des derniers réservoirs, la plus récente en premier, 10 au plus) |
| `edilkamin_control.publish_schedule` | Envoie tout de suite le planning de secours |

#### Planning de secours (MQTT)

Message retenu, QoS 1 : `{"v":2,"p":[{"a":1,"d":390,"f":510,"c":205,"m":0,"pu":0,"v1":6,"v2":6,"r":0,"j":31}, …]}`

`a` active · `d`/`f` minutes depuis minuit · `c` consigne × 10 · `m` 1 = Stand-by · `pu` 0 = Auto, 1 à 5 · `v1` 1 à 5, 6 = Auto · `v2` 0 = arrêt, 1 à 5, 6 = Auto · `r` silence · `j` jours (bit 0 = lundi). Les jours fériés ne sont pas envoyés : l'ESP32 applique les jours de la semaine ; une programmation cochée seulement « Jours fériés » est envoyée désactivée. Le format `v1` envoie exactement 5 plages sans `r` ni `j`.

#### Limites connues

- Le format `v2` du planning de secours demande le firmware Edilkamin Control 2026.11.1 ou plus récent ; avec akoonet-13, choisir `v1`.
- Les programmations existantes faites avec des entrées (input_*) ne sont pas importées automatiquement : utiliser le service `add_profile`.
- État « En veille » : un arrêt fait avec la télécommande ou sur le poêle n'est pas vu par Home Assistant ; Stand-by activé, il est pris pour une mise en veille.

---

## English

Scheduling and control of an **Edilkamin** pellet stove in Home Assistant, for a stove driven by an **ESP32 over Bluetooth / MQTT** (firmware derived from [netmb/Edilkamin_BT](https://github.com/netmb/Edilkamin_BT)).

The integration replaces a set of automations: it applies time schedules (setpoint, Run / Standby, power, fans, silent mode), respects settings changed by hand, checks that the stove actually took the commands, and sends a **fallback schedule** to the ESP32 so the stove keeps following its times if Home Assistant stops.

It does not touch the stove itself: everything goes through the entities published by the firmware.

![Card](docs/screenshots/carte.png)

**Contents**: [Disclaimer](#️-disclaimer) · [Features](#features) · [Requirements](#requirements) · [Installation](#installation-1) · [Card](#card) · [Reference](#reference)

### ⚠️ Disclaimer

- **Use at your own risk.** This project is provided "as is", without any warranty. It controls a pellet stove, including turning it on and off, and requires installing firmware on an ESP32. It does not replace the stove's safety devices, its maintenance or a carbon monoxide detector. Check how it behaves while you are at home before relying on it.
- **Liability.** The author accepts no liability for any bug, failure, data loss or other damage related to its use.
- **Independent project.** The author is not affiliated with Edilkamin. This project is neither endorsed nor supported by that company.
- **Compatibility.** An update of Home Assistant or of the firmware may stop the project from working. Read the release notes before updating.

### Features

#### Schedules

- **Schedules** (up to 10): name, start, end (start = end: all day, slots may cross midnight), days of the week and public holidays, setpoint, Run, Standby or Off mode, power (Auto or P1 to P5), fan 1, fan 2, silent (Relax). When schedules overlap, the one highest in the list wins.
- **Off mode**: the stove is switched off at the start of the slot (once) and the schedule does not light it during the slot; setpoint, power, fans and silent are not used. Lit by hand, it stays on until the next change. Placed at the top of the list, an Off schedule wins over the others (holidays, for example); “If away” can also point to an Off schedule to switch the stove off when the house is empty. The ESP32 backup schedule also applies this mode from firmware 2026.12.1; with an older firmware, an Off schedule is not sent to it (it would be taken for Standby).
- **Turning on and off**: leaving no schedule for a schedule, re-enabling scheduling, forcing, and a slot start or end while the stove is off and the schedule is in Run, or in Standby with the temperature below the setpoint. Outside any schedule the stove is turned off (once, on the change).
- **Forced schedule**: one schedule applied right away, until the next slot start or end.
- **Public holidays**: with the calendar of Home Assistant's Holiday integration, a schedule can be ticked “Public holidays”. On a public holiday, only the ticked schedules apply, instead of the weekday ones; if none is ticked, the weekday applies. Without this calendar, the box cannot be ticked.
- **If away**: with one or more presence entities (alarm, people, zone, switch…), each schedule can be replaced by another one when the house is empty.

#### Settings changed by hand

- **Setpoint override**: a setpoint changed by hand is kept until the next schedule change (slot start or end, another schedule applied, forcing, leaving the schedules) or a change of the current setpoint.
- **Manual settings**: fans, power, standby or on/off changed by hand (card, dashboard, app, voice assistant or remote) are no longer sent until the next slot start or end. “Give back” button. A power level the stove resets to “Auto” by itself outside the run phase (off, ignition, shutdown), and values read back when the ESP32 reconnects, are not counted as manual settings. The schedule's power is sent again as soon as the stove reaches the run phase.
- **Manual silent mode**: Relax turned on by hand has priority until midnight.

#### Open windows

When a watched window or door stays open longer than the delay before cut-off (0 to 60 min), the stove is turned off if it is on (or if it is stopped in Standby, so that it does not relight by itself as the room cools down) and the schedule no longer turns it on. Once all windows are closed, the schedule resumes after the delay before resuming (0 to 60 min); in Standby, the stove is only relit if the room is below the setpoint, otherwise the integration lights it as soon as it gets there during the slot. When the schedule is disabled, the stove is turned back on if it was on before. Turning the stove on by hand with a window open lifts the cut-off until the windows are closed. The card shows a banner while waiting and during the cut-off. If Home Assistant is down during the cut-off, the ESP32 fallback schedule may turn the stove back on.

![Open windows](docs/screenshots/fenetres_ouvertes.png)

#### Reliability

- **Check**: 4 minutes after a slot change, what the stove reports is compared with the schedule and lost commands are sent once more (written to the logbook). After each ignition order from the schedule, if the stove is still off 4 minutes later (and below the setpoint in Standby), the order is sent again, at most twice.
- **ESP32 back online**: if something changed during an outage, everything is sent again 1 minute after it comes back.
- **Fallback schedule**: published over MQTT (retained) on every change.
- **Observe mode**: the integration computes everything but sends nothing to the stove, nor the fallback schedule to the ESP32; commands are written to the logbook. Handy to run it next to existing automations before switching over.

#### Pellets and ignitions

- **Pellet hopper**: burn hours since refill, last and average hopper duration, estimated autonomy, alert threshold, reserve reported by the stove. Everything is grouped in the menu of the card's Pellets tile. A hopper follow-up already kept by an automation is imported once at first start, when found: `sensor.…poele…heures_depuis_remplissage`, `input_text.…poele…durees_reservoirs`, `input_number.…poele…dernier_chargement` and `input_number.…poele…seuil_alerte_reservoir` (the import is written to the log).
- **[Suivi Stock Pellet](https://github.com/cyclope205/suivi-stock-pellet)** (optional, when installed): the “Hopper refilled” button logs the consumption in Suivi Stock Pellet, a consumption logged in Suivi Stock Pellet resets the hopper counter, and the stock autonomy is computed. If that bag is then undone or deleted in Suivi Stock Pellet, the refill is undone: the hopper goes back to its previous state.
- **Ignition history**: ignitions of the last 3 days (start, stop, duration, total and average), from the stove ignition counter. Shown by the card's Ignitions tile. A history already kept by an automation (« dd/mm hh:mm ; … » lists in `input_text`) is imported and followed.
- **Alarm history**: the last 10 stove alarms (label, start, end, duration), recorded from the alarm published by the ESP32. Shown by the card's Current alarm tile. The history starts when version 2026.11.18 is installed.

### Requirements

- Home Assistant 2024.11 or newer (the integration icon shows from 2026.3).
- A [Wemos D1 Mini ESP32](https://amzn.eu/d/00g3VR9p) (or equivalent) next to the stove, running the Edilkamin Control firmware (see below). The original [netmb/Edilkamin_BT](https://github.com/netmb/Edilkamin_BT) firmware is also supported (untested), without fallback schedule or fan 2.
- An MQTT broker (for example Home Assistant's Mosquitto app) and the MQTT integration: the ESP32 publishes all stove entities over MQTT (thermostat, status, Standby; fan 2, Relax and Chrono when available).

### Installation

Three steps: the ESP32 firmware, the integration, then its configuration.

#### 1. ESP32 firmware

**One-click install and update** from the browser (Chrome or Edge on a computer, ESP32 plugged over USB):

**👉 [https://akoonet-homeassistant.github.io/edilkamin_control/webflash/](https://akoonet-homeassistant.github.io/edilkamin_control/webflash/)**

![Firmware install](docs/screenshots/installation_firmware.png)

- **First install**: hold the ESP32 **BOOT** button while plugging the USB cable, click **Install**, answer **yes** to “Erase device”. Then join the `Edilkamin_BT_AP` Wi-Fi to enter your home Wi-Fi and MQTT broker, and put the stove in Bluetooth pairing mode. The “Edilkamin” device shows up in Home Assistant (MQTT).
- **Web page**: `http://<ESP32 address>/` shows the stove and ESP32 status, and the fallback schedule received from Home Assistant (since firmware 2026.11.5) (user `admin`). Since firmware 2026.11.6 it is also a **remote control**: on/off (off confirmed by a second tap), setpoint, power, fans, Stand-by and Silent, even when Home Assistant is down. A setpoint changed from the page is kept by the integration until the next slot change. It stays disabled until a password is set (“Web page password” entity of the Edilkamin device; `-` disables it). The page uses plain HTTP: for the local network. The IP address is published over MQTT (“ESP32 IP address” entity, “Visit” link on the device).
- **Firmware changelog**: see [docs/firmware-changelog.md](docs/firmware-changelog.md).
- **Bluetooth**: the stove accepts only one Bluetooth connection at a time, shared with the remote and the Edilkamin app. Since firmware 2026.11.3, the ESP32 reads the temperature first and disconnects as soon as all values are read. It reconnects every 2 minutes; since firmware 2026.11.7, it also reads the stove 15 s after each command, and every 30 s during ignition, warm-up and shutdown. The “Bluetooth occupancy” (% of time over 15 min) and “Bluetooth connection duration” sensors of the Edilkamin device let you follow it.
- **Update**: since firmware 2026.11.2, the firmware updates **remotely** from Home Assistant: **Settings → Updates → ESP32 firmware → Install** (integration entity). The ESP32 downloads the file, checks its checksum (MD5) and restarts; on failure it stays on the previous version. A `.bin` file can also be sent from the ESP32 web page.
- **Upgrading to 2026.11.2**: this release changes the memory layout (two program slots). Install it **one last time over USB**, answering **no** to “Erase device”: Wi-Fi is kept. On restart, the ESP32 opens the `Edilkamin_BT_AP` Wi-Fi: join it, open **Setup** and enter only the MQTT broker again. The fallback schedule is sent again by the integration. Settings (MQTT, web page password) are now stored like Wi-Fi and survive future updates.
- **Backup Wi-Fi** (firmware 2026.12.2): a second network is set on the ESP32 web page (“WiFi de secours” box, name and password) or in the `Edilkamin_BT_AP` portal. The ESP32 uses it when the main network cannot be reached (at boot, or for more than 1 min while running) and goes back to the main network as soon as it sees it again (searched every 15 min). The network in use shows on the page and in the “ESP32 réseau WiFi” sensor.

![Backup WiFi](docs/screenshots/page_web_wifi_secours.png)

- **WiFi and MQTT from Home Assistant** (firmware 2026.12.4): main WiFi, backup WiFi and MQTT server can be changed from the integration options (see **4. ESP32 WiFi and MQTT**), with a test and return to the previous setting.

![ESP32 web page](docs/screenshots/page_web_esp32.png)

**Without the install page** (manual install with [esptool](https://docs.espressif.com/projects/esptool/)), using the files of the [`webflash`](webflash) folder:

| File | Address |
|---|---|
| [`bootloader.bin`](https://github.com/akoonet-homeassistant/edilkamin_control/raw/main/webflash/bootloader.bin) | `0x1000` |
| [`partitions.bin`](https://github.com/akoonet-homeassistant/edilkamin_control/raw/main/webflash/partitions.bin) | `0x8000` |
| [`boot_app0.bin`](https://github.com/akoonet-homeassistant/edilkamin_control/raw/main/webflash/boot_app0.bin) | `0xe000` |
| [`firmware.bin`](https://github.com/akoonet-homeassistant/edilkamin_control/raw/main/webflash/firmware.bin) | `0x10000` |

```bash
# First install
esptool.py --chip esp32 erase_flash
esptool.py --chip esp32 write_flash 0x1000 bootloader.bin 0x8000 partitions.bin 0xe000 boot_app0.bin 0x10000 firmware.bin
# Upgrading to 2026.11.2 (Wi-Fi kept, MQTT broker to enter again)
esptool.py --chip esp32 write_flash 0x1000 bootloader.bin 0x8000 partitions.bin 0xe000 boot_app0.bin 0x10000 firmware.bin
# Update (settings kept)
esptool.py --chip esp32 write_flash 0x10000 firmware.bin
```

#### 2. Integration (HACS)

Edilkamin Control is part of the **HACS default** repositories: no custom repository needed.

[![Open in HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=akoonet-homeassistant&repository=edilkamin_control&category=integration)

1. HACS → search for **Edilkamin Control** → **Download**, then restart Home Assistant.
2. Settings → Devices & services → **Add integration** → Edilkamin Control.

If you had added the repository to HACS **Custom repositories**, you can remove that entry: the installed integration and its settings are kept.

#### 3. Configuration

| | |
|---|---|
| ![Step 1](docs/screenshots/configuration_1.png) | ![Step 2](docs/screenshots/configuration_2.png) |

1. Pick the stove thermostat.
2. Check the entities found on the same device and choose the options:
   - **Stove ignition counter**: found automatically; used for the ignition history.
   - **Existing ignition / stop history** (`input_text`, optional): « dd/mm hh:mm » lists kept by an automation, newest first (« - » = running, « ? » = missed stop). Found automatically (`input_text.poele_…allumages` and `…arrets`); they feed the Ignitions tile as soon as the integration is installed.

     ![History options](docs/screenshots/options_historique.png)
   - **Presence** (one or more entities: alarm, people, zone, switch…): empty house when **all** entities say away (alarm armed away or vacation, person away, empty zone, switch off). One present entity is enough for an occupied house; an unavailable entity does not count.

     ![Presence options](docs/screenshots/options_presence.png)
   - **Watched windows and doors** (optional, binary sensors of the window, door, opening or garage door type), **delay before cut-off** and **delay before resuming** (0 to 60 min each).

     ![Window options](docs/screenshots/options_fenetres.png)
   - **Public holidays calendar** (optional): calendar of Home Assistant's Holiday integration, to add first in Settings → Devices & services → Add integration → “Holiday” (country and region). It makes the “Public holidays” box of the schedules usable.

     ![Public holidays option](docs/screenshots/options_jours_feries.png)

   - **Fallback schedule MQTT topic**: suggested from the ESP32 identifier (`edilkamin/<id>/schedule`). Empty = nothing sent.
   - **ESP32 firmware manifest** (optional): address of the remote update `ota.json` file. Empty = project install page; can point to Home Assistant (`/local/…`) or another server.
   - **Fallback schedule format**: `v2` (up to 10 slots, days and silent mode, firmware 2026.11.1 or newer) or `v1` for the akoonet-13 firmware (5 slots).
   - **Suivi Stock Pellet** and **bags poured per refill** (shown only when Suivi Stock Pellet is installed).
   - **Observe mode**.

All options can be changed later with **Configure** → **Integration settings**.

#### 4. ESP32 WiFi and MQTT from Home Assistant

**Configure** → **ESP32: WiFi and MQTT** (integration 2026.12.5, firmware 2026.12.4 or newer): main WiFi, backup WiFi (empty name = none) and MQTT server (address, port, user, password).

- Network names and the server are read from the ESP32. Only changed fields are sent; a password left empty keeps the current one.
- Order: backup WiFi, then MQTT server (10 s test), then main WiFi (30 s test). A setting that does not work is cancelled and the ESP32 goes back to the previous one; the result is shown in a notification.
- Passwords are stored neither in Home Assistant nor on the MQTT server (message not retained); they travel in clear text on the local network if the MQTT server does not use TLS.
- An MQTT server other than Home Assistant's requires ticking “I am also changing Home Assistant's MQTT server”: on another server, the ESP32 disappears from Home Assistant until Home Assistant uses that server too.

![ESP32: WiFi and MQTT](docs/screenshots/options_esp32_wifi_mqtt.png)

### Card

The card is loaded by the integration, nothing to add to the resources. To add it: dashboard in edit mode → **+** → **By card** tab → search “Edilkamin”. If it does not show up after an update, clear the browser cache (Ctrl + F5, or in the app: Settings → Companion app → Debugging → Reset frontend cache).

```yaml
type: custom:edilkamin-control-card
climate: climate.stove
```

#### Display

| Light theme | Dark theme |
|---|---|
| ![Card](docs/screenshots/carte.png) | ![Dark card](docs/screenshots/carte_sombre.png) |

- **“Showcase” layout** (2026.12.8): the stove on the left (flame when heating, nothing behind the glass when off or on standby), on the right the state, the large setpoint between − and +, the current temperature, power and fans. Rounded font (Nunito, loaded from Google Fonts; offline, the system rounded font or Home Assistant's font). Colours follow Home Assistant's light or dark theme.
- **3-state on/off button** (2026.12.5): **On** (heating, igniting or shutting down), **Standby** (stopped by its Standby, setpoint reached: it will relight by itself when the room cools down) or **Off** (it will only restart at the next slot change or when turned on by hand). The **Turn off** (on or standby) or **Turn on** (off) button always stays in the same place, in Fans & modes, next to Standby and Silent (2026.12.9); if that part is hidden, it is shown under the stove. One tap asks “Turn off?” or “Turn on?”, the second sends the order. A Standby stop is recognised by the thermostat staying on “Heat” until the end of the shutdown; when Home Assistant starts, the integration reads the last 24 hours of history to find a standby stop.

  ![On, Standby, Off](docs/screenshots/bouton_etats.png)
- **Thermometer**: a temperature sensor chosen in the editor is shown under the title (“Living room: 21.6°C”); a tap opens its details.
- **Stove picture**: chosen in the card's visual editor. Flames, fans and display follow the stove state.

| Edilkamin Bild 9+ (default) | Simple drawing | Own picture |
|---|---|---|
| ![Bild 9+](docs/screenshots/image_bild9.png) | ![Simple drawing](docs/screenshots/image_dessin_simple.png) | ![Own picture](docs/screenshots/image_personnelle.png) |

#### Editor

- **Displayed parts**: at the top of the editor, switches show or hide the Stove, Manual settings, Schedules (schedule list) and Tracking parts, and the last 24 hours graph in Tracking. Access to the schedules is always shown: “Manage ›” link in the Schedules title, or “Manage schedules” button when the Stove part is hidden.
- **Integration options**: a button at the top of the card editor opens the integration options directly (windows, presence, history, fallback schedule…), shared by all cards. Save the card first: the editor closes.

<img src="docs/screenshots/editeur.png" alt="Editor" width="360">

#### Schedules

- **Enabled / Disabled** (Schedule title): a tap enables or disables the whole schedule.
- **Manage ›** (Schedules title) opens the menu: list, edit, create and delete.
- **Slot strip** (2026.12.8): schedules scroll as cards, the running slot first (“IN PROGRESS”), with name, times, days, short tags (power, fans other than Auto, Run / Standby, Silent) and setpoint adjustable with − / +. Tapping a card opens its edit sheet (where the activation switch is; an inactive slot is faded). Touch: swipe; mouse: wheel, drag, ‹ › arrows on hover or the dots under the strip.
- **Fold / unfold**: tapping the “Schedules” title (▸ / ▾ arrow) folds the strip down to the running slot and, next to it, the next one (“NEXT” and its time: the one starting when the running slot ends, even when a schedule is forced; weekdays taken into account). The state is kept on each device.

  <img src="docs/screenshots/programmation_repliee.png" alt="Folded schedules" width="420">
- In the schedules menu, the tags of a schedule (Power, V1, V2, Run / Standby / Off, Silent, If away) change the value on each tap. An Off schedule only shows its mode and “If away”, and “Off” instead of the setpoint; in the edit sheet, the mode is chosen between Run, Standby and Off. “If away” (shown when presence is configured) gives the schedule applied instead when the house is empty, or “unchanged” when the schedule still applies.
- **Ordering**: in the schedule menu, the ▲ ▼ arrows change the order (the highest wins when schedules overlap).
- **Times**: start and end are set with − / + in 5-minute steps (hold to scroll); tapping the time opens the picker.
- **Public holidays**: button under the weekdays. It is greyed out until a public holidays calendar is chosen in the integration options; the list then shows “+ fériés” (“+ holidays” in English).

  <img src="docs/screenshots/jours_feries.png" alt="Public holidays" width="360">

| Schedules | Edit | New |
|---|---|---|
| ![List](docs/screenshots/menu_liste.png) | ![Edit](docs/screenshots/menu_edition.png) | ![New](docs/screenshots/menu_nouvelle.png) |

#### Fans & modes

- **Fan 1**: the first choice, **Off**, turns on the stove's Relax mode (fan 1 stopped); choosing a speed turns it off.
- **Silent** (2026.12.8): stops both fans (Relax for fan 1, Off for fan 2). Turning it off puts fan 2 back to its previous speed (remembered on the device, otherwise Auto).

#### Tracking

- **Gauges** (2026.12.8): Pellets (2026.12.10: countdown to the “Hopper nearly empty” alert — alert threshold minus burn time since refill, with one decimal; once the threshold is passed, amber tile showing the overrun, e.g. “+0.4 h past alert”; without threshold or counter, estimated autonomy), Ignitions (today's count), Alarm (green tick, or red exclamation mark and alarm name).
- **Ignitions tile**: a tap opens the ignitions of the last 3 days, grouped by day.

![Ignitions](docs/screenshots/menu_allumages.png)

- **Pellets tile**: a tap opens the hopper menu, with the refill button (“I poured 1 bag” with Suivi Stock Pellet). The button offers the current date and time, to confirm; for a bag poured earlier and forgotten, just change them (10 days at most): the bag is logged in Suivi Stock Pellet on that date and the hopper counter restarts from that time, using the Home Assistant history (the burn time before becomes the previous hopper duration).

![Pellets](docs/screenshots/menu_granules.png)

![Pellets, bag poured earlier](docs/screenshots/menu_granules_heure.png)

- **Current alarm tile**: a tap opens the last 10 alarms, with start and end date and time.

![Alarms](docs/screenshots/menu_alarmes.png)

#### Card options

| Option | Default | Purpose |
|---|---|---|
| `climate` | required | Stove thermostat |
| `mode` | `full` | `planning`: shows only the schedule menu (for a dedicated view, YAML only) |
| `title` | Stove | Title |
| `temperature_entity` | — | Thermometer shown under the title (temperature sensor) |
| `temperature_name` | entity name | Name shown before the thermometer's temperature |
| `relight_delta` | `1` | Gap below the setpoint at which the stove relights in standby (“relights below” line) |
| `image` | `bild9` | `bild9` (Edilkamin Bild 9+), `generic` (simple drawing) or a picture URL (e.g. `/local/stove.svg`) |
| `image_window` | — | Glass of your own picture, in % of a 140 × 212 frame: `x`, `y`, `width`, `height` |
| `image_calibration` | `false` | Shows the glass frame to adjust it |
| `show_header`, `show_modes`, `show_planning`, `show_tracking` | `true` | Displayed parts: Stove, Manual settings, Schedules (list), Tracking; set in the editor |
| `show_graph` | `true` | Graph of the Tracking part; set in the editor |
| `status`, `fan2`, `relax`, `standby`, `real_power`, `real_fan1`, `real_fan2`, `pellet`, `ignitions`, `alarm`, `alarm_label` | detection | Firmware entities, when automatic detection does not find them |

### Reference

#### Entities

The entity IDs depend on the entry name and on the Home Assistant language (shown here for an English installation and an entry named “Stove”).

**General**

| Entity | Purpose |
|---|---|
| `switch.stove_schedule` | Scheduling enabled |
| `select.stove_forced_schedule` | Automatic, or a schedule forced until the next slot change |
| `sensor.stove_stove_state` | Stove state: `on`, `standby` (stopped by its Standby, it will relight by itself), `off` |
| `sensor.stove_current_schedule` | Applied schedule (attributes `profile`, `substitution`, `occupied`, `presence` (state of each presence entity), `resync`, `observe`, `holiday_calendar`, `holiday_today`, `holidays`) |
| `sensor.stove_next_change` | Next slot start or end |
| `sensor.stove_last_ignition` | Last ignition (attribute `history`: ignitions of the last 3 days, start and stop) |
| `sensor.stove_last_alarm` | Start of the last alarm (attribute `history`: last 10 alarms, label, start and end) |
| `update.stove_esp32_firmware` | ESP32 firmware: installed version, latest version, remote install (firmware 2026.11.2 or newer; the fallback schedule MQTT topic must be set) |
| `switch.stove_setpoint_override` | Setpoint override (attribute `reference`) |
| `switch.stove_manual_settings` | Manual settings; turning it off = “Give back” |
| `switch.stove_manual_silent_priority` | Silent mode turned on by hand, priority until midnight |
| `sensor.stove_burn_time_since_refill` | Burn hours since the last refill |
| `sensor.stove_average_hopper_duration` | Average of the last 10 hoppers (attribute `durations`) |
| `sensor.stove_hopper_autonomy` | Estimated remaining burn hours (from 2 measured hoppers) |
| `sensor.stove_stock_autonomy` | Burn hours allowed by the stock (Suivi Stock Pellet) |
| `number.stove_hopper_alert_threshold` | Threshold in hours (0 = off) |
| `binary_sensor.stove_hopper_almost_empty` | Threshold exceeded |
| `binary_sensor.stove_open_window_cut_off` | Stove turned off by an open window (attributes `open_windows`, `since`, `cut_at`, `resume_at`, `was_on`, `manual_override`). Created only when windows are chosen in the options |
| `button.stove_hopper_refilled` | Resets the hopper counter |

**Per schedule** (example “Evening”, attribute `profile` = position in the list)

| Entity | Purpose |
|---|---|
| `switch.stove_evening_enabled` | Schedule enabled (attribute `days`, 0 = Monday) |
| `text.stove_evening_name` | Name |
| `time.stove_evening_start`, `time.stove_evening_end` | Start and end |
| `number.stove_evening_setpoint` | Setpoint |
| `select.stove_evening_mode` | Run, Standby or Off |
| `select.stove_evening_power` | Auto or Man. P1 to P5 |
| `select.stove_evening_fan_1`, `select.stove_evening_fan_2` | Fans |
| `switch.stove_evening_silent` | Relax |
| `select.stove_evening_if_away` | Schedule applied when the house is empty (when presence is configured) |

#### Services

| Service | Purpose |
|---|---|
| `edilkamin_control.add_profile` | Creates a schedule (`name`, `start`, `end`, `days`, `setpoint`, `mode`, `power`, `fan1`, `fan2`, `relax`, `active`) |
| `edilkamin_control.remove_profile` | Removes schedule `profile` (position) |
| `edilkamin_control.set_profile_days` | Days of a schedule (`days`, 0 = Monday … 6 = Sunday, 7 = public holidays) |
| `edilkamin_control.move_profile` | Changes the position of a schedule (priority) |
| `edilkamin_control.reservoir_filled` | Resets the hopper counter. `at` (optional): refill time if it was done earlier (10 days at most), the counter restarts from that time using the history; `log_stock`: also logs the bag in Suivi Stock Pellet |
| `edilkamin_control.undo_reservoir_filled` | Undoes the last refill (pressed by mistake): previous burn time and hopper durations, burn time since then kept |
| `edilkamin_control.set_reservoir` | Corrects the hopper by hand: `hours` (burn time since refill) and/or `durations` (last hopper durations, most recent first, 10 at most) |
| `edilkamin_control.publish_schedule` | Sends the fallback schedule now |

#### Fallback schedule (MQTT)

Retained message, QoS 1: `{"v":2,"p":[{"a":1,"d":390,"f":510,"c":205,"m":0,"pu":0,"v1":6,"v2":6,"r":0,"j":31}, …]}`

`a` enabled · `d`/`f` minutes since midnight · `c` setpoint × 10 · `m` 1 = Standby · `pu` 0 = Auto, 1 to 5 · `v1` 1 to 5, 6 = Auto · `v2` 0 = off, 1 to 5, 6 = Auto · `r` silent · `j` days (bit 0 = Monday). Public holidays are not sent: the ESP32 applies the weekdays; a schedule ticked “Public holidays” only is sent disabled. The `v1` format sends exactly 5 slots without `r` or `j`.

#### Known limits

- The `v2` fallback schedule format needs the Edilkamin Control firmware 2026.11.1 or newer; with akoonet-13, choose `v1`.
- Existing schedules built with helpers (input_*) are not imported automatically: use the `add_profile` service.
- “Standby” state: a stop made with the remote control or on the stove is not seen by Home Assistant; with Standby on, it is taken for a standby stop.

---

Firmware: fork of [netmb/Edilkamin_BT](https://github.com/netmb/Edilkamin_BT). MIT licence.