"""
Build the public, anonymised dataset used by the notebook.

This script is NOT needed to run the notebook (the output parquet is versioned in
`data/`). It documents exactly how the shipped dataset was produced from the raw
listing snapshots, so that data provenance is fully transparent.

Raw inputs (kept private, not redistributed):
  * Idealista listing snapshots for the Comunidad de Madrid, collected through a
    third-party Idealista API on RapidAPI ("idealista7", endpoint /listhomes,
    order = "mostrecent"). Each run stored only listings not seen before, so every
    row is the FIRST time a listing (ad id) was observed. Two collection windows:
    2025-09-03 -> 2025-12-19 and 2026-01-08 -> 2026-03-10.
  * Spanish Cadastre (Direccion General del Catastro) open data for the Madrid
    municipality: year of construction and coordinates of ~300k building units.

Processing:
  1. Keep the Madrid municipality only (21 districts, 139 neighbourhoods).
  2. Rename columns to English, cast types.
  3. Anonymise: ad ids are replaced by a salted SHA-1 hash (still allows tracking
     re-advertisements); URLs and street addresses are dropped; e-mails, URLs and
     phone numbers are scrubbed from the free-text descriptions.
  4. Attach static building-age information from the cadastre (nearest building
     unit and median construction year within 100 m). The cadastre is a static
     register, so this feature carries no look-ahead information.

Usage:
    python scripts/build_dataset.py --raw "/path/to/raw/folder" --out data/madrid_listings.parquet
"""
import argparse
import hashlib
import re

import numpy as np
import pandas as pd
from sklearn.neighbors import BallTree

COLS = {
    "fecha_scraping": "first_seen", "id": "listing_id", "Precio": "price", "tipo": "property_type",
    "planta": "floor", "metros_cuadrados": "size_m2", "exterior": "exterior", "habitaciones": "rooms",
    "banos": "bathrooms", "barrio": "neighbourhood", "distrito": "district", "municipio": "municipality",
    "latitude": "lat", "longitude": "lon", "tiene_ascensor": "has_lift", "estado_inmueble": "condition",
    "obra_nueva": "new_development", "parking": "has_parking", "piscina": "has_pool", "terraza": "has_terrace",
    "aire_acondicionado": "has_ac", "trastero": "has_storage", "jardin": "has_garden", "lujo": "ad_highlight",
    "descripcion": "description",
}
EARTH_RADIUS_M = 6_371_000


def scrub(text):
    """Remove e-mails, URLs and Spanish phone numbers from a listing description."""
    if not isinstance(text, str):
        return text
    text = re.sub(r"[\w\.-]+@[\w\.-]+", " ", text)
    text = re.sub(r"@\s?[\w\.]+", " ", text)  # social-media handles
    text = re.sub(r"(https?://\S+|www\.\S+)", " ", text)
    text = re.sub(r"(\+?34[\s\.-]?)?[6789]\d{2}[\s\.-]?\d{2,3}[\s\.-]?\d{2,3}[\s\.-]?\d{0,3}", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def fix_mojibake(text):
    """Some collection runs stored UTF-8 text decoded as DOS code page 850 (e.g. 'Chamber├¡' for 'Chamberí'). Reverse it."""
    if not isinstance(text, str) or ("├" not in text and "┬" not in text):
        return text

    def repair(match):  # a 2-byte UTF-8 character shows up as the two cp850 glyphs '├x' or '┬x'
        try:
            return match.group(0).encode("cp850").decode("utf-8")
        except (UnicodeEncodeError, UnicodeDecodeError):
            return match.group(0)

    return re.sub(r"[├┬].", repair, text)


def load_operation(raw, op):
    frames = [pd.read_csv(f"{raw}/{folder}/{op}_Todo Madrid.csv", engine="python", on_bad_lines="skip")
              for folder in ("Todo_Madrid backup", "Todo_Madrid")]
    df = pd.concat(frames, ignore_index=True)[list(COLS)].rename(columns=COLS)
    for c in ["barrio", "distrito", "municipio", "descripcion", "planta", "tipo", "estado_inmueble"]:
        col = COLS.get(c, c)
        if col in df:
            df[col] = df[col].map(fix_mojibake)
    df["operation"] = op
    return df


def main(raw, out):
    df = pd.concat([load_operation(raw, "sale"), load_operation(raw, "rent")], ignore_index=True)
    df["first_seen"] = pd.to_datetime(df["first_seen"], format="%d-%m-%Y %H:%M:%S", errors="coerce")
    df = df[df["municipality"] == "Madrid"].drop(columns="municipality").copy()
    for c in ["price", "size_m2", "rooms", "bathrooms", "lat", "lon"]:
        df[c] = pd.to_numeric(df[c], errors="coerce")

    df["description"] = df["description"].map(scrub)
    df["listing_id"] = df["listing_id"].astype(str).map(
        lambda s: hashlib.sha1(("madrid-capstone-" + s).encode()).hexdigest()[:12])

    cat = pd.read_csv(f"{raw}/catastro/resultado_con_coordenadas.csv",
                      usecols=["anyo_construccion", "latitude", "longitude"])
    cat = cat[(cat.anyo_construccion > 1700) & (cat.anyo_construccion <= 2026)].dropna()
    tree = BallTree(np.radians(cat[["latitude", "longitude"]].values), metric="haversine")
    years = cat["anyo_construccion"].values
    ok = df[["lat", "lon"]].notna().all(axis=1)
    coords = np.radians(df.loc[ok, ["lat", "lon"]].values)
    _, idx = tree.query(coords, k=1)
    df.loc[ok, "year_built_nearest"] = years[idx[:, 0]]
    neigh = tree.query_radius(coords, r=100 / EARTH_RADIUS_M)
    df.loc[ok, "year_built_100m"] = [np.median(years[i]) if len(i) else np.nan for i in neigh]

    for c in ["exterior", "has_lift", "new_development", "has_parking", "has_pool", "has_terrace",
              "has_ac", "has_storage", "has_garden"]:
        df[c] = df[c].map({True: True, False: False, "True": True, "False": False}).astype("boolean")
    for c in ["year_built_nearest", "year_built_100m"]:
        df[c] = df[c].astype("float32")
    df["floor"] = df["floor"].astype("string")
    df = df.sort_values(["first_seen", "listing_id"]).reset_index(drop=True)
    df.to_parquet(out, index=False, compression="zstd", compression_level=19)
    print(df.shape, df["operation"].value_counts().to_dict())


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--raw", required=True)
    p.add_argument("--out", default="data/madrid_listings.parquet")
    a = p.parse_args()
    main(a.raw, a.out)
