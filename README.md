# qa-ai-lab

[![CI](https://github.com/willycedric/qa-ai-lab/actions/workflows/ci.yml/badge.svg)](https://github.com/willycedric/qa-ai-lab/actions/workflows/ci.yml)

> **En bref.** Trois agents IA pour le test, qui pilotent un vrai navigateur Playwright via MCP :
> un planificateur lit une user story et propose un plan de test, un générateur écrit les tests
> pytest-playwright, un « healer » propose un correctif quand un test casse. Rien n'est appliqué
> automatiquement : chaque sortie est une proposition à relire, et un garde-fou refuse tout correctif
> qui touche aux assertions.

Des agents de planification, de génération et de réparation de tests qui pilotent un vrai navigateur
Playwright via le Model Context Protocol (MCP), avec une relecture humaine obligatoire sur tout ce
qu'ils produisent.

## Lancer le projet

```bash
make install   # uv sync + Chromium
make demo      # plan, génération et réparation sur la story et le test cassé fournis
make test      # tests unitaires + un test e2e de fumée sur le site de démo
```

`make demo` ne demande aucune clé d'API : la démo rejoue des réponses de modèle écrites à l'avance
(voir plus bas), tandis que chaque appel d'outil s'exécute réellement sur le navigateur et le site.

## Fonctionnement

```
story.md ──► planner ──► proposals/plans/*.md ──► generator ──► proposals/generated/test_*.py
                │                                     │              (exécuté avec pytest
                └─── outils MCP : navigate, snapshot, fill, click, list_test_ids ───┘  avant d'être proposé)

test cassé ──► healer ──► proposals/heal/*.diff ──► garde-fou de revue ──► copie corrigée relancée
```

- **`browser_server.py`** : un petit serveur MCP (SDK Python MCP) qui expose Playwright sous forme
d'outils. Ils renvoient des snapshots ARIA plutôt que du HTML, pour que le modèle raisonne sur les
rôles, les noms et les test ids. Une action en échec renvoie l'erreur et le snapshot courant au lieu
de lever une exception : c'est ce qui permet au healer de voir pourquoi un locator a cassé. La
variable `MCP_BROWSER_COMMAND` permet de brancher un autre serveur MCP de navigateur à sa place.
- **`agent.py`** : une boucle d'appels d'outils simple sur l'API Messages d'Anthropic, avec la trace
de chaque appel d'outil.
- **`agents.py`** : les trois rôles, chacun avec son prompt dans `prompts/`. Ils écrivent uniquement
dans `proposals/`, jamais dans `tests/`. Le test généré est exécuté avant d'être proposé ; le
correctif du healer est appliqué sur une copie dans `proposals/heal/` puis relancé, le fichier
d'origine n'est pas modifié.
- **`review.py`** : le garde-fou. Un diff de réparation ne peut toucher que le fichier visé et ne
peut modifier aucun matcher d'assertion ni aucune valeur attendue : un correctif qui fait passer un
test en l'affaiblissant est refusé.

Des exemples de sorties de la démo sont versionnés dans [`examples/outputs/`](examples/outputs/).

## Modes du modèle

| `LLM_MODE` | Prérequis | Comportement |
|---|---|---|
| `scripted` (défaut) | aucun | rejoue `scripted/*.json`, déterministe, utilisé en CI |
| `live` | `ANTHROPIC_API_KEY`, `LLM_MODEL` | appelle le modèle |
| `record` | comme `live` | appelle le modèle et enregistre chaque réponse dans `scripted/*.recorded.json` |

Les fichiers de `scripted/` sont des réponses **écrites à la main** qui reproduisent le déroulé d'un
agent, pour pouvoir montrer et tester la chaîne hors ligne. Ce ne sont pas des enregistrements d'un
modèle. Pour les remplacer par de vrais enregistrements, copier `.env.example` en `.env`, le
compléter et lancer `make record`.

## Arborescence

```
src/qa_ai_lab/   serveur et client MCP, modes du modèle, boucle d'agent, rôles, garde-fou, CLI
prompts/         prompts système du planner, du generator et du healer
stories/         user stories (en français)
scripted/        réponses de modèle hors ligne pour la démo
examples/        un test volontairement cassé et des exemples de sorties
tests/unit/      tests du garde-fou, de la boucle d'agent et du serveur MCP
tests/e2e/       test de fumée sur le site de démo
```

## Notes

- La cible est [saucedemo.com](https://www.saucedemo.com), un site d'entraînement public. Son mot de
passe de connexion est publié sur le site lui-même ; il est lu depuis `DEMO_PASSWORD`, avec cette
valeur publique par défaut.
- Python 3.12, uv, ruff, mypy (strict), pytest-playwright.

## Licence

MIT, voir [LICENSE](LICENSE).
