# Analisis Dampak COVID-19 terhadap Ekonomi Negara

Proyek Algoritma Data Science (Semester 2) yang menganalisis hubungan antara
perkembangan kasus/kematian COVID-19, kebijakan pembatasan (`stringency_index`),
dan dampak ekonominya (`gdp_per_capita`) pada level negara.

## Dataset

- **Sumber:** dataset COVID-19 Our World in Data (OWID) yang sudah diunduh ke
  `raw_data.csv`.
- **Ukuran mentah:** 50.418 baris, 210 negara, periode 2019-12-31 s.d. 2020-10-19.
- **Kolom utama:** `iso_code`, `location`, `date`, `total_cases`, `total_deaths`,
  `stringency_index`, `population`, `gdp_per_capita`, `human_development_index`.
- File mentah mengandung 5 kolom bantu Excel (`Unnamed: 9`–`Unnamed: 13`) berisi
  nilai `#NUM!`; kolom ini dibuang saat validasi.

## Struktur Proyek

```
.
├── main.py                    # Entry point: validasi, analisis, laporan, visualisasi
├── raw_data.csv               # Dataset mentah OWID
├── requirements.txt           # Dependensi Python
├── functions/
│   ├── validate.py            # Pembersihan dan validasi data
│   ├── parameter.py           # Perhitungan metrik dan uji statistik
│   └── visualisation.py       # Visualisasi (matplotlib)
└── outputs/figures/           # Gambar hasil (dibuat saat menjalankan main.py)
```

## Metode

### 1. Pembersihan data (`functions/validate.py`)

Aturan yang diterapkan:

1. Hapus kolom bantu `Unnamed: ...` dan baris kosong.
2. Parse `date` ke datetime; buang tanggal tidak valid.
3. Konversi kolom numerik; buang baris tanpa `iso_code`/`location`.
4. Hapus duplikat `iso_code`–`date`.
5. Buang baris tanpa `stringency_index` jika kasus/kematian sudah dilaporkan.
6. Buang baris tanpa `gdp_per_capita`/`population` valid dan positif.
7. Batasi `stringency_index` ke rentang 0–100.
8. Buang baris tanpa nilai kasus/kematian atau bernilai negatif.
9. Urutkan berdasarkan negara dan tanggal.

Hasil: **32.432 baris** dan **159 negara** siap dianalisis (complete-case untuk
variabel utama).

### 2. Model penyesuaian GDP (`varianceGdp`)

Model ilustratif yang digunakan:

```
impact_rate   = min(1, alpha * deaths/population + beta * cases/population)
gdp_adjusted  = gdp_per_capita * (1 - impact_rate)
gdp_variance  = gdp_per_capita - gdp_adjusted
```

dengan `alpha = 0.5` (bobot kematian) dan `beta = 0.2` (bobot kasus). Bobot ini
adalah **asumsi ilustratif**, bukan estimasi ekonometrik. Karena itu disediakan
`parameter.sensitivityAnalysis()` untuk melihat perubahan hasil pada beberapa
kombinasi `alpha` dan `beta`.

### 3. Agregasi dan analisis

- Total kasus/kematian global dihitung dari nilai maksimum kumulatif tiap negara
  (menghindari double counting akibat data harian kumulatif).
- Kasus/kematian harian baru = selisih antarhari per negara (`diff`, dibatasi >= 0).
- Ringkasan level negara (`countrySummary`) memuat kasus/kematian per kapita,
  rata-rata stringency, dan penurunan GDP adjusted.
- Korelasi peringkat Spearman (`correlationSummary`) antara rata-rata stringency
  dan indikator COVID/ekonomi, lengkap dengan p-value.
- Regresi linear sederhana (`linearRegression`) dipakai pada scatter plot; nilai
  R² ditampilkan di legenda.

## Cara Menjalankan

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python main.py
```

Opsi CLI:

```bash
python main.py --no-show                    # simpan gambar tanpa membuka jendela plot
python main.py --data lain.csv              # pakai file CSV lain
python main.py --output-dir hasil_gambar    # ubah folder output
```

Untuk lingkungan tanpa layar (headless/CI):

```bash
MPLBACKEND=Agg python main.py --no-show
```

## Hasil dan Temuan

Output dari data yang sudah dibersihkan:

- **Total kasus kumulatif:** 37.066.439 kasus; **total kematian:** 1.063.377.
- **5 negara kasus terbanyak:** USA (7,76 juta), India (7,18 juta), Brasil
  (4,56 juta), Rusia (1,30 juta), Kolombia (0,95 juta).
- **Puncak kasus harian baru:** 18 September 2020 (316.915 kasus/hari). Puncak
  kasus baru bulanan terjadi pada September 2020 (8.218.100 kasus).
- **Paling terdampak secara absolut (selisih GDP adjusted):** Qatar, Bahrain,
  Kuwait, Luksemburg, San Marino — didominasi negara berpendapatan tinggi karena
  model mengalikan dampak relatif dengan `gdp_per_capita` yang besar.
- **Penurunan GDP relatif terbesar:** Bahrain (0,92%), Qatar (0,89%), Aruba
  (0,78%), Israel (0,72%), Kuwait (0,55%).
- **Korelasi Spearman level negara (n=159):**
  - stringency vs kasus per kapita: ρ = 0,289, p = 0,00023
  - stringency vs kematian per kapita: ρ = 0,278, p = 0,00038
  - stringency vs penurunan GDP adjusted: ρ = 0,297, p = 0,00014

  Semua signifikan pada α = 5% dengan arah positif moderat. Interpretasi hati-hati:
  negara dengan pelaporan kasus lebih tinggi dan kebijakan lebih ketat cenderung
  memiliki dampak terhitung lebih besar; ini **asosiasi, bukan kausalitas**, dan
  dapat dipengaruhi intensitas testing, populasi, serta respons kebijakan.
- **Regresi linear (level negara):** penurunan GDP (%) = -0,0269 + 0,0026 ×
  rata-rata stringency, R² = 0,051, p = 0,0043 (n=159). Efek linear kecil, hanya
  menjelaskan sekitar 5% variasi penurunan GDP.
- **Sensitivitas model:** rata-rata penurunan GDP berkisar 0,067%–0,203% untuk
  `alpha` 0,2–0,8 dan `beta` 0,1–0,3. Hasil lebih sensitif terhadap `beta`
  (bobot kasus) dibanding `alpha`.

### Gambar yang dihasilkan (`outputs/figures/`)

| File | Isi |
| --- | --- |
| `cases_top10.png` | Bar chart 10 negara dengan kasus terbanyak |
| `deaths_top10.png` | Bar chart 10 negara dengan kematian terbanyak |
| `percentage_case_heatmap.png` | Heatmap kasus, kematian, case fatality, stringency |
| `gdp_difference_heatmap.png` | Heatmap 20 negara dengan selisih GDP terbesar |
| `timeseries_IDN.png` | Kasus harian baru vs stringency index Indonesia |
| `stringency_vs_gdp_loss.png` | Scatter stringency vs penurunan GDP + regresi |

Catatan: warna heatmap memakai z-score per kolom agar skala antarvariabel dapat
dibandingkan; angka di dalam sel adalah nilai asli.

## Keterbatasan

- Periode data berakhir 19 Oktober 2020; belum mencakup gelombang pandemi setelahnya.
- Model `gdp_adjusted` adalah proxy linear sederhana, bukan model ekonomi
  struktural; bobot `alpha`/`beta` belum dikalibrasi dengan literatur.
- `gdp_per_capita` OWID relatif konstan per negara sepanjang periode, sehingga
  variasi GDP adjusted murni berasal dari perubahan kasus/kematian.
- Analisis korelasional tidak membuktikan hubungan sebab-akibat.
- Filter complete-case menyisakan 159 dari 210 negara; negara dengan data GDP atau
  stringency tidak lengkap tidak dianalisis.
- `human_development_index` masih memiliki missing value dan belum dipakai dalam model.

## Pengembangan Lanjutan

- Kalibrasi bobot `alpha`/`beta` dengan studi empiris atau regresi data panel.
- Analisis per wilayah/klaster negara dan uji robustness tambahan (outlier, winsorize).
- Peta choropleth dampak per negara dan analisis lag antara stringency dan kasus.
- Model deret waktu (ARIMA/SEIR) atau causal inference (difference-in-differences).
