# application streamlit : émissions de CO2, qui contribue le plus ?
# une même donnée, plusieurs interprétations selon l'indicateur et le graphique choisis
# lancer avec : streamlit run app.py
import base64
import math
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

DOSSIER = Path(__file__).resolve().parent

# couleurs du thème
VERT_FONCE = "#1F5136"
VERT = "#2E7D32"
GRIS_BLEU = "#9DB4C0"
GRIS = "#B0B0B0"

# une couleur fixe par pays dans tous les graphiques
# couleurs foncées pour que les noms restent lisibles sur fond blanc
COULEURS = {
    "China": "#D55E00", "United States": "#0072B2", "India": "#B87A00",
    "Russia": "#B0568A", "Japan": "#00805E", "Germany": "#2B8CC4",
    "United Kingdom": "#000000", "Iran": "#882255", "Indonesia": "#2E8577",
    "Saudi Arabia": "#77771F", "South Korea": "#332288",
    "Canada": "#661100", "Ukraine": "#5C7FA3", "France": "#AA4499", "Italy": "#117733",
}

NOMS_FR = {
    "China": "Chine", "United States": "États-Unis", "India": "Inde", "Russia": "Russie",
    "Japan": "Japon", "Iran": "Iran", "Indonesia": "Indonésie", "Saudi Arabia": "Arabie saoudite",
    "South Korea": "Corée du Sud", "Germany": "Allemagne", "Canada": "Canada", "Brazil": "Brésil",
    "Mexico": "Mexique", "Turkey": "Turquie", "South Africa": "Afrique du Sud",
    "Australia": "Australie", "United Kingdom": "Royaume-Uni", "France": "France",
    "Italy": "Italie", "Poland": "Pologne", "Ukraine": "Ukraine", "Kazakhstan": "Kazakhstan",
    "Qatar": "Qatar", "Bahrain": "Bahreïn", "Kuwait": "Koweït", "Brunei": "Brunei",
    "Trinidad and Tobago": "Trinité-et-Tobago", "United Arab Emirates": "Émirats arabes unis",
    "Oman": "Oman", "Vietnam": "Viêt Nam", "Thailand": "Thaïlande", "Malaysia": "Malaisie",
    "Egypt": "Égypte", "Spain": "Espagne", "Taiwan": "Taïwan", "Turkmenistan": "Turkménistan",
    "Mongolia": "Mongolie", "Libya": "Libye", "Singapore": "Singapour",
    "Netherlands": "Pays-Bas", "Belgium": "Belgique", "Luxembourg": "Luxembourg",
    "New Caledonia": "Nouvelle-Calédonie", "Faroe Islands": "Îles Féroé", "Palau": "Palaos",
    "Sint Maarten (Dutch part)": "Saint-Martin (NL)",
    "Saint Pierre and Miquelon": "Saint-Pierre-et-Miquelon", "Iraq": "Irak",
    "Argentina": "Argentine", "Pakistan": "Pakistan", "Nigeria": "Nigeria",
    "Algeria": "Algérie", "Philippines": "Philippines", "Bangladesh": "Bangladesh",
    "Venezuela": "Venezuela", "Czechia": "Tchéquie", "Uzbekistan": "Ouzbékistan", "Curacao": "Curaçao",
}

st.set_page_config(page_title="CO₂ : qui contribue le plus ?", layout="wide")

# style : onglets et noms de colonnes en gras, tableaux à angles droits et bords noirs
st.markdown("""<style>
[role="tab"] p {font-weight: 700 !important;}
table.grille {width: 100%; border-collapse: collapse !important; border: 1px solid #000 !important;
              border-radius: 0 !important; margin: 0 0 1rem 0; color: #000;}
table.grille th, table.grille td {border: 1px solid #000 !important; padding: 4px 6px !important;
              font-size: 14px; line-height: 1.5; color: #000 !important; vertical-align: middle;}
table.grille th {font-weight: 700 !important; text-align: left; background: none;}
table.large th, table.large td {padding: 6px 7px !important; white-space: nowrap;}
table.large th {white-space: normal;}
div.bloc {background: #DDEFE4; padding: 14px 16px; height: 100%; min-height: 150px; box-sizing: border-box; color: #16332A; margin-bottom: 1rem;}
div.bloc .titre {font-size: 14px; margin-bottom: 4px;}
div.bloc .valeur {font-size: 30px; font-weight: 700; color: #1F5136; line-height: 1.2;}
div.bloc .note {font-size: 13px; margin-top: 6px;}
table.grille td.nombre, table.grille th.nombre {text-align: right;}
.pied {border-top: 2px solid #CDE7D2; margin-top: 3rem; padding: 1.5rem 0 .5rem; color: #16332A;
       font-size: .95rem; line-height: 1.7;}
.pied b {font-size: 1.05rem;}
</style>""", unsafe_allow_html=True)


# chargement des données
# lit les fichiers préparés par code/preparation.py
@st.cache_data
def charger():
    pays = pd.read_csv(DOSSIER / "data" / "co2_pays.csv")
    monde = pd.read_csv(DOSSIER / "data" / "co2_monde.csv").set_index("year")
    pays["nom"] = pays["country"].map(NOMS_FR).fillna(pays["country"])
    return pays, monde


# bannière en svg, convertie pour être affichée dans la page
@st.cache_data
def banniere():
    svg = (DOSSIER / "assets" / "banniere.svg").read_bytes()
    return base64.b64encode(svg).decode()


pays, monde = charger()
ANNEE_MIN, ANNEE_MAX = int(pays["year"].min()), int(pays["year"].max())
if "trade_co2_share" not in pays.columns:
    st.error("Les données préparées sont anciennes : relancer  python code/preparation.py")
    st.stop()
ANNEE_CONSO = int(pays.dropna(subset=["trade_co2_share"])["year"].max())


# fonctions utiles
# écrit un nombre au format français : 12345.6 devient 12 345,6
def fr(valeur, decimales=1):
    return f"{valeur:,.{decimales}f}".replace(",", " ").replace(".", ",")


# écrit une variation avec son signe : +12 % ou −5 %
def signe(valeur, decimales=0):
    return f"{'+' if valeur >= 0 else '−'}{fr(abs(valeur), decimales)} %"


# article de chaque pays cité dans les phrases (les autres noms s'écrivent sans article)
ARTICLES = {
    "la ": ["Chine", "Russie", "Corée du Sud", "Turquie", "Pologne", "France", "Mongolie", "Libye", "Belgique",
            "Nouvelle-Calédonie", "Tchéquie"],
    "le ": ["Japon", "Canada", "Brésil", "Mexique", "Royaume-Uni", "Kazakhstan", "Qatar", "Koweït", "Brunei",
            "Turkménistan", "Luxembourg", "Pakistan", "Nigeria", "Bangladesh", "Venezuela", "Viêt Nam"],
    "l'": ["Inde", "Iran", "Indonésie", "Arabie saoudite", "Allemagne", "Afrique du Sud", "Australie", "Italie",
           "Ukraine", "Égypte", "Espagne", "Irak", "Argentine", "Algérie", "Ouzbékistan"],
    "les ": ["États-Unis", "Émirats arabes unis", "Pays-Bas", "Philippines"],
}
ARTICLE = {nom: article for article, noms_pays in ARTICLES.items() for nom in noms_pays}


# ajoute l'article devant le nom du pays : la Chine, les États-Unis
def le(nom):
    return ARTICLE.get(nom, "") + nom


# même chose avec « de » : de la Chine, du Japon, des États-Unis
def de(nom):
    article = ARTICLE.get(nom, "")
    if article in ("le ", "les "):
        return {"le ": "du ", "les ": "des "}[article] + nom
    return ("de " if article or nom[0] not in "AEIOUYÉ" else "d'") + article + nom


def maj(texte):
    return texte[0].upper() + texte[1:]


def couleur(pays_en):
    return COULEURS.get(pays_en, GRIS)


# mise en forme commune des graphiques améliorés : titre à gauche, fond blanc, pas de légende
def mise_en_forme(fig, titre, hauteur=480):
    fig.update_layout(
        title=dict(text=f"<b>{titre}</b>",
                   x=0, xanchor="left", y=1, yref="container", yanchor="top", pad=dict(t=16),
                   font=dict(color=VERT_FONCE, size=20)),
        template="simple_white", plot_bgcolor="white", paper_bgcolor="white",
        separators=", ", font=dict(size=14, color="#16332A"),
        margin=dict(l=10, r=40, t=80, b=50), showlegend=False, height=hauteur,
    )
    return fig


# tableau html à bords noirs, les colonnes de nombres sont alignées à droite
def tableau(lignes, colonnes, nombres=(), classe="grille"):
    def cellule(balise, i, contenu):
        return f"<{balise}{' class=nombre' if i in nombres else ''}>{contenu}</{balise}>"
    entete = "".join(cellule("th", i, c) for i, c in enumerate(colonnes))
    corps = "".join("<tr>" + "".join(cellule("td", i, c) for i, c in enumerate(ligne)) + "</tr>" for ligne in lignes)
    st.markdown(f"<div style='overflow-x:auto'><table class='{classe}'><thead><tr>{entete}</tr></thead><tbody>{corps}</tbody></table></div>",
                unsafe_allow_html=True)


# indicateurs clés : un bloc vert par indicateur avec un titre, une valeur et une précision
def blocs(contenus):
    for colonne, (titre, valeur, note) in zip(st.columns(len(contenus)), contenus):
        colonne.markdown(f"<div class='bloc'><div class='titre'>{titre}</div><div class='valeur'>{valeur}</div>"
                         f"<div class='note'>{note}</div></div>", unsafe_allow_html=True)


# pourcentage précédé d'une petite barre qui part de zéro
def jauge(valeur, maximum):
    return (f"<div style='display:flex;align-items:center;justify-content:flex-end;white-space:nowrap'>"
            f"<div style='width:50px;margin-right:6px'><div style='height:10px;background:{VERT};"
            f"width:{valeur / maximum * 100:.0f}%'></div></div>{fr(valeur)} %</div>")


# affiche un graphique, l'icône appareil photo l'enregistre en png
def afficher(fig, nom_fichier):
    st.plotly_chart(
        fig, theme=None,
        config={"displaylogo": False,
                "modeBarButtonsToRemove": ["zoom2d", "pan2d", "select2d", "lasso2d", "zoomIn2d",
                                           "zoomOut2d", "autoScale2d", "resetScale2d"],
                "toImageButtonOptions": {"format": "png", "filename": nom_fichier, "scale": 2}},
    )


def lecture(titre, texte):
    st.markdown(f"**{titre}.** {texte}")



def argument(texte):
    st.markdown(f"**Argument pour la négociation.** {texte}")


# même chose avec « à » : à la Chine, au Japon, aux États-Unis
def a(nom):
    article = ARTICLE.get(nom, "")
    return {"le ": "au ", "les ": "aux "}.get(article, "à " + article) + nom


# écarte les étiquettes trop proches pour qu'elles ne se chevauchent pas
def etaler(valeurs, ecart, plancher=0):
    ordre = sorted(range(len(valeurs)), key=lambda i: valeurs[i])
    positions = list(valeurs)
    for _ in range(500):
        for bas, haut in zip(ordre, ordre[1:]):
            manque = ecart - (positions[haut] - positions[bas])
            if manque > 0:
                positions[bas] = max(positions[bas] - manque / 2, plancher + ecart / 3)
                positions[haut] += manque / 2
    return positions


# place le nom de chaque point du nuage là où il gêne le moins
# d'abord collé au point, sinon un peu plus loin et relié au point par un trait
def placer_etiquettes(points, obstacles, largeur, hauteur):
    positions = [(9, 0, "left", "middle", False), (-9, 0, "right", "middle", False),
                 (0, 9, "center", "bottom", False), (0, -9, "center", "top", False),
                 (6, 6, "left", "bottom", False), (6, -6, "left", "top", False),
                 (-6, 6, "right", "bottom", False), (-6, -6, "right", "top", False)]
    for d in (36, 52, 70):
        positions += [(dx, dy, "center", "middle", True) for dx, dy in
                      [(0, d), (0, -d), (d, d * 0.6), (-d, d * 0.6), (d, -d * 0.6), (-d, -d * 0.6)]]
    occupe = list(obstacles) + [(x - 8, y - 8, x + 8, y + 8) for x, y, _ in points]

    def boite(x, y, texte, dx, dy, ax, ay, fleche):
        l, h = 6.6 * len(texte) + 6, 22
        if fleche:
            dx += l / 2 * (1 if dx > 0 else -1 if dx < 0 else 0)
        x0 = {"left": x + dx, "right": x + dx - l, "center": x + dx - l / 2}[ax]
        y0 = {"bottom": y + dy, "top": y + dy - h, "middle": y + dy - h / 2}[ay]
        return x0, y0, x0 + l, y0 + h

    def recouvrement(r):
        total = sum(max(0, min(r[2], o[2]) - max(r[0], o[0])) * max(0, min(r[3], o[3]) - max(r[1], o[1]))
                    for o in occupe)
        dehors = max(0, -r[0]) + max(0, r[2] - largeur) + max(0, -r[1]) + max(0, r[3] - hauteur)
        return total + 100 * dehors

    choix = []
    for x, y, texte in points:
        meilleur = min(positions, key=lambda p: (recouvrement(boite(x, y, texte, *p)), positions.index(p)))
        x0, y0, x1, y1 = boite(x, y, texte, *meilleur)
        occupe.append((x0, y0, x1, y1))
        dx, dy, ax, ay, fleche = meilleur
        # pour un trait, on garde la position du centre de l'étiquette
        choix.append(((x0 + x1) / 2 - x, (y0 + y1) / 2 - y, "center", "middle", True) if fleche else meilleur)
    return choix


# accorde le verbe avec le pays : la Chine émet, les États-Unis émettent
def accord(nom, singulier, pluriel):
    return pluriel if le(nom).startswith("les ") else singulier


# titre à gauche et fond blanc pour les graphiques côte à côte
def titre_vert(fig, titre, hauteur):
    fig.update_layout(
        template="simple_white", plot_bgcolor="white", paper_bgcolor="white", separators=", ", height=hauteur,
        title=dict(text=f"<b>{titre}</b>", x=0, xanchor="left", font=dict(size=17, color=VERT_FONCE)),
        font=dict(size=13, color="#16332A"), margin=dict(l=10, r=30, t=70, b=55),
    )
    return fig


# barres horizontales triées, avec la valeur écrite au bout de chaque barre
def barres(d, colonne, titre, titre_x, decimales=1, unite=""):
    d = d.sort_values(colonne)
    fig = go.Figure(go.Bar(x=d[colonne], y=d["nom"], orientation="h", marker_color=VERT,
                           text=[fr(v, decimales) + unite for v in d[colonne]], textposition="outside",
                           cliponaxis=False, constraintext="none", hovertemplate="%{y} : %{text}<extra></extra>"))
    titre_vert(fig, titre, max(440, 190 + 30 * len(d)))
    fig.update_xaxes(title=titre_x, range=[0, d[colonne].max() * 1.2], tickformat=",.0f", nticks=6, automargin=True)
    fig.update_yaxes(title="Pays", automargin=True)
    return fig


# courbes des émissions, avec le nom et la dernière valeur au bout de chaque courbe
def courbes(h, noms, titre, log=False):
    fig = go.Figure()
    for nom in noms:
        serie = h[h["nom"] == nom]
        fig.add_trace(go.Scatter(x=serie["year"], y=serie["co2"], mode="lines",
                                 line=dict(color=couleur(serie["country"].iloc[0]), width=3),
                                 hovertemplate=f"{nom}, %{{x}} : " + "%{y:,.0f} Mt<extra></extra>"))
    titre_vert(fig, titre, 500)
    fin = h[h["year"] == h["year"].max()]
    valeurs = [math.log10(v) if log else v for v in fin["co2"]]
    if log:
        bas, haut = math.floor(math.log10(h["co2"].min())), math.log10(h["co2"].max()) + 0.15
        reperes = [10 ** k for k in range(bas, 5)]
        fig.update_yaxes(type="log", range=[bas, haut], tickvals=reperes, ticktext=[fr(v, 0) for v in reperes])
    else:
        bas, haut = 0, h["co2"].max() * 1.08
        fig.update_yaxes(range=[bas, haut], tickformat=",.0f")
    for (_, r), y in zip(fin.iterrows(), etaler(valeurs, (haut - bas) * 0.05, bas)):
        fig.add_annotation(x=r["year"], y=y, text=f"{r['nom']} {fr(r['co2'], 0)}", showarrow=False,
                           xanchor="left", xshift=6, font=dict(color=couleur(r["country"])))
    fig.update_layout(showlegend=False, margin=dict(r=150))
    fig.update_xaxes(title="Année", range=[ANNEE_MIN, annee + 0.3])
    fig.update_yaxes(title="Millions de tonnes de CO₂ (Mt)", automargin=True)
    return fig


# barre latérale : l'année, seul filtre commun à tous les onglets
st.sidebar.header("Réglages")
annee = st.sidebar.selectbox("Année", list(range(ANNEE_MAX, 1999, -1)))

an = pays[pays["year"] == annee]
m = monde.loc[annee]
p1, p2 = an.nlargest(2, "co2").iloc[0], an.nlargest(2, "co2").iloc[1]
cum1 = an.nlargest(1, "share_global_cumulative_co2").iloc[0]


def filtre_nombre(choix, defaut, cle):
    return st.selectbox("Nombre de pays affichés", choix, index=choix.index(defaut), key=cle)


def filtre_seuil(cle):
    return st.selectbox("Population minimale du classement par habitant", [100_000, 1_000_000, 5_000_000], index=1,
                        format_func=lambda v: f"{fr(v, 0)} habitants", key=cle)


# bannière et onglets
st.markdown(f'<img src="data:image/svg+xml;base64,{banniere()}" '
            f'style="width:100%">', unsafe_allow_html=True)

o1, o2, o3, o4, o5, o6 = st.tabs([
    "Introduction",
    "Indicateur : total ou par habitant",
    "Période : année ou cumul",
    "Échelle : linéaire ou log",
    "Tableau de bord",
    "Conclusion",
])

# onglet introduction
with o1:
    trois = an.nlargest(3, "co2")
    st.header(f"{fr(m['co2'] / 1000)} milliards de tonnes de CO₂ émises en {annee}")
    st.markdown(
        f"C'est la quantité de CO₂ rejetée en un an par la combustion du charbon, du pétrole et du gaz et par "
        f"l'industrie, soit {signe(m['indice_1990'] - 100)} par rapport à 1990. Pour la réduire, les pays doivent "
        "se partager l'effort. Encore faut-il savoir lesquels émettent le plus."
    )
    blocs([
        ("Émissions mondiales", f"{fr(m['co2'] / 1000)} Gt", f"{signe(m['indice_1990'] - 100)} depuis 1990"),
        ("Moyenne par habitant", f"{fr(m['co2_per_capita'])} t", "de CO₂ par personne et par an"),
        ("Part des 3 premiers émetteurs", f"{fr(trois['share_global_co2'].sum(), 0)} %",
         ", ".join(trois["nom"])),
        ("Part de leur population", f"{fr(trois['part_pop'].sum(), 0)} %", "de la population mondiale"),
    ])
    st.markdown(
        f"{maj(le(trois.iloc[0]['nom']))}, {le(trois.iloc[1]['nom'])} et {le(trois.iloc[2]['nom'])} émettent "
        f"{fr(trois['share_global_co2'].sum(), 0)} % du CO₂ mondial, mais ils réunissent aussi "
        f"{fr(trois['part_pop'].sum(), 0)} % des habitants de la planète. Faut-il regarder le total d'un pays, ou "
        "le rapporter à sa population ? Selon la façon de compter, le pays désigné comme premier responsable change."
    )

    st.subheader("Présentation de l'application")
    st.markdown(
        "Cette application compare les émissions de CO₂ des pays du monde selon plusieurs façons de les mesurer et "
        "de les représenter. Elle est pensée pour un négociateur climat, qui doit savoir ce que chaque chiffre "
        "montre et ce qu'il cache avant de proposer une répartition des efforts entre pays. L'année étudiée se "
        "choisit dans le menu de gauche."
    )

    st.subheader("Problématique")
    st.markdown(
        "**Quels pays contribuent le plus aux émissions de CO₂, et comment notre interprétation change-t-elle "
        "selon les indicateurs et les représentations graphiques utilisés ?**"
    )

    st.subheader("Plan")
    st.markdown(
        "Les trois onglets suivants testent chacun un choix sur les mêmes données. **Indicateur** compare le total "
        "d'un pays et ses émissions par habitant. **Période** compare les émissions d'une seule année et tout le "
        "CO₂ émis depuis 1750. **Échelle** compare deux façons de graduer un même graphique. Dans chacun, deux "
        "graphiques côte à côte montrent l'effet du choix, puis un graphique amélioré réunit les deux lectures."
    )
    st.markdown(
        "Le **Tableau de bord** rassemble ensuite tous les indicateurs pour les plus gros émetteurs."
    )

    st.subheader("Source des données")
    st.markdown(
        "Les données viennent d'[Our World in Data](https://github.com/owid/co2-data), qui reprend les chiffres du "
        "Global Carbon Project, la référence scientifique sur les émissions de CO₂. Le fichier couvre 259 pays et "
        "régions de 1750 à 2025 (56 269 lignes, 79 colonnes). Il compte le CO₂ issu des énergies fossiles et de "
        "l'industrie, mais pas celui de la déforestation."
    )

# onglet indicateur : total ou par habitant
with o2:
    st.header("Total ou par habitant : le choix de l'indicateur")
    f1, f2 = st.columns(2, gap="large")
    with f1:
        nb = filtre_nombre(list(range(5, 16)), 10, "nb_volume")
    with f2:
        seuil = filtre_seuil("seuil_volume")
    top = an.nlargest(nb, "co2")
    top_hab = an[an["population"] >= seuil].nlargest(nb, "co2_per_capita")
    q1 = top_hab.iloc[0]
    n1, h1 = p1["nom"], q1["nom"]
    g, d = st.columns(2, gap="large")

    with g:
        afficher(barres(top, "co2", f"Émissions totales de CO₂ des {nb} premiers pays, {annee}", "Millions de tonnes de CO₂ (Mt)",
                        decimales=0), "co2_onglet2_total")
        lecture("Interprétation",
                f"{maj(le(n1))} {accord(n1, 'émet', 'émettent')} {fr(p1['co2'], 0)} millions de tonnes, soit "
                f"{fr(p1['co2'] / p2['co2'])} fois le volume {de(p2['nom'])}. Ce graphique désigne {le(n1)} comme "
                f"principal responsable, sans tenir compte du nombre d'habitants.")

    with d:
        afficher(barres(top_hab, "co2_per_capita", f"Émissions de CO₂ par habitant des {nb} premiers pays, {annee}",
                        "Tonnes de CO₂ par habitant"), "co2_onglet2_par_habitant")
        lecture("Interprétation",
                f"{maj(le(h1))} {accord(h1, 'arrive', 'arrivent')} en tête avec {fr(q1['co2_per_capita'])} tonnes par "
                f"habitant, soit {fr(q1['co2_per_capita'] / m['co2_per_capita'])} fois la moyenne mondiale. Pourtant, "
                f"{le(h1)} ne {accord(h1, 'représente', 'représentent')} que {fr(q1['share_global_co2'])} % des "
                f"émissions mondiales.")

    st.subheader("Graphique amélioré")
    t = top.sort_values("co2", ascending=False)
    valeurs = t["part_pop"].tolist() + t["share_global_co2"].tolist()
    bas, haut = min(valeurs) / 2.6, max(valeurs) * 1.7
    lb, lh = math.log10(bas), math.log10(haut)
    hauteur_fig, marges = 660, dict(l=80, r=30, t=80, b=70)
    larg_px, haut_px = 980 - marges["l"] - marges["r"], hauteur_fig - marges["t"] - marges["b"]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=[bas, bas, haut], y=[bas, haut, haut], fill="toself", mode="none",
                             fillcolor="#E6F2EA", hoverinfo="skip"))
    fig.add_trace(go.Scatter(x=[bas, haut], y=[bas, haut], mode="lines", hoverinfo="skip",
                             line=dict(color="#333", dash="dash", width=2)))
    fig.add_trace(go.Scatter(
        x=t["part_pop"], y=t["share_global_co2"], mode="markers",
        marker=dict(size=13, color=[couleur(c) for c in t["country"]], line=dict(color="white", width=1)),
        text=[f"{r['nom']} : {fr(r['share_global_co2'])} % des émissions, {fr(r['part_pop'])} % de la population, "
              f"indice {fr(r['indice_suremission'])}" for _, r in t.iterrows()],
        hovertemplate="%{text}<extra></extra>"))
    fig.add_annotation(x=lb, y=lh, xshift=10, yshift=-8, xanchor="left", yanchor="top", showarrow=False, align="left",
                       text="<b>Au-dessus de la diagonale</b><br>le pays émet plus que sa part de la population",
                       font=dict(size=13, color=VERT_FONCE))
    fig.add_annotation(x=lh, y=lb, xshift=-10, yshift=8, xanchor="right", yanchor="bottom", showarrow=False,
                       align="right", text="<b>Sous la diagonale</b><br>le pays émet moins que sa part de la population",
                       font=dict(size=13, color="#5F6F68"))

    def en_pixels(v, taille):
        return (math.log10(v) - lb) / (lh - lb) * taille

    points = [(en_pixels(r["part_pop"], larg_px), en_pixels(r["share_global_co2"], haut_px),
               f"{r['nom']} × {fr(r['indice_suremission'])}") for _, r in t.iterrows()]
    zones = [(0, haut_px - 48, 360, haut_px), (larg_px - 360, 0, larg_px, 48)]
    for (_, r), (x, y, texte), (dx, dy, ax, ay, fleche) in zip(t.iterrows(), points,
                                                               placer_etiquettes(points, zones, larg_px, haut_px)):
        position = dict(showarrow=True, ax=dx, ay=-dy, arrowhead=0, arrowwidth=1, standoff=7,
                        arrowcolor=couleur(r["country"])) if fleche else \
            dict(showarrow=False, xshift=dx, yshift=dy, xanchor=ax, yanchor=ay)
        fig.add_annotation(x=math.log10(r["part_pop"]), y=math.log10(r["share_global_co2"]), text=texte,
                           font=dict(size=13, color=couleur(r["country"])), **position)
    n_sur = int((top["indice_suremission"] > 1).sum())
    mise_en_forme(fig, f"Part des émissions mondiales de CO₂ et part de la population mondiale des {nb} plus "
                       f"gros émetteurs, {annee}", hauteur=hauteur_fig)
    fig.update_layout(margin=marges)
    graduations = [v for v in [0.05, 0.1, 0.2, 0.5, 1, 2, 5, 10, 20, 50, 100] if bas <= v <= haut]
    for axe in (fig.update_xaxes, fig.update_yaxes):
        axe(type="log", range=[lb, lh], tickvals=graduations, ticktext=[fr(v, 0) if v >= 1 else fr(v, 2).rstrip("0")
                                                                         for v in graduations], showgrid=False)
    fig.update_xaxes(title="Part de la population mondiale (%)")
    fig.update_yaxes(title="Part des émissions mondiales de CO₂ (%)")
    afficher(fig, "co2_onglet2_ameliore")
    lecture("Lecture du graphique",
            "Chaque point est un pays, placé selon sa part de la population mondiale (axe horizontal) et sa part "
            "des émissions mondiales (axe vertical). Au-dessus de la diagonale, le pays émet plus que son poids "
            "démographique. Le nombre après le nom est l'indice de surémission. Les axes sont logarithmiques : "
            "l'écart à la diagonale se lit de la même façon pour les petits et les grands pays.")
    i_haut = top.loc[top["indice_suremission"].idxmax()]
    i_bas = top.loc[top["indice_suremission"].idxmin()]
    lecture("Interprétation",
            f"{n_sur} des {nb} plus gros émetteurs de {annee} sont au-dessus de la diagonale. L'indice va de "
            f"{fr(i_bas['indice_suremission'])} pour {le(i_bas['nom'])} à {fr(i_haut['indice_suremission'])} pour "
            f"{le(i_haut['nom'])}. Le total seul accuse les pays très peuplés, la moyenne par habitant seule accuse "
            "les petits pays : ce graphique croise les deux.")
    au_dessus = top[top["indice_suremission"] > 1]
    fort = au_dessus.loc[au_dessus["share_global_co2"].idxmax()] if len(au_dessus) else top.iloc[0]
    faible = top.loc[top["indice_suremission"].idxmin()]
    argument(f"Avec {fr(fort['share_global_co2'])} % des émissions mondiales pour {fr(fort['part_pop'])} % de la "
             f"population, {le(fort['nom'])} {accord(fort['nom'], 'émet', 'émettent')} {fr(fort['indice_suremission'])} "
             f"fois {accord(fort['nom'], 'sa', 'leur')} part : la taille du pays ne justifie pas un effort plus "
             f"faible. À l'inverse, {le(faible['nom'])} {accord(faible['nom'], 'émet', 'émettent')} "
             f"{fr(faible['indice_suremission'])} fois {accord(faible['nom'], 'sa', 'leur')} part : demander "
             f"{a(faible['nom'])} le même effort qu'aux pays au-dessus de la diagonale serait injuste.")

# onglet période : une année ou depuis 1750
with o3:
    st.header("Une année ou depuis 1750 : le choix de la période")
    nb = filtre_nombre([5, 6, 7, 8], 6, "nb_poids")
    top = an.nlargest(nb, "co2")
    top_cumul = an.nlargest(nb, "share_global_cumulative_co2")
    c1, c2 = top_cumul.iloc[0], top_cumul.iloc[1]
    g, d = st.columns(2, gap="large")

    with g:
        # reste du monde = total mondial moins les pays affichés (avec les transports internationaux)
        part_reste = 100 - top["share_global_co2"].sum()
        noms_parts, parts = list(top["nom"]) + ["Reste du monde"], list(top["share_global_co2"]) + [part_reste]
        fig = go.Figure(go.Pie(
            labels=noms_parts, values=parts, sort=False, direction="clockwise", textposition="outside",
            text=[f"{n} {fr(v)} %" for n, v in zip(noms_parts, parts)], textinfo="text", automargin=True,
            marker=dict(colors=[couleur(p) for p in top["country"]] + ["#D9D9D9"], line=dict(color="white", width=2)),
            hovertemplate="%{text}<extra></extra>"))
        titre_vert(fig, f"Part des émissions mondiales de CO₂ en {annee}<br>{nb} premiers pays et reste du monde", max(440, 190 + 30 * nb))
        fig.update_layout(showlegend=False)
        afficher(fig, "co2_onglet3_annee")
        lecture("Interprétation",
                f"{maj(le(n1))} {accord(n1, 'représente', 'représentent')} {fr(p1['share_global_co2'], 0)} % des "
                f"émissions de {annee}. Ce graphique invite à {accord(n1, 'lui', 'leur')} demander l'essentiel de "
                f"l'effort, alors qu'il ne couvre qu'une seule année.")

    with d:
        afficher(barres(top_cumul, "share_global_cumulative_co2", f"Part du CO₂ mondial émis de 1750 à {annee}<br>{nb} premiers pays",
                        "Part du total mondial (%)", unite=" %"), "co2_onglet3_cumul")
        lecture("Interprétation",
                f"Depuis 1750, {le(c1['nom'])} {accord(c1['nom'], 'a', 'ont')} émis "
                f"{fr(c1['share_global_cumulative_co2'], 0)} % du CO₂ mondial, devant {le(c2['nom'])} "
                f"({fr(c2['share_global_cumulative_co2'], 0)} %). Ce graphique ne dit pas si ces émissions sont "
                f"anciennes ou récentes.")

    st.subheader("Graphique amélioré")
    choix = set(top["country"]) | set(top_cumul["country"])
    s = an[an["country"].isin(choix)]
    colonnes = ["share_global_co2", "share_global_cumulative_co2"]
    axes_x = [f"Émissions de {annee}", f"Cumul 1750–{annee}"]
    fig = go.Figure()
    for _, r in s.iterrows():
        fig.add_trace(go.Scatter(x=axes_x, y=[r[c] for c in colonnes], mode="lines+markers",
                                 line=dict(color=couleur(r["country"]), width=4), marker=dict(size=10),
                                 hovertemplate=f"{r['nom']} : " + "%{y:.1f} %<extra></extra>"))
    ecart = s[colonnes].to_numpy().max() * 0.045
    for cote, colonne, ancre, decalage in [(0, colonnes[0], "right", -12), (1, colonnes[1], "left", 12)]:
        for (_, r), y in zip(s.iterrows(), etaler(s[colonne].tolist(), ecart)):
            fig.add_annotation(x=axes_x[cote], y=y, text=f"{r['nom']} {fr(r[colonne])} %", showarrow=False,
                               xanchor=ancre, xshift=decalage, font=dict(color=couleur(r["country"])))
    tete = s.loc[s["share_global_cumulative_co2"].idxmax()]
    mise_en_forme(fig, f"Part des émissions mondiales de CO₂ en {annee} et depuis 1750, plus gros émetteurs",
                  hauteur=600)
    fig.update_layout(margin=dict(l=60, r=60))
    fig.update_xaxes(title="Période", range=[-0.5, 1.5])
    fig.update_yaxes(title="Part du total mondial (%)", rangemode="tozero")
    afficher(fig, "co2_onglet3_ameliore")
    lourd = s.loc[s["cumul_par_hab"].idxmax()]
    leger = s.loc[s["cumul_par_hab"].idxmin()]
    lecture("Lecture du graphique",
            "Chaque ligne relie, pour un pays, sa part des émissions de l'année (à gauche) et sa part de tout le "
            "CO₂ émis depuis 1750 (à droite). Si la ligne monte, le pays pèse plus lourd dans l'histoire que dans "
            "les émissions de l'année.")
    lecture("Interprétation",
            f"{maj(le(tete['nom']))} {accord(tete['nom'], 'représente', 'représentent')} "
            f"{fr(tete['share_global_co2'], 0)} % des émissions de {annee} mais "
            f"{fr(tete['share_global_cumulative_co2'], 0)} % de tout le CO₂ émis depuis 1750. Le CO₂ reste des "
            f"siècles dans l'atmosphère, donc le réchauffement dépend du cumul. Rapporté à la population actuelle, "
            f"il va de {fr(leger['cumul_par_hab'], 0)} t par habitant ({leger['nom']}) à "
            f"{fr(lourd['cumul_par_hab'], 0)} t par habitant ({lourd['nom']}).")
    ecart_recent = s["share_global_co2"] - s["share_global_cumulative_co2"]
    recent = s.loc[ecart_recent.idxmax()]
    texte = (f"{maj(le(tete['nom']))} {accord(tete['nom'], 'pèse', 'pèsent')} {fr(tete['share_global_co2'])} % des "
             f"émissions de {annee} mais {fr(tete['share_global_cumulative_co2'])} % de tout le CO₂ émis depuis 1750 : "
             f"cette dette historique justifie de demander {a(tete['nom'])} une plus grande part du financement de la "
             f"transition des pays du Sud.")
    if recent["country"] != tete["country"] and ecart_recent.max() > 0:
        texte += (f" À l'inverse, {le(recent['nom'])} {accord(recent['nom'], 'peut', 'peuvent')} répondre que "
                  f"{accord(recent['nom'], 'son', 'leur')} poids historique ({fr(recent['share_global_cumulative_co2'])} %) "
                  f"est inférieur à {accord(recent['nom'], 'son', 'leur')} poids actuel ({fr(recent['share_global_co2'])} %).")
    argument(texte)

# onglet échelle : linéaire ou logarithmique
with o4:
    st.header("Linéaire ou logarithmique : le choix de l'échelle")
    nb = filtre_nombre([4, 5, 6, 7, 8], 6, "nb_evolution")
    noms = list(an.nlargest(nb, "co2")["nom"])
    h = pays[pays["nom"].isin(noms) & (pays["year"] <= annee)].sort_values("year")
    fin_h = h[h["year"] == annee]
    grand, petit = fin_h.loc[fin_h["co2"].idxmax()], fin_h.loc[fin_h["co2"].idxmin()]
    rapport = grand["co2"] / petit["co2"]
    g, d = st.columns(2, gap="large")
    with g:
        afficher(courbes(h, noms, f"Émissions de CO₂ des {nb} premiers pays, 1990-{annee}<br>Échelle linéaire"), "co2_onglet4_lineaire")
        lecture("Interprétation",
                f"Les volumes se comparent bien : en {annee}, les émissions {de(grand['nom'])} valent {fr(rapport)} "
                f"fois celles {de(petit['nom'])}. En revanche, les pays du bas paraissent immobiles, même quand "
                f"leurs émissions changent beaucoup.")
    with d:
        afficher(courbes(h, noms, f"Émissions de CO₂ des {nb} premiers pays, 1990-{annee}<br>Échelle logarithmique", log=True), "co2_onglet4_log")
        lecture("Interprétation",
                f"Les rythmes se comparent bien : deux courbes parallèles progressent à la même vitesse. En "
                f"revanche, l'écart de {fr(rapport)} fois entre {le(grand['nom'])} et {le(petit['nom'])} paraît faible, "
                f"et un lecteur pressé croit que les volumes sont proches.")

    st.subheader("Graphique amélioré")
    h100 = h.dropna(subset=["indice_1990"])
    fig = go.Figure()
    fig.add_shape(type="line", x0=0, x1=1, xref="paper", y0=100, y1=100, line=dict(dash="dash", color="#333", width=2))
    fig.add_annotation(x=0.01, xref="paper", y=100, text="Niveau de 1990 (100)", showarrow=False,
                       xanchor="left", yanchor="top", yshift=-4, font=dict(color="#555"),
                       bgcolor="white")
    derniers = h100[h100["year"] == h100["year"].max()]
    for nom in noms:
        serie = h100[h100["nom"] == nom]
        if serie.empty:
            continue
        fig.add_trace(go.Scatter(x=serie["year"], y=serie["indice_1990"], mode="lines",
                                 line=dict(color=couleur(serie["country"].iloc[0]), width=3),
                                 hovertemplate=f"{nom} : " + "%{y:.0f} (base 100 en 1990)<extra></extra>"))
    if not derniers.empty:
        ecart = max(derniers["indice_1990"].max() - min(derniers["indice_1990"].min(), 100), 1) * 0.05
        for (_, r), y in zip(derniers.iterrows(), etaler(derniers["indice_1990"].tolist(), ecart)):
            fig.add_annotation(x=r["year"], y=y, text=f"{r['nom']} {signe(r['variation_1990'])}",
                               showarrow=False, xanchor="left", xshift=8,
                               font=dict(color=couleur(r["country"])))
        hausse = derniers.loc[derniers["indice_1990"].idxmax()]
        baisse = derniers.loc[derniers["indice_1990"].idxmin()]
        resultat = (f"Depuis 1990, les émissions sont multipliées par {fr(hausse['indice_1990'] / 100)} pour "
                    f"{le(hausse['nom'])} et varient de {signe(baisse['variation_1990'])} pour {le(baisse['nom'])}. ")
    else:
        resultat = ""
    mise_en_forme(fig, f"Évolution des émissions de CO₂ des {nb} plus gros émetteurs, base 100 en 1990, "
                       f"1990-{annee}", hauteur=540)
    fig.update_layout(margin=dict(r=200))
    fig.update_yaxes(title="Indice des émissions (1990 = 100)", rangemode="tozero")
    fig.update_xaxes(title="Année", range=[ANNEE_MIN, max(annee, ANNEE_MIN + 1) + 0.5])
    afficher(fig, "co2_onglet4_ameliore")
    lecture("Lecture du graphique",
            "Tous les pays partent de 100 en 1990, année de référence du protocole de Kyoto. À 200, les émissions "
            "ont doublé ; à 50, elles ont été divisées par deux. Sous la ligne pointillée, le pays a réduit ses "
            "émissions, au-dessus il les a augmentées, quelle que soit sa taille.")
    lecture("Interprétation", f"{resultat}Le monde entier est à {fr(m['indice_1990'], 0)} en {annee}, soit "
                              f"{signe(m['indice_1990'] - 100)} depuis 1990.")
    if not derniers.empty:
        verbe = "a réduit" if baisse["variation_1990"] < 0 else "n'a augmenté"
        mesure = f"de {fr(abs(baisse['variation_1990']), 0)} %" if baisse["variation_1990"] < 0 else \
            f"que de {fr(baisse['variation_1990'], 0)} %"
        if le(baisse["nom"]).startswith("les "):
            verbe = verbe.replace("a ", "ont ")
        argument(f"Depuis 1990, {le(baisse['nom'])} {verbe} {accord(baisse['nom'], 'ses', 'leurs')} émissions {mesure}, "
                 f"pendant que celles {de(hausse['nom'])} ont augmenté de {fr(hausse['variation_1990'], 0)} %. Un pays qui "
                 "a déjà réduit peut demander que l'effort porte d'abord sur ceux qui augmentent. Un pays en forte hausse "
                 "répondra avec ses émissions par habitant ou son faible poids historique.")

# onglet tableau de bord
with o5:
    st.header(f"Les plus gros émetteurs de {annee} selon chaque indicateur")
    f1, f2 = st.columns(2, gap="large")
    with f1:
        nb = filtre_nombre(list(range(5, 16)), 10, "nb_tableau")
    with f2:
        seuil = filtre_seuil("seuil_tableau")
    top = an.nlargest(nb, "co2")
    filtre_pop = an[an["population"] >= seuil]
    hab1 = filtre_pop.nlargest(1, "co2_per_capita").iloc[0]
    blocs([
        ("1er émetteur (total)", p1["nom"], f"{fr(p1['share_global_co2'])} % des émissions mondiales"),
        ("1er émetteur par habitant", hab1["nom"],
         f"{fr(hab1['co2_per_capita'])} t par habitant (moyenne : {fr(m['co2_per_capita'])} t)"),
        ("1er responsable historique", cum1["nom"], f"{fr(cum1['share_global_cumulative_co2'])} % du CO₂ émis depuis 1750"),
        (f"Poids des {nb} premiers", f"{fr(top['share_global_co2'].sum(), 0)} %", "des émissions mondiales"),
    ])

    annee_conso = min(annee, ANNEE_CONSO)
    conso = pays[pays["year"] == annee_conso].set_index("country")["trade_co2_share"].dropna()
    st.subheader("Classement selon chaque indicateur")
    st.markdown(
        f"Ce tableau reprend les {nb} pays qui émettent le plus en {annee} et donne leur place selon chaque "
        "façon de compter. Un rang de 1 signifie que le pays est le premier sur cet indicateur. Le rang par "
        f"habitant ne retient que les pays de plus de {fr(seuil, 0)} habitants. La surémission compare la part "
        "des émissions du pays à sa part de la population mondiale : au-dessus de 1, il émet plus que son poids. "
        "La dernière colonne compare le CO₂ des produits que le pays consomme au CO₂ qu'il produit sur son sol "
        f"(données {annee_conso}) : un chiffre positif signifie qu'il importe une partie de ses émissions."
    )
    rangs_hab = dict(zip(filtre_pop["country"], filtre_pop["co2_per_capita"].rank(ascending=False, method="min")))
    rangs_cumul = dict(zip(an["country"], an["share_global_cumulative_co2"].rank(ascending=False, method="min")))
    max_an, max_cumul = top["share_global_co2"].max(), top["share_global_cumulative_co2"].max()
    tableau([
        [f"<span style='white-space:nowrap'>{r['nom']}</span>", rang, jauge(r["share_global_co2"], max_an),
         f"{rangs_hab[r['country']]:.0f}" if r["country"] in rangs_hab else "non classé",
         fr(r["co2_per_capita"]), fr(r["indice_suremission"]), f"{rangs_cumul[r['country']]:.0f}",
         jauge(r["share_global_cumulative_co2"], max_cumul), fr(r["cumul_par_hab"], 0), signe(r["variation_1990"]),
         signe(conso[r["country"]]) if r["country"] in conso else "non connu"]
        for rang, (_, r) in enumerate(top.iterrows(), start=1)
    ], ["Pays", "Rang total", "Part des émissions", "Rang / hab.", "t / hab.", "Surémission",
        "Rang cumul", "Part depuis 1750", "Cumul t / hab.", "Depuis 1990", "Conso. / prod."],
        nombres=range(1, 11), classe="grille large")
    conso_top = conso[conso.index.isin(top["country"])]
    texte = (f"Aucun pays n'est premier dans toutes les colonnes. {maj(le(p1['nom']))} "
             f"{accord(p1['nom'], 'est', 'sont')} premier en volume")
    if p1["country"] in rangs_hab:
        texte += f" mais seulement {rangs_hab[p1['country']]:.0f}e par habitant"
    texte += (f", alors que {le(cum1['nom'])} {accord(cum1['nom'], 'arrive', 'arrivent')} premier pour le CO₂ émis "
              f"depuis 1750.")
    if len(conso_top):
        imp = top.set_index("country").loc[conso_top.idxmax()]
        texte += (f" Parmi ces pays, {le(imp['nom'])} {accord(imp['nom'], 'consomme', 'consomment')} le plus de CO₂ "
                  f"produit ailleurs ({signe(conso_top.max())}).")
    texte += " Le classement d'un pays dépend donc de la colonne regardée."
    lecture("Interprétation", texte)

# onglet conclusion
with o6:
    top = an.nlargest(10, "co2")
    hab1 = an[an["population"] >= 1_000_000].nlargest(1, "co2_per_capita").iloc[0]
    sur1 = top.nlargest(1, "indice_suremission").iloc[0]
    bas_1990 = top.loc[top["variation_1990"].idxmin()]
    annee_conso = min(annee, ANNEE_CONSO)
    conso = pays[(pays["year"] == annee_conso) & pays["country"].isin(top["country"])].dropna(subset=["trade_co2_share"])
    importateur = conso.loc[conso["trade_co2_share"].idxmax()]
    six = an.nlargest(6, "co2")
    rapport_six = six["co2"].iloc[0] / six["co2"].iloc[-1]
    toujours = [n for n in an.nlargest(3, "co2")["nom"] if n in set(an.nlargest(3, "share_global_cumulative_co2")["nom"])]

    st.header("Quels pays contribuent le plus ?")
    texte = (f"Aucun pays n'arrive en tête partout. En {annee}, {le(p1['nom'])} {accord(p1['nom'], 'émet', 'émettent')} "
             f"le plus ({fr(p1['share_global_co2'])} % du total mondial), {le(cum1['nom'])} "
             f"{accord(cum1['nom'], 'a', 'ont')} le plus émis depuis 1750 ({fr(cum1['share_global_cumulative_co2'])} %) "
             f"et {le(hab1['nom'])} {accord(hab1['nom'], 'émet', 'émettent')} le plus par habitant "
             f"({fr(hab1['co2_per_capita'])} t, pour une moyenne mondiale de {fr(m['co2_per_capita'])} t).")
    if len(toujours) >= 2:
        texte += (f" {maj(le(toujours[0]))} et {le(toujours[1])} sont dans les trois premiers à la fois pour les "
                  "émissions de l'année et pour le cumul depuis 1750 : ce sont les plus gros contributeurs, mais "
                  "leur responsabilité ne se mesure pas de la même façon.")
    st.markdown(texte)
    tableau([
        ["Qui émet le plus aujourd'hui ?", "Émissions totales", p1["nom"]],
        ["Qui émet le plus par personne ?", "Émissions par habitant (avec seuil de population)", hab1["nom"]],
        ["Qui émet plus que son poids ?", "Indice de surémission", f"{sur1['nom']} (parmi les 10 premiers)"],
        ["Qui est responsable du réchauffement ?", "Part du cumul depuis 1750", cum1["nom"]],
        ["Qui a fait des efforts ?", "Indice base 100 en 1990", f"{bas_1990['nom']} (plus forte baisse)"],
        ["Qui consomme plus qu'il ne produit ?", "Écart consommation / production",
         f"{importateur['nom']} ({signe(importateur['trade_co2_share'])} en {annee_conso})"],
    ], ["Question", "Indicateur", f"Qui ressort en tête ({annee})"])

    st.header("Comment l'interprétation change selon l'indicateur et le graphique")
    tableau([
        ["Indicateur : total ou par habitant", f"Le premier pays passe de {le(p1['nom'])} à {le(hab1['nom'])}",
         "Le total accuse les pays très peuplés, la moyenne par habitant les petits pays producteurs de pétrole"],
        ["Période : une année ou depuis 1750", f"Le premier pays passe de {le(p1['nom'])} à {le(cum1['nom'])}",
         "Une seule année efface la responsabilité historique des pays industrialisés tôt"],
        ["Échelle : linéaire ou logarithmique", "Les volumes ou les rythmes deviennent lisibles, jamais les deux",
         f"En logarithmique, un écart de {fr(rapport_six)} fois entre le 1er et le 6e émetteur paraît faible"],
        ["Graphique : camembert ou barres", "Les parts se lisent en angles ou en longueurs",
         "Deux parts proches paraissent égales sur un camembert"],
    ], ["Choix", "Ce qui change dans la lecture", "Risque de mauvaise interprétation"])
    st.markdown(
        "Le classement des pays dépend donc autant du choix de l'indicateur que des données. Un graphique honnête "
        "annonce dans son titre ce qu'il mesure, et ne laisse pas croire qu'il répond aux autres questions."
    )
    st.markdown(
        "Pour le négociateur, aucun indicateur ne suffit seul. Une répartition des efforts défendable combine le "
        "total (l'impact actuel), les émissions par habitant (l'équité), le cumul depuis 1750 (la responsabilité) "
        "et l'évolution depuis 1990 (les efforts déjà faits)."
    )

    st.header("Limites et risques de mauvaise interprétation")
    part_non_attribuee = (1 - an["co2"].sum() / m["co2"]) * 100
    tableau([
        ["Seul le CO₂ fossile et industriel est compté", "Le méthane, le protoxyde d'azote et la déforestation sont absents"],
        ["Les émissions sont comptées là où elles sont produites",
         f"Un pays qui importe paraît plus sobre ({importateur['nom']} : {signe(importateur['trade_co2_share'])} "
         f"en {annee_conso})"],
        [f"{fr(part_non_attribuee)} % des émissions ne sont attribuées à aucun pays",
         "L'aviation et le transport maritime internationaux manquent"],
        ["Le classement par habitant dépend du seuil de population", "Le premier pays peut changer avec le filtre"],
        ["La moyenne par habitant est nationale", "Les inégalités à l'intérieur d'un pays sont cachées"],
        ["Les données anciennes sont reconstruites", "L'URSS est répartie entre les pays actuels"],
        ["Le fichier ne donne pas de marge d'erreur", "Un petit écart entre deux pays ne permet pas de les classer avec certitude"],
    ], ["Limite", "Conséquence"])


# pied de page
st.markdown("""
<div class="pied">
  <b>Le projet</b><br>
  Pensé et développé par Princia RASOLOFOMANANA<br>
  Réalisé avec Python, Streamlit et Plotly
</div>
""", unsafe_allow_html=True)
