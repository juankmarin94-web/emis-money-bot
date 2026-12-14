#!/usr/bin/env python3
"""Genera LISTA_MERCADO.md sumando los ingredientes de la semana.

Suma los gramos de cada receta del menú semanal (data/recipes.json), resta lo
que ya hay en casa (data/pantry.json) y convierte el resto a unidades de
compra. La lista no se estima: se calcula.

Uso:  python3 mercado.py
"""
import json, os
from collections import defaultdict

# El yogurt casero no se compra: se hace. Estos son los insumos por kg colado.
YOGURT = {"Leche descremada": 1670, "Leche en polvo descremada": 125}

SECCIONES = [
 ("Lácteos y proteína", ["Yogur griego Farmers Union", "Tofu frito en bolsa (puffs)",
   "Tofu de huevo en rollo", "Cottage alto en proteína", "Leche descremada",
   "Leche en polvo descremada", "Proteína en polvo", "Huevo entero", "Clara de huevo",
   "Tofu firme", "Tempeh", "Carne vegetal molida", "Queso cheddar light",
   "Parmesano", "Ricotta light", "Mozzarella light", "Crema light", "YoPRO"]),
 ("Verdura", ["Espinaca", "Champiñones", "Brócoli", "Calabacín", "Tomate", "Zanahoria",
   "Habichuela", "Coliflor", "Pimentón", "Cebolla", "Cebolla larga", "Apio", "Pepino",
   "Papa", "Camote", "Maíz tierno", "Limón", "Aguacate"]),
 ("Fruta", ["Banana", "Manzana", "Mango", "Naranja", "Plátano maduro", "Sandía"]),
 ("Congelados", ["Berries congelados", "Edamame congelado", "Espinaca congelada",
   "Cebolla y pimentón congelados", "Brócoli congelado",
   "Quorn trozos tipo pollo", "Schnitzel Plantein"]),
 ("Legumbres y granos", ["Arroz precocido en bolsa", "Wrap Mission wholegrain",
   "Lentejas rojas secas", "Lentejas cafés secas",
   "Frijol rojo seco", "Frijoles negros secos", "Frijol rojo de lata",
   "Frijoles negros de lata", "Garbanzos de lata", "Lentejas de lata",
   "Arroz basmati crudo", "Arroz arborio crudo", "Arroz jazmín crudo",
   "Pasta cruda", "Avena en hojuelas", "Granola", "Pan integral", "Tostada integral",
   "Weet-Bix", "Harina PAN", "Arepa casera (Harina PAN)", "Arepa Sary con queso",
   "Tortilla de maíz"]),
 ("Despensa", ["Aceite en espray (1 s)", "Salsa de pizza Leggo's",
   "Mantequilla de maní", "Almendras", "Marañones", "Aceite de oliva",
   "Pasta de tomate", "Pasta de curry rojo", "Leche de coco light", "Salsa de soya",
   "Passata de tomate", "Dolmio", "Salsa mild", "Hummus", "Chocolate 85%",
   "Semillas de chía", "Cacao en polvo",
   "Caldo Campbell's", "Whole Earth"]),
]

def calcular():
    """Suma la semana, resta la despensa. Devuelve datos crudos, sin formato."""
    base = os.path.dirname(os.path.abspath(__file__))
    carga = lambda n: json.load(open(os.path.join(base, "data", n), encoding="utf8"))
    alimentos = carga("foods.json")["alimentos"]
    D, P = carga("recipes.json"), carga("pantry.json")
    recetas, semana = D["recetas"], D["semana"]
    casa = {**P["despensa"], **P["nevera"]}
    unidades = P["_unidades_compra"]
    marcas = P.get("_marcas_coles", {})

    # 1. sumar la semana
    pide = defaultdict(float)
    for v in semana.values():
        for rid in v["ids"]:
            for nombre, gramos in recetas[rid]["ing"]:
                pide[nombre] += gramos

    # 2. el yogurt casero se traduce a sus insumos
    yog = pide.pop("Yogurt griego casero", 0)
    for insumo, por_kg in YOGURT.items():
        pide[insumo] += yog / 1000 * por_kg

    # 3. Las recetas ya piden "Espinaca congelada" por su nombre donde va cocida.
    # La traducción automática que había aquí sobraba y además se habría comido
    # las dos ensaladas crudas (el wrap y el schnitzel), que sí llevan fresca.

    # 4. restar lo que hay en casa
    comprar, tengo, sin_medir = {}, [], []
    for nombre, g in sorted(pide.items()):
        hay = casa.get(nombre, 0)
        if nombre in casa and hay is None:      # hay, pero no sé cuánto
            sin_medir.append((nombre, g)); continue
        falta = g - (hay or 0)
        if falta <= 0:
            tengo.append((nombre, g, hay)); continue
        comprar[nombre] = falta

    return {"comprar": comprar, "tengo": tengo, "sin_medir": sin_medir,
            "yogurt": yog, "pide": dict(pide), "casa": casa, "unidades": unidades,
            "dias": len(semana), "secciones": SECCIONES, "recetas": recetas,
            "marcas": marcas, "nota_marcas": P.get("_nota_marcas", "")}

def main():
    R = calcular()
    comprar, tengo, sin_medir = R["comprar"], R["tengo"], R["sin_medir"]
    pide, casa, unidades, yog = R["pide"], R["casa"], R["unidades"], R["yogurt"]
    dias, recetas = R["dias"], R["recetas"]
    marcas, nota_marcas = R["marcas"], R["nota_marcas"]

    def unidad(nombre, g):
        if nombre not in unidades:
            return f"{g/1000:.1f} kg" if g >= 1000 else f"{round(g)} g"
        tam, etiqueta = unidades[nombre]
        n = max(1, -(-round(g) // tam))         # techo
        return f"**{n} × {etiqueta}**"

    L = ["# Lista de mercado — semana siguiente", "",
         f"Calculada sumando los {dias} días del menú de `data/recipes.json` "
         "y restando lo de `data/pantry.json`.", "",
         "Corre `python3 mercado.py` para regenerarla cuando cambie la semana o la despensa.", ""]
    total = 0
    for titulo, items in SECCIONES:
        filas = [(n, comprar[n]) for n in items if n in comprar]
        if not filas: continue
        total += len(filas)
        L += [f"## {titulo}", "", "| | En Coles | Compra | Usa la semana |",
              "|---|---|---|---|"]
        for n, g in filas:
            marca, nota = (marcas.get(n) or ["—", ""])[:2]
            producto = marca + (f" — *{nota}*" if nota else "")
            hay = casa.get(n) or 0
            usa = f"{round(pide[n])} g" + (f" · tienes {round(hay)} g" if hay else "")
            L.append(f"| **{n}** | {producto} | {unidad(n, g)} | {usa} |")
        L.append("")
    otros = [n for n in comprar if not any(n in it for _, it in SECCIONES)]
    if otros:
        L += ["## Sin clasificar", ""] + [f"- {n}: {round(comprar[n])} g" for n in otros] + [""]

    # Los condimentos no se compran por gramo: se compra el frasco y dura meses.
    especiero = {}
    for r in recetas.values():
        for c in r.get("condimentos", []):
            especiero.setdefault(c["n"], set()).add(r["n"])
    YA = {"Sal", "Sal gruesa", "Pimienta negra", "Ajo", "Sriracha", "Espray de aceite", "Limón"}
    faltan = sorted(n for n in especiero if n not in YA)
    if faltan:
        L += ["---", "", "## El especiero", "",
              "Se compra una vez y rinde meses. Sin esto las recetas saben a nada.",
              "**Masterfoods** los tiene todos, frascos de 25–50 g, pasillo de especias.", "",
              "| Condimento | Aparece en |", "|---|---|"]
        for n in faltan:
            n_rec = len(especiero[n])
            L.append(f"| **{n}** | {n_rec} receta{'s' if n_rec != 1 else ''} |")
        L += ["", "*Ya tienes: sal, pimienta, ajo, sriracha y aceite en espray.*", ""]

    if nota_marcas:
        L += ["---", "", f"*{nota_marcas}*", ""]

    L += ["---", "", "## Ya está en casa — no lo compres", ""]
    for n, g in sin_medir:
        L.append(f"- **{n}** — la semana usa {round(g)} g. Revisa que alcance")
    for n, g, hay in tengo:
        L.append(f"- **{n}** — la semana usa {round(g)} g y tienes {round(hay)} g")
    L += ["", "## Al fondo del estante", "",
          "Aceite de coco (~87% grasa saturada) · ghee ×2 (~62%). "
          "Con LDL en 3,4 el de todos los días es el aceite de oliva (~14%).", ""]
    L += ["## El yogurt no se compra, se hace", "",
          f"La semana usa **{round(yog)} g de yogurt griego casero**. Eso son "
          f"**{pide['Leche descremada']/1000:.1f} L de leche descremada** y "
          f"**{round(pide['Leche en polvo descremada'])} g de leche en polvo** "
          "en la función Yogurt: 85 °C, enfriar a 43 °C, 3 cucharadas de kéfir, 9 h, colar 3 h.", ""]
    open("LISTA_MERCADO.md", "w", encoding="utf8").write("\n".join(L))
    print(f"{total} líneas de compra · {len(sin_medir)+len(tengo)} ya en casa")
    print(f"yogurt de la semana: {round(yog)} g → {pide['Leche descremada']/1000:.1f} L de leche")

if __name__ == "__main__":
    main()
