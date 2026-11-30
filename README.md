# Dashboard Anvaya Restaurant

Dalam proyek Visualisasi Data ini, saya menggunakan data sintetis dari tiga cabang Anvaya Restaurant di Padang untuk memantau operasional dan penjualan. Dashboard mencakup tujuh halaman, yaitu Ringkasan, Pesanan, Meja, Dapur, Inventaris, Penjualan, serta Biaya & Keuntungan.

## Menjalankan dashboard

Dashboard telah diuji pada Windows dengan Python 3.13. Buka folder repositori di VS Code, lalu jalankan perintah berikut dari Git Bash.

```bash
python -m venv .venv
./.venv/Scripts/python.exe -m pip install -r requirements.txt
./.venv/Scripts/python.exe -m streamlit run app/main.py
```

Buka alamat **Local URL** dari terminal, biasanya `http://127.0.0.1:8501`. Tekan **Ctrl+C** untuk menghentikan server lokal.

## Data dan pengujian

Periode data adalah 1–28 Oktober 2026, dengan 2.125 pesanan dan omzet Rp206.751.000. [Dokumentasi dataset](data/README.md) menjelaskan sembilan tabel dan cara membuat ulang data. [Notebook eksplorasi dan pembersihan](notebooks/Eksplorasi%20dan%20Pembersihan%20Anvaya.ipynb) memuat audit data.

Jalankan pengujian otomatis dari folder utama repositori dengan perintah berikut.

```bash
./.venv/Scripts/python.exe -m unittest discover -s tests -v
```
