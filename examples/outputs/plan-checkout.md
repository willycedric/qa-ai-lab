# Plan de test : Passer commande

## Scénario 1 : accès au formulaire client (critère 1)
- Préconditions : utilisateur `standard_user` connecté, un article dans le panier.
- Étapes : ouvrir le panier, cliquer sur « Checkout ».
- Résultat attendu : la page « Checkout: Your Information » affiche les champs prénom, nom et code postal.

## Scénario 2 : champs obligatoires (critère 2)
- Préconditions : formulaire client ouvert.
- Étapes : cliquer sur « Continue » sans rien saisir ; puis saisir prénom et nom sans code postal.
- Résultat attendu : « Error: First Name is required », puis « Error: Postal Code is required » ; on reste sur le formulaire.

## Scénario 3 : récapitulatif et total (critère 3)
- Préconditions : deux articles dans le panier, formulaire rempli.
- Étapes : cliquer sur « Continue ».
- Résultat attendu : les deux articles sont listés ; sous-total = somme des prix ; total = sous-total + taxe.

## Scénario 4 : confirmation (critère 4)
- Préconditions : récapitulatif affiché.
- Étapes : cliquer sur « Finish ».
- Résultat attendu : « Thank you for your order! » ; le badge du panier a disparu.

## Points à clarifier
- La story ne dit pas comment la taxe est calculée : l'application affiche un montant sans taux.
- Le format attendu du code postal n'est pas précisé (français à 5 chiffres, international ?).
- Le comportement avec un panier vide n'est pas décrit ; non exploré ici, à confirmer avec le PO.

## Tool calls

1. `navigate` {"url": "https://www.saucedemo.com"}
2. `fill` {"selector": "[data-test=username]", "text": "standard_user"}
3. `fill` {"selector": "[data-test=password]", "text": "secret_sauce"}
4. `click` {"selector": "[data-test=login-button]"}
5. `list_test_ids` {}
6. `click` {"selector": "[data-test=add-to-cart-sauce-labs-backpack]"}
7. `click` {"selector": "[data-test=shopping-cart-link]"}
8. `click` {"selector": "[data-test=checkout]"}
9. `click` {"selector": "[data-test=continue]"}
10. `fill` {"selector": "[data-test=firstName]", "text": "Camille"}
11. `fill` {"selector": "[data-test=lastName]", "text": "Durand"}
12. `click` {"selector": "[data-test=continue]"}
