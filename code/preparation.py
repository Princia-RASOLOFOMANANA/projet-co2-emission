# préparation des données co2 (our world in data)
# entrée : data/owid-co2-data.csv
# sorties : data/co2_pays.csv (un pays par ligne et par année depuis 1990, avec les colonnes calculées)
# data/co2_monde.csv (la ligne World : totaux et moyennes mondiales)
from pathlib import Path

import pandas as pd

DOSSIER = Path(__file__).resolve().parent.parent
BRUT = DOSSIER / "data" / "owid-co2-data.csv"
SORTIE_PAYS = DOSSIER / "data" / "co2_pays.csv"
SORTIE_MONDE = DOSSIER / "data" / "co2_monde.csv"

# année de référence du protocole de Kyoto
ANNEE_REF = 1990

COLONNES = [
    "country", "year", "iso_code", "population",
    "co2", "share_global_co2", "co2_per_capita",
    "cumulative_co2", "share_global_cumulative_co2",
    "consumption_co2", "trade_co2_share",
]

# lecture du fichier 
df = pd.read_csv(BRUT, usecols=COLONNES)
print(f"Fichier brut : {df.shape[0]} lignes, {df['country'].nunique()} entités, "
      f"{df['year'].min()}-{df['year'].max()}")

# séparer les pays des agrégats 
est_pays = df["iso_code"].notna() & ~df["iso_code"].str.startswith("OWID_", na=False)
est_pays = est_pays | (df["country"] == "Kosovo")

agregats = sorted(df.loc[~est_pays, "country"].unique())
print(f"\nAgrégats retirés ({len(agregats)}) : {agregats}")

monde = df[df["country"] == "World"].copy()
pays = df[est_pays].copy()

# période : de 1990 à la dernière année où le total mondial est connu
annee_fin = int(monde.dropna(subset=["co2", "population"])["year"].max())
pays = pays[pays["year"].between(ANNEE_REF, annee_fin)]
monde = monde[monde["year"].between(ANNEE_REF, annee_fin)]
print(f"\nPériode gardée : {ANNEE_REF}-{annee_fin}")

# lignes inutilisables : sans population ou sans CO2
manquant = pays[pays["population"].isna() | pays["co2"].isna()]
print(f"{len(manquant)} lignes sans population ou sans CO2 retirées, "
      f"pays concernés : {sorted(manquant['country'].unique())}")
pays = pays.dropna(subset=["population", "co2"])

# les émissions liées à la consommation ne sont connues que pour une partie des pays
print(f"Émissions de consommation connues pour {pays['consumption_co2'].notna().sum()} lignes, "
      f"jusqu'en {int(pays.dropna(subset=['consumption_co2'])['year'].max())}")

# contrôles de cohérence
print("\nContrôles :")
for col in ["population", "co2", "co2_per_capita", "cumulative_co2"]:
    print(f"  valeurs négatives dans {col} : {(pays[col] < 0).sum()}")

ecart = (pays["co2"] * 1e6 / pays["population"] - pays["co2_per_capita"]).abs().max()
print(f"  écart max entre co2/population et co2_per_capita : {ecart:.2f} t (arrondis)")

fin = pays[pays["year"] == annee_fin]
total_fin = monde.loc[monde["year"] == annee_fin, "co2"].iloc[0]
print(f"  {annee_fin} : la somme des pays fait {fin['co2'].sum() / total_fin:.1%} du total World "
      f"(le reste = aviation et transport maritime internationaux)")

historique = df[est_pays].sort_values(["country", "year"]).copy()
historique["variation"] = historique.groupby("country")["co2"].pct_change()
sauts = historique[(historique["year"] >= ANNEE_REF) & (historique["co2"] > 50)
                   & (historique["variation"].abs() > 0.5)]
print("  sauts de plus de 50 % en un an (pays > 50 Mt) :")
print(sauts[["country", "year", "co2", "variation"]].to_string(index=False))

# colonnes calculées
# part de la population mondiale (%)
pop_monde = monde.set_index("year")["population"]
pays["part_pop"] = pays["population"] / pays["year"].map(pop_monde) * 100

# indice de surémission : part des émissions / part de la population
# au-dessus de 1, le pays émet plus que son poids démographique
# = les émissions par habitant divisées par la moyenne mondiale
pays["indice_suremission"] = pays["share_global_co2"] / pays["part_pop"]

# émissions cumulées depuis 1750 par habitant actuel
pays["cumul_par_hab"] = pays["cumulative_co2"] * 1e6 / pays["population"]

# évolution depuis 1990 : indice base 100 et variation en %
co2_1990 = pays.loc[pays["year"] == ANNEE_REF].set_index("country")["co2"]
co2_1990 = co2_1990[co2_1990 > 0]
pays["indice_1990"] = pays["co2"] / pays["country"].map(co2_1990) * 100
pays["variation_1990"] = pays["indice_1990"] - 100

monde["indice_1990"] = monde["co2"] / monde.loc[monde["year"] == ANNEE_REF, "co2"].iloc[0] * 100

print("\nColonnes calculées : part_pop, indice_suremission, cumul_par_hab, indice_1990, variation_1990")

# sauvegarde
pays.drop(columns="iso_code").round(3).to_csv(SORTIE_PAYS, index=False)
monde[["year", "population", "co2", "co2_per_capita", "cumulative_co2", "indice_1990"]] \
    .round(3).to_csv(SORTIE_MONDE, index=False)
print(f"\nOK : {SORTIE_PAYS.name} ({len(pays)} lignes, {pays['country'].nunique()} pays)")
print(f"OK : {SORTIE_MONDE.name} ({len(monde)} lignes)")
