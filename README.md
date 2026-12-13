# Émissions de CO₂ : qui contribue le plus ?

![Python](https://img.shields.io/badge/Python-3.11-3776AB)
![Streamlit](https://img.shields.io/badge/Streamlit-1.50%2B-FF4B4B)
![Plotly](https://img.shields.io/badge/Plotly-6.0%2B-3F4F75)

Application web d'analyse des émissions de CO₂ par pays, de 1750 à 2025.

**Lien vers l'application : https://co2-emissions-pays.streamlit.app/**

## Présentation

Lors des négociations sur le climat, chaque pays avance les chiffres qui servent sa position. Avec les mêmes données, on peut pourtant désigner des responsables très différents.

L'application s'adresse par exemple à un négociateur climat. Elle lui montre qu'il faut se méfier des chiffres présentés sous un seul angle, lui propose pour chaque question un graphique plus fiable, puis réunit tous les indicateurs dans un tableau de bord.

Elle contient six onglets :

- **Introduction** : chiffres clés et question étudiée ;
- **Indicateur**, **Période** et **Échelle** : deux graphiques des mêmes données qui mènent à des conclusions différentes, puis un graphique amélioré ;
- **Tableau de bord** : classement des plus gros émetteurs selon tous les indicateurs ;
- **Conclusion** : réponse à la question et limites des données.

L'année, le nombre de pays et la population minimale se règlent avec des filtres, et les interprétations se mettent à jour automatiquement.

## Méthodologie

**Données :** [Our World in Data](https://github.com/owid/co2-data), d'après le Global Carbon Project, sous licence CC BY 4.0. Le fichier couvre 259 pays et régions de 1750 à 2025, pour le CO₂ issu des énergies fossiles et de l'industrie.

**Préparation :** le script [`code/preparation.py`](code/preparation.py) garde 11 colonnes sur 79, retire les regroupements qui ne sont pas des pays (continents, groupes de revenus) et les lignes incomplètes, puis calcule les indicateurs. Il produit `co2_pays.csv` (219 pays, de 1990 à 2025) et `co2_monde.csv` (totaux mondiaux).

**Indicateurs :**

- émissions totales et part des émissions mondiales ;
- émissions par habitant ;
- indice de surémission : part des émissions divisée par part de la population ;
- part du CO₂ émis depuis 1750 ;
- évolution depuis 1990, en indice base 100 ;
- écart entre le CO₂ consommé et le CO₂ produit.

## Résultats

En 2025, aucun pays n'arrive en tête sur tous les indicateurs :

- la **Chine** est le premier émetteur, avec 31,8 % du total mondial, mais seulement 20e par habitant ;
- le **Qatar** émet le plus par habitant, avec 31,5 t contre 4,7 t en moyenne dans le monde ;
- les **États-Unis** ont émis le plus de CO₂ depuis 1750, avec 23,3 % du total ;
- l'**Inde** a multiplié ses émissions par 5,5 depuis 1990, tandis que l'**Allemagne** les a réduites de 46 %.

Le classement dépend donc autant de ce que l'on mesure et de la façon dont on le représente que des données elles-mêmes.

## Lancement

Prérequis : Python 3.11 ou plus récent.

```bash
git clone https://github.com/Princia-RASOLOFOMANANA/projet-co2-emission.git
cd projet-co2-emission
pip install -r requirements.txt
streamlit run app.py
```

L'application s'ouvre à l'adresse `http://localhost:8501`.

Les fichiers préparés sont fournis dans `data/`. Pour les recalculer, placer [`owid-co2-data.csv`](https://github.com/owid/co2-data) dans `data/`, puis lancer `python code/preparation.py`.

## Structure du projet

```
.
├── app.py                  Application Streamlit
├── code/preparation.py     Préparation des données
├── data/                   Données préparées
├── assets/banniere.svg     Bannière
├── .streamlit/config.toml  Thème
└── requirements.txt        Dépendances
```

## Autrice

Princia RASOLOFOMANANA
