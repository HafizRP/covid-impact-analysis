"""Entry point analisis dampak COVID-19 terhadap ekonomi negara."""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from functions import parameter, validate, visualisation

BASE_DIR = Path(__file__).resolve().parent
DEFAULT_DATA_PATH = BASE_DIR / "raw_data.csv"
DEFAULT_OUTPUT_DIR = BASE_DIR / "outputs" / "figures"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Analisis dampak COVID-19 terhadap ekonomi.")
    parser.add_argument("--data", type=Path, default=DEFAULT_DATA_PATH, help="Lokasi file CSV mentah.")
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=DEFAULT_OUTPUT_DIR,
        help="Folder penyimpanan gambar hasil visualisasi.",
    )
    parser.add_argument(
        "--no-show",
        action="store_true",
        help="Jangan tampilkan jendela plot (hanya simpan gambar).",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    show = not args.no_show

    pd.set_option("display.max_columns", None)
    pd.set_option("display.width", 140)
    pd.set_option("display.precision", 3)

    raw_data = pd.read_csv(args.data)
    print(f"Jumlah baris data mentah: {len(raw_data):,}")

    data = validate.validate(raw_data)
    print(f"Jumlah baris setelah validasi: {len(data):,}")
    print(f"Jumlah negara: {parameter.totalCountry(data):,}")
    print(f"Rentang tanggal: {data['date'].min().date()} s.d. {data['date'].max().date()}")

    data = parameter.varianceGdp(data)

    print("\n=== Ringkasan Utama ===")
    print(f"Total kasus kumulatif : {parameter.totalCases(data):,.0f}")
    print(f"Total kematian        : {parameter.totalDeaths(data):,.0f}")

    print("\n=== 10 Negara dengan Kasus Terbanyak ===")
    print(parameter.mostCasesByCountry(data).head(10).to_string())

    print("\n=== 10 Negara Paling Terdampak (Selisih GDP Adjusted) ===")
    print(parameter.mostAffectedCountry(data).head(10).to_string())

    print("\n=== 5 Tanggal dengan Kasus Harian Baru Terbanyak ===")
    print(parameter.mostCasesByDate(data, top_n=5).to_string(index=False))

    affected = parameter.mostAffectedCountryByGDPPercentage(data)
    print("\n=== 10 Negara Terdampak Berdasarkan Persentase GDP ===")
    print(affected.head(10).to_string(index=False))

    print("\n=== Korelasi Spearman (Level Negara) ===")
    correlation = parameter.correlationSummary(data)
    print(correlation.to_string(index=False))

    print("\n=== Regresi Linear: Stringency vs Penurunan GDP Adjusted ===")
    country_summary = parameter.countrySummary(data)
    regression = parameter.linearRegression(
        country_summary, "avg_stringency", "gdp_loss_percentage"
    )
    print(
        f"slope={regression['slope']:.4f}, intercept={regression['intercept']:.4f}, "
        f"R2={regression['r_squared']:.3f}, p={regression['p_value']:.4f}, "
        f"n={regression['n']}"
    )

    print("\n=== Analisis Sensitivitas Alpha/Beta ===")
    print(parameter.sensitivityAnalysis(data).to_string(index=False))

    print("\n=== Kasus dan Kematian Baru per Bulan ===")
    print(parameter.caseByMonth(data).to_string(index=False))

    print("\n=== Visualisasi ===")
    output_dir = args.output_dir
    paths = [
        visualisation.visualizeCases(data, output_dir=output_dir, show=show),
        visualisation.visualizeDeaths(data, output_dir=output_dir, show=show),
        visualisation.visualizePercentageCase(data, output_dir=output_dir, show=show),
        visualisation.visualizeEconomy(data, output_dir=output_dir, show=show),
        visualisation.visualizeTimeSeries(data, iso_code="IDN", output_dir=output_dir, show=show),
        visualisation.visualizeImpactScatter(data, output_dir=output_dir, show=show),
    ]
    for path in paths:
        print(f"Tersimpan: {path}")


if __name__ == "__main__":
    main()
