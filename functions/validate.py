"""Validasi dan pembersihan data mentah OWID COVID-19."""

from __future__ import annotations

import pandas as pd

REQUIRED_COLUMNS = [
    "iso_code",
    "location",
    "date",
    "total_cases",
    "total_deaths",
    "stringency_index",
    "population",
    "gdp_per_capita",
]

NUMERIC_COLUMNS = [
    "total_cases",
    "total_deaths",
    "stringency_index",
    "population",
    "gdp_per_capita",
    "human_development_index",
]


def validate(data: pd.DataFrame) -> pd.DataFrame:
    """Bersihkan data mentah sebelum analisis.

    Aturan pembersihan:
    1. Hapus kolom bantu Excel (``Unnamed: ...``) dan baris kosong.
    2. Parse ``date`` ke datetime dan buang tanggal tidak valid.
    3. Konversi kolom numerik; buang baris tanpa ``iso_code``/``location``.
    4. Hapus duplikat ``iso_code``-``date`` (ambil baris terakhir).
    5. Buang baris tanpa ``stringency_index`` jika kasus/kematian sudah dilaporkan.
    6. Buang baris tanpa ``gdp_per_capita``/``population`` valid (wajib untuk analisis ekonomi).
    7. Pastikan ``stringency_index`` berada di rentang 0-100.
    8. Buang baris tanpa nilai kasus/kematian dan nilai negatif.
    9. Urutkan berdasarkan negara dan tanggal.
    """
    if data is None or data.empty:
        raise ValueError("DataFrame kosong. Berikan data mentah yang valid.")

    missing_columns = [col for col in REQUIRED_COLUMNS if col not in data.columns]
    if missing_columns:
        raise ValueError(f"Kolom wajib tidak ditemukan: {missing_columns}")

    df = data.copy()

    # 1. Hapus kolom bantu Excel dan baris yang seluruhnya kosong.
    keep_columns = [col for col in df.columns if not str(col).startswith("Unnamed")]
    df = df.loc[:, keep_columns]
    df = df.dropna(how="all")

    # 2-3. Parse tanggal dan kolom numerik.
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df = df[df["date"].notna()]

    for col in NUMERIC_COLUMNS:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    for col in ("iso_code", "location"):
        df[col] = df[col].astype("string").str.strip()
    df = df[df["iso_code"].notna() & df["iso_code"].ne("")]
    df = df[df["location"].notna() & df["location"].ne("")]

    # 4. Satu baris per negara per tanggal.
    df = df.drop_duplicates(subset=["iso_code", "date"], keep="last")

    # 5. Stringency tidak boleh hilang saat kasus/kematian sudah dilaporkan.
    has_outcome = df["total_cases"].notna() | df["total_deaths"].notna()
    df = df[~(has_outcome & df["stringency_index"].isna())]

    # 6. GDP dan populasi wajib ada serta positif untuk analisis ekonomi.
    df = df[df["gdp_per_capita"].notna() & (df["gdp_per_capita"] > 0)]
    df = df[df["population"].notna() & (df["population"] > 0)]

    # 7. Validasi rentang stringency index.
    df = df[df["stringency_index"].between(0, 100)]

    # 8. Analisis utama membutuhkan kasus dan kematian lengkap serta non-negatif.
    df = df.dropna(subset=["total_cases", "total_deaths"])
    df = df[
        (df["total_cases"] >= 0)
        & (df["total_deaths"] >= 0)
    ]

    # 9. Urutan konsisten untuk perhitungan selisih harian.
    df = df.sort_values(["iso_code", "date"]).reset_index(drop=True)
    return df
