"""Perhitungan metrik dan analisis statistik dampak COVID-19."""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats

# Bobot asumsi model penyesuaian GDP (ilustratif, lihat README).
ALPHA = 0.5  # bobot kematian per kapita
BETA = 0.2   # bobot kasus per kapita


def varianceGdp(
    df: pd.DataFrame,
    alpha: float = ALPHA,
    beta: float = BETA,
) -> pd.DataFrame:
    """Hitung GDP yang disesuaikan dengan dampak kasus dan kematian COVID-19.

    Model ilustratif:
        impact = min(1, alpha * deaths/population + beta * cases/population)
        gdp_adjusted = gdp_per_capita * (1 - impact)
        gdp_variance = gdp_per_capita - gdp_adjusted
    """
    required = {"gdp_per_capita", "total_cases", "total_deaths", "population"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"Kolom tidak ditemukan: {sorted(missing)}")

    result = df.copy()
    population = result["population"].where(result["population"] > 0)
    cases_rate = result["total_cases"].fillna(0).clip(lower=0).div(population).fillna(0)
    deaths_rate = result["total_deaths"].fillna(0).clip(lower=0).div(population).fillna(0)

    result["covid_impact_rate"] = (alpha * deaths_rate + beta * cases_rate).clip(upper=1.0)
    result["gdp_adjusted"] = result["gdp_per_capita"] * (1 - result["covid_impact_rate"])
    result["gdp_variance"] = result["gdp_per_capita"] - result["gdp_adjusted"]
    return result


def countrySummary(df: pd.DataFrame) -> pd.DataFrame:
    """Agregasi indikator COVID dan ekonomi pada level negara."""
    data = df if "gdp_adjusted" in df.columns else varianceGdp(df)
    summary = data.groupby(["iso_code", "location"], as_index=False).agg(
        total_cases=("total_cases", "max"),
        total_deaths=("total_deaths", "max"),
        population=("population", "max"),
        gdp_per_capita=("gdp_per_capita", "max"),
        avg_stringency=("stringency_index", "mean"),
        max_gdp_adjusted=("gdp_adjusted", "max"),
        min_gdp_adjusted=("gdp_adjusted", "min"),
        max_covid_impact_rate=("covid_impact_rate", "max"),
    )

    summary["gdp_adjusted_diff"] = summary["max_gdp_adjusted"] - summary["min_gdp_adjusted"]
    summary["gdp_loss_percentage"] = np.where(
        summary["gdp_per_capita"] > 0,
        summary["gdp_adjusted_diff"] / summary["gdp_per_capita"] * 100,
        np.nan,
    )
    summary["case_per_capita_percentage"] = np.where(
        summary["population"] > 0,
        summary["total_cases"] / summary["population"] * 100,
        np.nan,
    )
    summary["death_per_capita_percentage"] = np.where(
        summary["population"] > 0,
        summary["total_deaths"] / summary["population"] * 100,
        np.nan,
    )
    summary["covid_impact_percentage"] = (
        summary["case_per_capita_percentage"] + summary["death_per_capita_percentage"]
    )
    summary["death_percentage"] = np.where(
        summary["total_cases"] > 0,
        summary["total_deaths"] / summary["total_cases"] * 100,
        np.nan,
    )
    return summary


def findHighestStringencyIndex(df: pd.DataFrame) -> pd.Series:
    """Nilai stringency index tertinggi per negara, terurut menurun."""
    return df.groupby("iso_code")["stringency_index"].max().sort_values(ascending=False)


def findHighestStringencyIndexIdx(df: pd.DataFrame) -> pd.DataFrame:
    """Baris lengkap dengan stringency index tertinggi per negara."""
    idx = df.groupby("iso_code")["stringency_index"].idxmax()
    return df.loc[idx].sort_values("stringency_index", ascending=False)


def findHighestAvgStringencyIndex(df: pd.DataFrame) -> pd.Series:
    """Rata-rata stringency index per negara, terurut menurun."""
    result = df.groupby(["iso_code", "location"])["stringency_index"].mean()
    return result.sort_values(ascending=False)


def mostAffectedCountry(df: pd.DataFrame) -> pd.Series:
    """Selisih GDP adjusted terbesar (max - min) per negara, terurut menurun."""
    summary = countrySummary(df)
    return (
        summary.set_index("iso_code")["gdp_adjusted_diff"]
        .sort_values(ascending=False)
    )


def mostAffectedCountryByGDPPercentage(df: pd.DataFrame) -> pd.DataFrame:
    """Ringkasan negara terdampak berdasarkan selisih GDP adjusted."""
    summary = countrySummary(df)
    columns = [
        "iso_code",
        "location",
        "gdp_per_capita",
        "gdp_loss_percentage",
        "covid_impact_percentage",
        "gdp_adjusted_diff",
        "total_cases",
        "total_deaths",
        "avg_stringency",
        "max_gdp_adjusted",
        "min_gdp_adjusted",
    ]
    return (
        summary[columns]
        .sort_values("gdp_adjusted_diff", ascending=False)
        .reset_index(drop=True)
    )


def mostCasesByCountry(df: pd.DataFrame) -> pd.Series:
    """Total kasus kumulatif (nilai maksimum) per negara, terurut menurun."""
    return df.groupby("iso_code")["total_cases"].max().sort_values(ascending=False)


def caseByCountry(df: pd.DataFrame) -> pd.Series:
    """Total kasus kumulatif per negara (validasi kolom lalu agregasi max)."""
    if df.empty:
        raise ValueError("DataFrame kosong.")
    if "iso_code" not in df.columns or "total_cases" not in df.columns:
        raise ValueError("DataFrame harus memiliki kolom 'iso_code' dan 'total_cases'.")
    return df.groupby("iso_code")["total_cases"].max().sort_values(ascending=False)


def _daily_new(df: pd.DataFrame) -> pd.DataFrame:
    """Hitung kasus/kematian baru harian per negara dari data kumulatif."""
    data = df.sort_values(["iso_code", "date"]).copy()
    grouped = data.groupby("iso_code", sort=False)
    data["new_cases"] = grouped["total_cases"].diff().fillna(0).clip(lower=0)
    data["new_deaths"] = grouped["total_deaths"].diff().fillna(0).clip(lower=0)
    return data


def caseByMonth(df: pd.DataFrame) -> pd.DataFrame:
    """Total kasus dan kematian baru per bulan (agregasi seluruh negara)."""
    data = _daily_new(df)
    data["year"] = data["date"].dt.year
    data["month"] = data["date"].dt.month
    return (
        data.groupby(["year", "month"], as_index=False)
        .agg(
            monthly_new_cases=("new_cases", "sum"),
            monthly_new_deaths=("new_deaths", "sum"),
        )
        .sort_values(["year", "month"])
        .reset_index(drop=True)
    )


def totalCountry(df: pd.DataFrame) -> int:
    """Jumlah negara unik dalam data."""
    return int(df["iso_code"].nunique())


def totalDeaths(df: pd.DataFrame) -> float:
    """Total kematian kumulatif seluruh negara (tanpa double counting)."""
    return float(df.groupby("iso_code")["total_deaths"].max().sum())


def totalCases(df: pd.DataFrame) -> float:
    """Total kasus kumulatif seluruh negara (tanpa double counting)."""
    return float(df.groupby("iso_code")["total_cases"].max().sum())


def mostCasesByDate(df: pd.DataFrame, top_n: int = 10) -> pd.DataFrame:
    """Tanggal dengan kasus harian baru terbanyak lintas negara."""
    data = _daily_new(df)
    grouped = data.groupby("date", as_index=False).agg(
        daily_cases=("new_cases", "sum"),
        daily_deaths=("new_deaths", "sum"),
    )
    return (
        grouped.sort_values("daily_cases", ascending=False)
        .head(top_n)
        .reset_index(drop=True)
    )


def correlationSummary(df: pd.DataFrame) -> pd.DataFrame:
    """Korelasi Spearman level negara antara stringency dan indikator COVID/ekonomi."""
    summary = countrySummary(df)
    pairs = [
        ("avg_stringency", "case_per_capita_percentage", "kasus per kapita (%)"),
        ("avg_stringency", "death_per_capita_percentage", "kematian per kapita (%)"),
        ("avg_stringency", "gdp_loss_percentage", "penurunan GDP adjusted (%)"),
    ]
    rows = []
    for x_col, y_col, label in pairs:
        valid = summary[[x_col, y_col]].dropna()
        if len(valid) < 3:
            rho, p_value = np.nan, np.nan
        else:
            result = stats.spearmanr(valid[x_col], valid[y_col])
            rho, p_value = float(result.statistic), float(result.pvalue)
        rows.append(
            {
                "variabel_y": label,
                "spearman_rho": rho,
                "p_value": p_value,
                "n_negara": len(valid),
                "signifikan_5%": bool(p_value < 0.05) if pd.notna(p_value) else False,
            }
        )
    return pd.DataFrame(rows)


def linearRegression(df: pd.DataFrame, x_col: str, y_col: str) -> dict[str, float]:
    """Regresi linear sederhana OLS antara dua kolom numerik."""
    valid = df[[x_col, y_col]].dropna()
    if len(valid) < 3:
        raise ValueError("Data tidak cukup untuk regresi linear.")
    result = stats.linregress(valid[x_col], valid[y_col])
    return {
        "slope": float(result.slope),
        "intercept": float(result.intercept),
        "r_value": float(result.rvalue),
        "r_squared": float(result.rvalue**2),
        "p_value": float(result.pvalue),
        "std_err": float(result.stderr),
        "n": int(len(valid)),
    }


def sensitivityAnalysis(
    df: pd.DataFrame,
    alpha_values: tuple[float, ...] = (0.2, 0.5, 0.8),
    beta_values: tuple[float, ...] = (0.1, 0.2, 0.3),
) -> pd.DataFrame:
    """Uji sensitivitas total dan rata-rata penurunan GDP terhadap nilai alpha/beta."""
    rows = []
    for alpha in alpha_values:
        for beta in beta_values:
            adjusted = varianceGdp(df, alpha=alpha, beta=beta)
            summary = countrySummary(adjusted)
            total_loss = float(summary["gdp_adjusted_diff"].sum())
            mean_loss_pct = float(summary["gdp_loss_percentage"].mean())
            rows.append(
                {
                    "alpha": alpha,
                    "beta": beta,
                    "total_gdp_loss_per_capita": total_loss,
                    "mean_gdp_loss_pct": mean_loss_pct,
                }
            )
    return pd.DataFrame(rows)
