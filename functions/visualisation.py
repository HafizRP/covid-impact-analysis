"""Visualisasi hasil analisis dampak COVID-19."""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

from . import parameter

DEFAULT_OUTPUT_DIR = Path("outputs") / "figures"


def _finalize(
    fig: plt.Figure,
    filename: str,
    output_dir: str | Path | None,
    show: bool,
) -> Path:
    """Simpan gambar ke folder output lalu tampilkan bila diminta."""
    target_dir = Path(output_dir) if output_dir is not None else DEFAULT_OUTPUT_DIR
    target_dir.mkdir(parents=True, exist_ok=True)
    path = target_dir / filename
    fig.savefig(path, dpi=150, bbox_inches="tight")
    if show:
        plt.show()
    plt.close(fig)
    return path


def _format_number(value: float) -> str:
    """Format angka ringkas untuk anotasi heatmap."""
    if pd.isna(value):
        return ""
    absolute = abs(value)
    if absolute >= 1_000_000:
        return f"{value / 1_000_000:.1f}M"
    if absolute >= 1_000:
        return f"{value / 1_000:.1f}k"
    return f"{value:.1f}"


def _heatmap(
    ax: plt.Axes,
    table: pd.DataFrame,
    title: str,
) -> None:
    """Gambar heatmap: warna memakai z-score per kolom, anotasi nilai asli."""
    values = table.to_numpy(dtype=float)
    mean = np.nanmean(values, axis=0)
    std = np.nanstd(values, axis=0)
    safe_std = np.where(std == 0, 1.0, std)
    normalized = (values - mean) / safe_std

    image = ax.imshow(normalized, aspect="auto", cmap="coolwarm", vmin=-2, vmax=2)
    ax.set_xticks(range(table.shape[1]), labels=table.columns, rotation=45, ha="right")
    ax.set_yticks(range(table.shape[0]), labels=table.index, fontsize=8)
    ax.set_title(title, fontsize=12)
    for row in range(table.shape[0]):
        for col in range(table.shape[1]):
            ax.text(
                col,
                row,
                _format_number(values[row, col]),
                ha="center",
                va="center",
                fontsize=7,
                color="black",
            )
    colorbar = ax.figure.colorbar(image, ax=ax, shrink=0.8)
    colorbar.set_label("z-score per kolom")


def visualizeCases(
    df: pd.DataFrame,
    top_n: int = 10,
    output_dir: str | Path | None = DEFAULT_OUTPUT_DIR,
    show: bool = True,
) -> Path:
    """Bar chart negara dengan total kasus COVID-19 terbanyak."""
    top_countries = parameter.mostCasesByCountry(df).head(top_n)
    labels = [code for code in top_countries.index]
    values_million = top_countries.to_numpy() / 1_000_000

    fig, ax = plt.subplots(figsize=(10, 6))
    bars = ax.bar(labels, values_million, color="steelblue")
    ax.set_title(f"{top_n} Negara dengan Kasus COVID-19 Terbanyak", fontsize=14)
    ax.set_xlabel("Negara (iso_code)")
    ax.set_ylabel("Total kasus (juta)")
    ax.grid(axis="y", alpha=0.3)
    ax.bar_label(bars, labels=[f"{v:.2f}" for v in values_million], padding=2, fontsize=8)
    fig.tight_layout()
    return _finalize(fig, "cases_top10.png", output_dir, show)


def visualizeDeaths(
    df: pd.DataFrame,
    top_n: int = 10,
    output_dir: str | Path | None = DEFAULT_OUTPUT_DIR,
    show: bool = True,
) -> Path:
    """Bar chart negara dengan total kematian COVID-19 terbanyak."""
    top_countries = df.groupby("iso_code")["total_deaths"].max().sort_values(ascending=False).head(top_n)
    labels = list(top_countries.index)
    values = top_countries.to_numpy()

    fig, ax = plt.subplots(figsize=(10, 6))
    bars = ax.bar(labels, values, color="indianred")
    ax.set_title(f"{top_n} Negara dengan Kematian COVID-19 Terbanyak", fontsize=14)
    ax.set_xlabel("Negara (iso_code)")
    ax.set_ylabel("Total kematian")
    ax.grid(axis="y", alpha=0.3)
    ax.bar_label(bars, labels=[f"{v:,.0f}" for v in values], padding=2, fontsize=8)
    fig.tight_layout()
    return _finalize(fig, "deaths_top10.png", output_dir, show)


def visualizePercentageCase(
    df: pd.DataFrame,
    top_n: int = 20,
    output_dir: str | Path | None = DEFAULT_OUTPUT_DIR,
    show: bool = True,
) -> Path:
    """Heatmap kasus, kematian, persentase kematian, dan stringency rata-rata."""
    summary = parameter.countrySummary(df)
    top = summary.sort_values("total_cases", ascending=False).head(top_n).copy()
    top["country"] = top["iso_code"] + " - " + top["location"]
    table = top.set_index("country")[
        ["total_cases", "total_deaths", "death_percentage", "avg_stringency"]
    ]

    fig, ax = plt.subplots(figsize=(10, 8))
    _heatmap(
        ax,
        table,
        "Kasus, Kematian, Persentase Kematian, dan Rata-rata Stringency (Top 20)",
    )
    fig.tight_layout()
    return _finalize(fig, "percentage_case_heatmap.png", output_dir, show)


def visualizeEconomy(
    df: pd.DataFrame,
    top_n: int = 20,
    output_dir: str | Path | None = DEFAULT_OUTPUT_DIR,
    show: bool = True,
) -> Path:
    """Heatmap negara dengan selisih GDP adjusted terbesar."""
    summary = parameter.countrySummary(df)
    top = summary.sort_values("gdp_adjusted_diff", ascending=False).head(top_n).copy()
    top["country"] = top["iso_code"] + " - " + top["location"]
    table = top.set_index("country")[
        [
            "gdp_per_capita",
            "min_gdp_adjusted",
            "max_gdp_adjusted",
            "gdp_adjusted_diff",
            "total_cases",
            "total_deaths",
        ]
    ]

    fig, ax = plt.subplots(figsize=(11, 8))
    _heatmap(ax, table, f"{top_n} Negara dengan Selisih GDP Terbesar (Dampak COVID-19)")
    fig.tight_layout()
    return _finalize(fig, "gdp_difference_heatmap.png", output_dir, show)


def visualizeTimeSeries(
    df: pd.DataFrame,
    iso_code: str = "IDN",
    output_dir: str | Path | None = DEFAULT_OUTPUT_DIR,
    show: bool = True,
) -> Path:
    """Grafik kasus harian baru dan stringency index untuk satu negara."""
    country = df[df["iso_code"].str.upper() == iso_code.upper()].sort_values("date")
    if country.empty:
        raise ValueError(f"Negara dengan iso_code '{iso_code}' tidak ditemukan.")
    country = country.copy()
    country["new_cases"] = country["total_cases"].diff().fillna(0).clip(lower=0)
    location = country["location"].iloc[0]

    fig, ax = plt.subplots(figsize=(11, 5))
    ax.plot(country["date"], country["new_cases"], color="steelblue", label="Kasus harian baru", linewidth=1)
    ax.set_xlabel("Tanggal")
    ax.set_ylabel("Kasus harian baru", color="steelblue")
    ax.grid(alpha=0.3)

    ax2 = ax.twinx()
    ax2.plot(
        country["date"],
        country["stringency_index"],
        color="darkorange",
        label="Stringency index",
        linewidth=1,
    )
    ax2.set_ylabel("Stringency index", color="darkorange")
    ax2.set_ylim(0, 100)

    handles1, labels1 = ax.get_legend_handles_labels()
    handles2, labels2 = ax2.get_legend_handles_labels()
    ax.legend(handles1 + handles2, labels1 + labels2, loc="upper left")
    ax.set_title(f"Kasus Harian Baru dan Stringency Index - {location} ({iso_code.upper()})")
    fig.autofmt_xdate()
    fig.tight_layout()
    return _finalize(fig, f"timeseries_{iso_code.upper()}.png", output_dir, show)


def visualizeImpactScatter(
    df: pd.DataFrame,
    output_dir: str | Path | None = DEFAULT_OUTPUT_DIR,
    show: bool = True,
) -> Path:
    """Scatter plot rata-rata stringency vs penurunan GDP adjusted per negara."""
    summary = parameter.countrySummary(df)
    valid = summary.dropna(subset=["avg_stringency", "gdp_loss_percentage"]).copy()

    fig, ax = plt.subplots(figsize=(9, 6))
    ax.scatter(
        valid["avg_stringency"],
        valid["gdp_loss_percentage"],
        alpha=0.6,
        color="teal",
        edgecolor="white",
        s=45,
    )

    if len(valid) >= 3:
        regression = stats.linregress(valid["avg_stringency"], valid["gdp_loss_percentage"])
        x_line = np.linspace(valid["avg_stringency"].min(), valid["avg_stringency"].max(), 100)
        ax.plot(
            x_line,
            regression.intercept + regression.slope * x_line,
            color="crimson",
            linewidth=2,
            label=f"Regresi (R²={regression.rvalue**2:.2f})",
        )
        ax.legend()

    for _, row in valid.sort_values("gdp_loss_percentage", ascending=False).head(5).iterrows():
        ax.annotate(
            row["iso_code"],
            (row["avg_stringency"], row["gdp_loss_percentage"]),
            fontsize=8,
            xytext=(4, 4),
            textcoords="offset points",
        )

    ax.set_title("Hubungan Stringency Index dan Penurunan GDP Adjusted per Negara")
    ax.set_xlabel("Rata-rata stringency index")
    ax.set_ylabel("Penurunan GDP adjusted (%)")
    ax.grid(alpha=0.3)
    fig.tight_layout()
    return _finalize(fig, "stringency_vs_gdp_loss.png", output_dir, show)
