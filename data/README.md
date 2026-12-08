# Data dictionary: `madrid_listings.parquet`

81,776 residential listings (40,552 for sale, 41,224 for rent) first published in the **city of Madrid**
between **3 Sep 2025 and 10 Mar 2026**. One row = the first time a listing (ad) was observed.

| Column | Type | Description |
|---|---|---|
| `first_seen` | datetime | Timestamp at which the listing was first collected (≈ publication time; the collector polled the portal's most-recent listings several times a day). |
| `listing_id` | string | Salted SHA-1 hash of the portal's ad id (anonymised; still identifies re-advertisements of the same ad). |
| `operation` | string | `sale` or `rent`. |
| `price` | float | Asking price in € (sale) or € per month (rent). |
| `property_type` | string | `flat`, `penthouse`, `duplex`, `studio`, `chalet`, `countryHouse`. |
| `size_m2` | float | Built area in m². |
| `rooms`, `bathrooms` | int | Number of bedrooms and bathrooms. |
| `floor` | string | Floor as published (`bj` = ground, `en` = mezzanine, `ss`/`st` = basement, numbers). |
| `exterior` | boolean | Faces the street (vs interior courtyard). Missing when not reported. |
| `has_lift` | boolean | Building has a lift. Missing when not reported. |
| `condition` | string | Portal status: `good` (second-hand, good condition), `renew` (needs renovation), `newdevelopment`. |
| `new_development` | boolean | Part of a new-build development. |
| `has_parking`, `has_pool`, `has_terrace`, `has_ac`, `has_storage`, `has_garden` | boolean | Amenities. `has_parking` is missing when the ad has no parking (the API omits the field). |
| `neighbourhood`, `district` | string | Portal neighbourhood (139) and district (21) names. |
| `lat`, `lon` | float | Coordinates published by the portal (may be approximate when the advertiser hides the exact address). |
| `ad_highlight` | string | Paid promotion tier of the ad (`Destacado`, `Top`, `Top+`); missing = no paid highlight. **Not used as a model feature** (it describes the ad, not the home). |
| `description` | string | Free-text description written by the advertiser, with e-mails, standard URLs, phone numbers and social-media handles removed. It is the public ad text, so it can still name the agency, its website written with spaces, or the agent to contact, as the advertiser published them. |
| `year_built_nearest` | float | Construction year of the nearest cadastral building unit (Spanish Cadastre open data). |
| `year_built_100m` | float | Median construction year of cadastral building units within 100 m. |

## Provenance

* **Listings:** Idealista (idealista.com) new-listing feed for the Comunidad de Madrid, collected through a third-party
  Idealista API on RapidAPI between September 2025 and March 2026 (two windows: 3 Sep–19 Dec 2025 and 8 Jan–10 Mar 2026).
* **Building age:** Dirección General del Catastro, open cadastral data (CAT files) for the municipality of Madrid.
* `scripts/build_dataset.py` reproduces this file from the private raw snapshots (restriction to Madrid city,
  anonymisation, cadastral join).

## Integrity

The notebook checks the file before using it: its SHA-256 must be
`ff85c6962501f67e5e7ed72016d6bfa3196bae6deabdfd59efac19ac857ff697`, the exact file behind the published results.
When the notebook runs outside a clone of this repository (for example in Colab), it downloads the file from this
folder and applies the same check.

## Terms of use

The dataset is a derived, anonymised sample redistributed **for academic, non-commercial use only** to make the
capstone reproducible. Listing content remains the property of the respective advertisers and portal.
