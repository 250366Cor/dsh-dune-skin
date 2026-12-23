# Skin Dune

Un skin pour l'interface Web de DeepSeek Harness, inspiré de l'esthétique des films *Dune* : sable clair, cuivre d'épice, nuit brune profonde, illustration originale des dunes d'Arrakis, léger grain cinématographique et portrait de Bene Gesserit dans le héros de nouvelle session.

## Ce que fait le skin

- Recolore l'interface avec les jetons de thème officiels (`--dsw-alias-*`, surfaces, textes, boutons, menus, code, bulles, barres de défilement, etc.).
- Suit le réglage **Apparence** de DSH : en mode Clair, la palette devient un parchemin d'Arrakis et le fond d'écran utilise la variante jour ; en mode Sombre, une nuit du désert et la variante crépuscule ; en mode Système, tout bascule avec le système.
- Affiche une illustration originale des dunes d'Arrakis, générée procéduralement : soleil bas à gauche, grande planète à l'arrière-plan à droite, petit voyageur sur la crête et étoiles discrètes. Deux étalonnages (jour et crépuscule) l'adaptent au mode d'apparence. La coque et le panneau de conversation deviennent translucides, un voile local protège la colonne de texte (largeur `--dsh-chat-content-width`).
- Laisse aux surfaces qui portent du texte leur propre fond : cartes et champ de saisie opaques ou presque ; menus en verre dépoli (72 % + flou) ou à 94 % selon leur type ; masques collants et barre de composition utilisant le fond de base à 90–92 %. Les toasts suivent la palette (clairs en mode clair, sombres en mode sombre).
- Accorde les couleurs sémantiques (erreur, succès, alerte), les liens et les boutons d'information à la palette.
- Ajoute un grain fin au-dessus de l'interface. Cette couche ignore les événements de pointeur et n'anime rien.
- Dans la barre latérale, remplace la ligne de marque locale par une composition verticale : un bandeau de ver des sables original, puis le numéro de version, puis le texte **DSH Local Build**. Le bandeau mesure les deux tiers de la largeur de la barre latérale et 1,5 fois la hauteur nominale de l'icône DeepSeek (36 px pour 24 px) ; l'icône baleine est masquée dans cette composition et le bandeau commence à gauche. Cette composition ne s'applique qu'au fallback local-build (avec numéro de version) ; la marque officielle n'est pas modifiée.
- Dans le héros d'une nouvelle session, remplace la baleine et le texte « Into the Unknown » par un portrait photoréaliste de Bene Gesserit (généré par IA, 1024×1024) affiché à 68 px (le double de l'icône précédente, 34 px), et par la phrase « La peur est le tueur de l'esprit. » (citation de *Dune*). Le badge « Preview » reste affiché ; les titres personnalisés (sans ce badge) ne sont pas remplacés.
- Ne touche pas aux polices ni au comportement des contrôles ; les modifications de contenu concernent la marque de la barre latérale et le héros de nouvelle session.

## Utilisation

Le skin est actif tant que le plugin est activé.

1. Ouvrir **Plugins**.
2. Trouver la ligne **Dune skin** (ou **Skin Dune** en français).
3. Utiliser l'interrupteur de la ligne pour l'activer ou le désactiver.

Le désactiver retire immédiatement la palette, le fond d'écran, le bandeau de la barre latérale, le portrait et la citation du héros, ainsi que la couche décorative ; l'apparence standard revient sans redémarrage. Le choix d'apparence Clair / Sombre / Système reste celui de DSH et n'est pas modifié.

## Confidentialité et limites

- Aucun accès réseau, aucune requête, aucun compte, aucune télémétrie.
- Aucun fichier n'est lu ou écrit au runtime, aucun réglage n'est enregistré : le skin est purement visuel et réversible.
- Le fond d'écran, le bandeau de ver des sables, l'icône et le grain sont des créations originales locales, embarquées dans le module (aucune requête d'asset et aucune image du film). Le fond d'écran et le bandeau sont générés par `scripts/generate_wallpaper.py` et `scripts/generate_sandworm.py`. Le portrait de Bene Gesserit est une image photoréaliste générée par IA avec FLUX.1 [schnell] (Black Forest Labs, licence Apache 2.0) via l'espace officiel Hugging Face ; sa provenance et son prompt sont dans [assets/bene-gesserit-portrait.md](assets/bene-gesserit-portrait.md). Les images originales, le grain et les générateurs sont dédiés au domaine public (CC0 1.0) : voir [assets/LICENSE.md](assets/LICENSE.md) ; le portrait est fourni avec sa provenance et le modèle FLUX.1 [schnell] est distribué sous Apache 2.0. La phrase « La peur est le tueur de l'esprit. » est une courte citation de *Dune* (Frank Herbert), non couverte par cette dédicace. Le code du plugin est publié sous licence MIT (voir [LICENSE](LICENSE)).
- Le skin n'est pas un thème sélectionnable dans la rangée Apparence : il se superpose à la palette active. DSH ne persiste pas les thèmes tiers dans ce sélecteur.
- La page d'accueil native de l'application Desktop n'est pas couverte.
- Le rendu cible la coque via `data-shell-overlay` et la colonne centrale via les ancres de slot `data-slot="main"`, `data-conversation-content` et `data-conversation-scroll` (`data-global-panel` sert de repli quand il est présent). Si une future version de DSH les renomme, le fond peut cesser de transparaître derrière la coque ; la palette reste appliquée.
- Le héros de nouvelle session cible le slot `conversation.hero.brand.mark` et repère le titre par défaut par son badge « Preview ». Un titre personnalisé sans ce badge n'est pas remplacé ; le portrait et la citation sont injectés par le slot et le service de locale du client.
- Les règles de transparence de la coque sont renforcées pour passer devant les règles Desktop macOS/Windows ; leur rendu réel n'a pas été vérifié visuellement dans cette session (pas de contrôle navigateur).

## Technique

Le module client déclare `inject: ['theme', 'slots', 'locale']` et, à l'activation :

- appelle `ctx.theme.overrideTokens('@local/dune-skin', …)` avec une table `[clair, sombre]` par jeton ;
- injecte une feuille de style globale nettoyée à la désactivation ; elle pose le fond d'écran, les voiles de lisibilité et la transparence ciblée de la coque ;
- enregistre le grain dans le slot `shell.overlay` (id `dune-skin.atmosphere`, ordre `-100`) ;
- enregistre le portrait et la citation dans le slot `conversation.hero.brand.mark` ; la phrase est fournie par la clé de locale cliente `dune-skin.hero`.

Les sources visuelles sont dans `assets/` : `arrakis-wallpaper.webp` (maître 2560×1440), `arrakis-day.webp` et `arrakis-dusk.webp` (variantes 1920×1080 utilisées par le skin), `sandworm-banner.webp` (bandeau de la barre latérale, 1800×300) et `bene-gesserit-portrait.webp` (portrait photoréaliste 1024×1024 généré par IA du héros ; provenance dans `assets/bene-gesserit-portrait.md`). Le fond d'écran et le bandeau sont produits par `scripts/generate_wallpaper.py` et `scripts/generate_sandworm.py` (Python, numpy, scipy, Pillow — uniquement pour régénérer). Toutes les images sont encodées en data URI par `scripts/embed-wallpaper.mjs` (`node scripts/embed-wallpaper.mjs`). Le `client.js` installé est autonome ; les constantes `WALLPAPER_LIGHT`, `WALLPAPER_DARK`, `SANDWORM_BANNER` et `BENE_GESSERIT_PORTRAIT` sont réécrites par le script.

La transparence cible uniquement la coque : la règle utilise `:root body` pour battre les règles `[data-platform='darwin'] .centerCol` et `[data-windows-titlebar] .centerCol/.frame` livrées. Sur macOS, `--dsw-specific-sidebar-tint` reprend le fond de barre latérale (au lieu du mélange à 40–50 %) pour conserver le même contraste. Le voile de conversation est un fond en dégradé sur `[data-conversation-scroll]`, centré sur `--dsh-chat-content-width` (repli 880 px).

Aucune dépendance, aucun script d'installation, aucun build requis. Compatible avec la version `0.2.2-rc.5` de DSH (voir `engines.dsh`).

## Contrastes (calcul indicatif)

Minima calculés en composant les deux images avec les voiles CSS déclarés — ce ne sont pas des mesures de navigateur. Ils portent sur une colonne de discussion de 880 px centrée (1920×1080) ; l'en-tête et la barre latérale Web restent dans la même plage, avec un minimum de 4,5 pour les textes retenus. Ils tiennent compte de la bande de discussion sombre à 72 % et de la barre latérale sombre à 80 %. Le rendu Desktop (notamment la cascade macOS/Windows et la barre latérale) reste à vérifier visuellement.

| Paire | Clair | Sombre |
| --- | --- | --- |
| Texte primaire / secondaire / tertiaire | 9,1 / 4,9 / 4,6 | 10,2 / 5,4 / 4,8 |
| Lien et accent métier (teal) | 4,7 | 5,8 |
| Erreur / succès / alerte | 4,7 / 4,6 / 4,7 | 4,7 / 6,2 / 6,0 |

Autres points vérifiés : texte et icônes des toasts ≥ 7,3 ; badges d'information 4,6–4,7 ; icône blanche du bouton d'envoi 7,9 en clair et 3,0 en sombre ; textes de succès et d'alerte sur leurs fonds teintés ≥ 6,3. L'icône blanche sur fond d'erreur en mode sombre est le seul point sous 3:1 (2,7) ; le texte d'erreur, lui, est ≥ 4,5.

## English

A Web-interface skin inspired by the *Dune* films: parchment sand in light mode, deep umber in dark mode, spice-copper brand accents, teal information accents, an original procedural dune-and-planet wallpaper, a faint grain layer, and a photorealistic hero portrait of a Bene Gesserit. It follows DSH's **Appearance** setting (Light / Dark / System) and recolors the interface through the official theme tokens, leaving typography and control behavior unchanged.

The wallpaper is an original procedural illustration: dunes, a low sun on the left, a large banded planet on the right, a small traveller on the crest, and faint stars. It is generated entirely by `scripts/generate_wallpaper.py` with no external image, then graded into a day and a dusk variant for the skin. The master is 2560×1440; the skin uses 1920×1080 variants. The shell and conversation pane become translucent, a soft scrim stays behind the conversation column, and surfaces that carry text keep their own fills (cards and the composer field stay opaque or near-opaque; menus use their frosted 72% + blur or 94% surfaces; sticky masks and the composer backdrop use the base token at 90–92%). Semantic colors (error, success, warning), links, and information buttons are retinted for the new surfaces; toasts follow the palette (light in light mode, dark in dark mode).

In the sidebar, the local-build brand is rearranged into a vertical stack: an original sandworm banner, then the version, then **DSH Local Build**. The banner is 2/3 of the sidebar width and 1.5× the DeepSeek icon height (36px for the 24px icon); the whale mark is hidden in this composition and the banner starts at the left. This targets only the local-build fallback with a version; official brand artwork is unchanged.

In the new-session hero, the whale mark and the default tagline are replaced by a photorealistic AI-generated portrait of a Bene Gesserit, displayed at 68px (twice the previous 34px mark), and the sentence « La peur est le tueur de l'esprit. » (a short quotation from *Dune*). The « Preview » badge stays visible, and custom headline text (shown without that badge) keeps its own wording instead of the quotation.

**Usage:** the skin is active while the plugin is enabled. Open **Plugins**, find the **Dune skin** row, and use its switch to enable or disable it. Disabling restores the standard look immediately. It is not an entry in the Appearance selector, because DSH does not persist third-party theme ids there.

**Privacy and limits:** no network access, no telemetry, no runtime file reads or writes, no persisted settings. The wallpapers, sandworm banner, icon, grain, and generators are original creations dedicated to the public domain under CC0 1.0; see [assets/LICENSE.md](assets/LICENSE.md). The Bene Gesserit portrait is a photorealistic image generated by AI with FLUX.1 [schnell] (Black Forest Labs, Apache 2.0) via the official Hugging Face Space; its provenance and prompt are in [assets/bene-gesserit-portrait.md](assets/bene-gesserit-portrait.md). The portrait is supplied with that provenance, and the model FLUX.1 [schnell] is distributed under Apache 2.0. The sentence « La peur est le tueur de l'esprit. » is a short quotation from *Dune* (Frank Herbert), not covered by that dedication. The plugin code is licensed under MIT (see [LICENSE](LICENSE)). The hero replacement targets the `conversation.hero.brand.mark` slot and identifies the default title by its Preview badge; custom headlines without that badge are left intact. The portrait and quotation are injected through that slot and the client locale service. The native Desktop welcome page is not themed. The rendering targets the shell via `data-shell-overlay` and the centre column via the slot anchors `data-slot="main"`, `data-conversation-content`, and `data-conversation-scroll` (`data-global-panel` is a fallback when present); if a future DSH release renames them, the wallpaper may stop showing through the shell while the palette still applies. The hero replacement also depends on the hero's structural DOM for the Preview-badge marker. On macOS the sidebar tint uses the full sidebar fill instead of the shipped 40–50% mix. The transparency rules raise their specificity to beat the shipped macOS/Windows column rules; Desktop rendering was not visually verified in this session (no browser control). Calculated contrast minima are listed in the French section above; they are calculations, not browser measurements.

**Building:** images live in `assets/`; run `node scripts/embed-wallpaper.mjs` to rewrite the four data-URI constants (the day and dusk wallpapers, the sandworm banner, and the Bene Gesserit portrait) in `client.js`. The installed client is self-contained. The client module calls `ctx.theme.overrideTokens('@local/dune-skin', …)`, injects a disposable stylesheet, registers a pointer-events-free `shell.overlay` entry (`dune-skin.atmosphere`) for the grain, registers the hero portrait in `conversation.hero.brand.mark`, and supplies the quotation through the client locale service.
