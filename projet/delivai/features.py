"""Expérience Olist hors ligne. Aucun changement du modèle servi."""

from pathlib import Path
import json
import urllib.request

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline

from data.preparer_olist import SOURCE, construire, telecharger
from delivai.config import SEED
from delivai.data import load_data, split, couper_validation
from delivai.train import build_preprocessing, choisir_seuil, evaluate

ROOT = Path("build/olist")


def history(df, key):
    # Le résultat est connu après la fin du jour promis.
    end = df.achat.dt.normalize() + pd.to_timedelta(df.delai_promis_jours + 1, unit="D")
    events = df.assign(end=end).sort_values("end")
    group = events.groupby(key)
    events["n"] = group.cumcount() + 1
    events["late"] = group.retard.cumsum()
    events["days"] = group.delai_promis_jours.cumsum()
    past = (
        pd.merge_asof(
            df[[key, "achat"]].sort_values("achat").reset_index(),
            events[[key, "end", "n", "late", "days"]],
            by=key,
            left_on="achat",
            right_on="end",
            allow_exact_matches=False,
        )
        .set_index("index")
        .reindex(df.index)
    )
    return pd.DataFrame(
        {
            key + "_volume": np.log1p(past.n.fillna(0)),
            key + "_rate": (past.late.fillna(0) + 1) / (past.n.fillna(0) + 15),
            key + "_gap": (df.delai_promis_jours - past.days / past.n).fillna(0),
        }
    )


def features():
    telecharger(ROOT)
    geo = ROOT / "olist_geolocation_dataset.csv"
    if not geo.exists():
        urllib.request.urlretrieve(SOURCE + "/" + geo.name, geo)

    def read(name):
        return pd.read_csv(ROOT / f"olist_{name}_dataset.csv")

    df = construire(ROOT, avec_id=True).reset_index(drop=True)
    pd.testing.assert_frame_equal(
        df.drop(columns="order_id"), load_data(), check_dtype=False
    )
    items = read("order_items")
    seller = (
        items.sort_values("price", ascending=False)
        .drop_duplicates("order_id")
        .set_index("order_id")
        .seller_id
    )
    df["seller"] = df.order_id.map(seller)
    df["route"] = df.etat_vendeur + "-" + df.etat_client
    df["achat"] = pd.to_datetime(df.date_achat)
    products = read("products").set_index("product_id")
    volume = (
        products.product_length_cm
        * products.product_width_cm
        * products.product_height_cm
    )
    total = items.product_id.map(volume).groupby(items.order_id).sum(min_count=1)
    coords = (
        read("geolocation")
        .groupby("geolocation_zip_code_prefix")[["geolocation_lat", "geolocation_lng"]]
        .median()
    )
    client = df.order_id.map(read("orders").set_index("order_id").customer_id)
    origin = df.seller.map(
        read("sellers").set_index("seller_id").seller_zip_code_prefix
    )
    dest = client.map(
        read("customers").set_index("customer_id").customer_zip_code_prefix
    )
    a, b = np.radians(coords.reindex(origin).to_numpy()).T
    c, d = np.radians(coords.reindex(dest).to_numpy()).T
    h = np.sin((a - c) / 2) ** 2 + np.cos(a) * np.cos(c) * np.sin((b - d) / 2) ** 2
    km = 12742 * np.arcsin(np.sqrt(np.clip(h, 0, 1)))
    extra = pd.DataFrame(
        dict(
            distance=km,
            km_jour=km / (1 + df.delai_promis_jours),
            volume=np.log1p(df.order_id.map(total)),
            port=df.frais_port / (1 + df.prix_total),
            mois=df.achat.dt.month.astype(str),
            heure=df.achat.dt.hour,
        )
    )
    return pd.concat([extra, history(df, "seller"), history(df, "route")], axis=1)


def main():
    extra = features()
    x, _, y, _ = split(load_data())
    x, v, y, z = couper_validation(x, y)
    results = {}
    for name, cols in [
        ("reference", []),
        ("colis", list(extra.columns[:6])),
        ("historique", list(extra.columns[6:])),
        ("ensemble", list(extra)),
    ]:
        train = x.join(extra[cols])
        val = v.join(extra[cols])
        model = make_pipeline(
            build_preprocessing(train),
            LogisticRegression(
                C=0.1, class_weight="balanced", max_iter=1000, random_state=SEED
            ),
        )
        model.fit(train, y)
        t = choisir_seuil(model, val, z)
        results[name] = dict(evaluate(model, val, z, t), threshold=t)
        print(name, results[name], flush=True)
    extra.to_csv("build/olist_features.csv", index=False)
    Path("build/validation_features.json").write_text(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
