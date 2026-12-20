# Firmware ESP32 — Nouveautés

Historique des versions du firmware ESP32 d'Edilkamin Control. Le firmware s'installe depuis la [page d'installation](https://akoonet-homeassistant.github.io/edilkamin_control/webflash/) ou, depuis la 2026.11.2, à distance depuis Home Assistant (**Paramètres → Mises à jour → Firmware de l'ESP32**).

Ces versions ne sont pas des releases GitHub : les releases du dépôt sont celles de l'intégration (HACS).

*English version below.*

## 2026.12.4
- **WiFi et MQTT depuis Home Assistant.** WiFi principal, WiFi de secours et serveur MQTT (adresse, port, utilisateur, mot de passe) se changent depuis les options d'Edilkamin Control (**Configurer → ESP32 : WiFi et MQTT**, intégration 2026.12.5).
  - Ordre d'application : WiFi de secours, puis serveur MQTT (essai 10 s), puis WiFi principal (essai 30 s en mémoire vive, enregistré seulement s'il fonctionne). Un réglage qui ne fonctionne pas est annulé : l'ESP32 revient à l'ancien.
  - Résultat renvoyé à Home Assistant (notification), sans aucun mot de passe. L'ordre n'est jamais retenu sur le serveur MQTT.
- Diagnostic : noms du WiFi principal et du WiFi de secours, adresse et port du serveur MQTT (pour pré-remplir le formulaire ; ni utilisateur ni mot de passe).

## 2026.12.3
- **Heure du poêle.** L'horloge du poêle, lue toutes les 10 min, est maintenant décodée : nouveaux capteurs « Heure du poêle » (date et heure) et « Écart de l'horloge du poêle » (en secondes, positif quand le poêle avance), aussi affichés sur la page web de l'ESP32 (écart en rouge à partir de 5 min).
- Capteurs « Horloge du poêle (brut) » et « Horodatage des trames du poêle » retirés (ce dernier ne lisait pas l'horloge).
- Lien www.akoonet.com en bas de la page web.

## 2026.12.2
- **Réseau WiFi de secours.** Un second réseau (nom et mot de passe) se règle sur la page web de l'ESP32 (cadre « WiFi de secours ») ou dans le portail `Edilkamin_BT_AP` à la première installation.
  - Au démarrage : réseau principal (20 s), puis secours (20 s) ; le portail de configuration ne s'ouvre que si aucun ne répond.
  - En marche : réseau perdu plus d'1 min → l'autre réseau (essai chaque minute).
  - Sur le secours, recherche du principal toutes les 15 min et retour dès qu'il est visible.
  - Le réseau principal mémorisé n'est jamais remplacé par le secours. Le mot de passe du secours n'est jamais réaffiché par la page.
- Page web : ligne « Réseau WiFi » (avec « (secours) »). Home Assistant : nouveau capteur « ESP32 réseau WiFi ».

## 2026.12.1
- **Planning de secours : mode Arrêt.** Une plage en mode Arrêt (programmations en Arrêt d'Edilkamin Control 2026.12.1) éteint le poêle au début de la plage quand l'ESP32 applique le planning de secours (Home Assistant absent). Rallumé à la main, le poêle reste allumé jusqu'à la plage suivante.
- La page web affiche « Arrêt » pour ces plages.
- Avec un firmware plus ancien, l'intégration n'envoie pas les plages en Arrêt (elles seraient prises pour du Stand-by).

## 2026.11.7
- Le poêle est relu **15 s après chaque ordre** (Home Assistant ou page web) : allumage, arrêt ou consigne sont confirmés sans attendre la lecture suivante.
- Pendant l'allumage, le préchauffage et l'extinction, l'ESP32 relit le poêle **toutes les 30 s** au lieu de 2 min, puis revient au rythme normal. L'occupation du Bluetooth augmente seulement pendant ces phases.
- Un allumage lancé par le poêle lui-même (sortie de Stand-by) ou par la télécommande reste vu jusqu'à 2 min plus tard.

## 2026.11.6
- **Télécommande sur la page web de l'ESP32** : marche/arrêt, consigne par pas de 0,5 °C, puissance (Auto, P1 à P5), ventilations 1 et 2, Stand-by et Silence (Relax).
- L'arrêt se confirme par un second appui (le bouton devient « Confirmer l'arrêt » pendant 4 s). La consigne part 1,2 s après le dernier appui sur − ou +.
- Les ordres passent par l'ESP32, comme ceux de Home Assistant, et fonctionnent aussi quand Home Assistant est absent. Un changement de consigne est vu par l'intégration comme une dérogation, gardée jusqu'au prochain changement de plage.
- Sécurité : les ordres exigent un en-tête propre à la page (un autre site ne peut pas les envoyer) ; seuls les ordres de la télécommande sont acceptés.

## 2026.11.5
- La page web affiche le **planning de secours** reçu de Home Assistant : horaires, jours, consigne, Marche ou Stand-by, puissance, ventilations et silence de chaque plage. La plage appliquée est mise en évidence quand le planning de secours est actif.
- Tous les textes affichés sur la page web sont échappés (protection contre l'injection de code).

## 2026.11.4
- Température ambiante transmise au dixième de degré à Home Assistant : la précision du thermostat passe de 0,5 °C à 0,1 °C. La consigne reste réglable par pas de 0,5 °C.

## 2026.11.3
- Le Bluetooth du poêle est libéré plus vite : température lue en premier, lectures rapprochées, déconnexion dès que toutes les valeurs sont relues (au lieu de rester 30 s). La télécommande et l'application Edilkamin trouvent le poêle libre plus souvent.
- Nouveaux capteurs « Occupation du Bluetooth » (% sur 15 min) et « Durée de connexion Bluetooth », aussi affichés sur la page web.

## 2026.11.2
- Page web d'état à l'adresse de l'ESP32, protégée par mot de passe (identifiant `admin`, mot de passe réglé dans Home Assistant).
- Adresse IP publiée en MQTT (entité « ESP32 adresse IP », lien « Visiter » sur l'appareil).
- Mise à jour à distance depuis Home Assistant ou depuis la page web, avec contrôle MD5 et retour à la version précédente en cas d'échec.
- Puissance manuelle (Man. P1 à P5) : le mode automatique du poêle est coupé avant l'envoi, la puissance est enfin appliquée.
- Lecture de l'horloge du poêle (valeurs brutes).

## 2026.11.1
- Planning de secours v2 : jusqu'à 10 plages, jours de la semaine et silence (Relax), envoyé par l'intégration. Le format v1 (5 plages) reste accepté.
- Version du firmware affichée dans Home Assistant.

---

# ESP32 firmware — What's new

Version history of the Edilkamin Control ESP32 firmware. Install it from the [install page](https://akoonet-homeassistant.github.io/edilkamin_control/webflash/) or, since 2026.11.2, remotely from Home Assistant (**Settings → Updates → ESP32 firmware**).

These versions are not GitHub releases: the repository releases are the integration's (HACS).

## 2026.12.4
- **WiFi and MQTT from Home Assistant.** Main WiFi, backup WiFi and MQTT server (address, port, user, password) can be changed from the Edilkamin Control options (**Configure → ESP32: WiFi and MQTT**, integration 2026.12.5).
  - Order: backup WiFi, then MQTT server (10 s test), then main WiFi (30 s test in RAM, saved only if it works). A setting that does not work is cancelled: the ESP32 goes back to the previous one.
  - Result sent back to Home Assistant (notification), without any password. The order is never retained on the MQTT server.
- Diagnostics: main and backup WiFi names, MQTT server address and port (to prefill the form; neither user nor password).

## 2026.12.3
- **Stove time.** The stove clock, read every 10 min, is now decoded: new “Heure du poêle” (date and time) and “Écart de l'horloge du poêle” (seconds, positive when the stove is ahead) sensors, also shown on the ESP32 web page (offset in red from 5 min).
- “Horloge du poêle (brut)” and “Horodatage des trames du poêle” sensors removed (the latter did not read the clock).
- www.akoonet.com link at the bottom of the web page.

## 2026.12.2
- **Backup WiFi network.** A second network (name and password) is set on the ESP32 web page (“WiFi de secours” box) or in the `Edilkamin_BT_AP` portal at first install.
  - At boot: main network (20 s), then backup (20 s); the setup portal only opens if neither answers.
  - While running: network lost for more than 1 min → the other network (tried every minute).
  - On the backup, the main network is searched every 15 min and joined again as soon as it is visible.
  - The stored main network is never replaced by the backup. The backup password is never shown again by the page.
- Web page: “Réseau WiFi” line (with “(secours)”). Home Assistant: new “ESP32 réseau WiFi” sensor.

## 2026.12.1
- **Backup schedule: Off mode.** A slot in Off mode (Off schedules of Edilkamin Control 2026.12.1) switches the stove off at the start of the slot when the ESP32 applies the backup schedule (Home Assistant away). Lit by hand, the stove stays on until the next slot.
- The web page shows “Arrêt” (Off) for these slots.
- With an older firmware, the integration does not send Off slots (they would be taken for Standby).

## 2026.11.7
- The stove is read again **15 s after each command** (Home Assistant or web page): on, off or setpoint are confirmed without waiting for the next read.
- During ignition, warm-up and shutdown, the ESP32 reads the stove **every 30 s** instead of 2 min, then goes back to the normal pace. Bluetooth occupancy only rises during these phases.
- An ignition started by the stove itself (leaving Stand-by) or by the remote is still seen up to 2 min later.

## 2026.11.6
- **Remote control on the ESP32 web page**: on/off, setpoint in 0.5 °C steps, power (Auto, P1 to P5), fans 1 and 2, Stand-by and Silent (Relax).
- Turning off is confirmed by a second tap (the button becomes “Confirmer l'arrêt” for 4 s). The setpoint is sent 1.2 s after the last − or + tap.
- Commands go through the ESP32, like Home Assistant's, and also work when Home Assistant is down. A setpoint change is seen by the integration as an override, kept until the next slot change.
- Security: commands require a page-specific header (another site cannot send them); only remote-control commands are accepted.

## 2026.11.5
- The web page shows the **fallback schedule** received from Home Assistant: times, days, setpoint, On or Stand-by, power, fans and silent mode of each slot. The applied slot is highlighted when the fallback schedule is active.
- All text shown on the web page is escaped (protection against code injection).

## 2026.11.4
- Room temperature passed to Home Assistant to a tenth of a degree: thermostat precision goes from 0.5 °C to 0.1 °C. The setpoint is still set in 0.5 °C steps.

## 2026.11.3
- The stove Bluetooth is released sooner: temperature read first, reads closer together, disconnection as soon as all values are read (instead of staying 30 s). The remote and the Edilkamin app find the stove free more often.
- New “Bluetooth occupancy” (% over 15 min) and “Bluetooth connection duration” sensors, also shown on the web page.

## 2026.11.2
- Status web page at the ESP32 address, password protected (user `admin`, password set in Home Assistant).
- IP address published over MQTT (“ESP32 IP address” entity, “Visit” link on the device).
- Remote update from Home Assistant or the web page, with MD5 check and rollback on failure.
- Manual power (Man. P1 to P5): the stove's automatic mode is turned off first, so the power is now applied.
- Stove clock read (raw values).

## 2026.11.1
- Fallback schedule v2: up to 10 slots, days of the week and silent mode, sent by the integration. v1 (5 slots) still accepted.
- Firmware version shown in Home Assistant.
