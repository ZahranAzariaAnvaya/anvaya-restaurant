# Dataset Sintetis Operasional Anvaya Restaurant

Saya menggunakan data sintetis untuk **1–28 Oktober 2026** yang mencakup **2.125 pesanan**, terdiri dari **2.056 selesai** dan **69 dibatalkan**. Skenario menggunakan tiga cabang fiktif di Padang, 26 meja, dan 12 menu dalam empat kategori. Nama cabang bersifat generik. Koordinat adalah titik simulasi untuk peta cabang.

Semua file data menggunakan CSV UTF-8 dengan pemisah koma. Tanggal memakai format `YYYY-MM-DD`, waktu memakai format 24 jam dalam WIB, nilai uang memakai rupiah utuh, dan stok memakai gram.

## Tabel

| CSV siap pakai | Baris | Satu baris mewakili | Kunci utama | Relasi |
|---|---:|---|---|---|
| [branches.csv](clean/branches.csv) | 3 | Satu cabang | `branch_id` | |
| [tables.csv](clean/tables.csv) | 26 | Satu meja | `table_id` | `branch_id` ke `branches` |
| [orders.csv](clean/orders.csv) | 2.125 | Satu pesanan | `order_id` | `branch_id` ke `branches`, `table_id` ke `tables` bila terisi |
| [order_items.csv](clean/order_items.csv) | 7.880 | Satu jenis menu dalam satu pesanan | `line_id` | `order_id` ke `orders`, `menu_id` ke `menu` |
| [menu.csv](clean/menu.csv) | 12 | Satu menu | `menu_id` | |
| [recipes.csv](clean/recipes.csv) | 46 | Satu bahan dalam satu porsi menu | `menu_id` + `ingredient_id` | `menu_id` ke `menu`, `ingredient_id` ke `ingredients` |
| [ingredients.csv](clean/ingredients.csv) | 16 | Satu bahan baku | `ingredient_id` | |
| [inventory_daily.csv](clean/inventory_daily.csv) | 1.344 | Satu bahan per cabang per hari | `stock_date` + `branch_id` + `ingredient_id` | `branch_id` ke `branches`, `ingredient_id` ke `ingredients` |
| [feedback.csv](clean/feedback.csv) | 672 | Satu ulasan atas satu pesanan selesai | `feedback_id` | `order_id` ke `orders`, maksimal satu ulasan per pesanan |

Tabel-tabel ini mendukung Overview, Orders, Tables, Kitchen, Inventory, Sales/Reports, dan Food Cost & Profit. Teks ulasan dapat digunakan untuk visualisasi kualitatif. Urutan waktu masuk, masak, siap, dan bayar atau batal mendukung diagram alur. Koordinat cabang mendukung visualisasi geografis.

## Kamus data

ID dan teks kategori berskala nominal. `rating` berskala ordinal. Tanggal dan waktu kejadian berskala interval. Hitungan, durasi, nilai rupiah, dan berat berskala rasio. Koordinat berupa derajat desimal.

| Tabel | Kolom dan arti |
|---|---|
| `branches` | `branch_id` identitas cabang. `branch_name` nama cabang fiktif. `city` kota. `latitude`, `longitude` koordinat simulasi. `opening_time`, `closing_time` jam operasional harian. `prep_sla_minutes` batas menit dari masuk sampai pesanan siap. |
| `tables` | `table_id` identitas meja. `branch_id` cabang pemilik. `table_label` nomor meja di cabang. `seats` kapasitas orang. |
| `orders` | `order_id` identitas pesanan. `branch_id` cabang pemroses. `table_id` meja pesanan dine-in yang selesai. `order_date` tanggal masuk pesanan. `service_type` kanal Dine-in, Takeaway, atau Delivery. `party_size` jumlah tamu dine-in. `order_status` Selesai atau Dibatalkan. `ordered_at` waktu masuk. `ready_at` waktu item terakhir siap. `paid_at` waktu pembayaran dicatat. `cancelled_at` waktu pembatalan. `table_seated_at`, `table_released_at` awal dan akhir penggunaan meja. `prep_minutes` selisih menit dari masuk sampai siap. `payment_method` metode bayar. `cancellation_reason` alasan batal. `revenue_idr` omzet pesanan. `food_cost_idr` biaya bahan makanan pesanan. |
| `order_items` | `line_id` identitas rincian. `order_id` pesanan induk. `menu_id` menu yang dipilih. `quantity` jumlah porsi. `unit_price_idr` harga satu porsi. `unit_food_cost_idr` biaya bahan satu porsi. `line_revenue_idr`, `line_food_cost_idr` omzet dan biaya yang diakui untuk rincian. `prep_started_at`, `item_ready_at` waktu mulai dan selesai pengerjaan di stasiun dapur. |
| `menu` | `menu_id` identitas menu. `menu_name` nama hidangan. `category` Makanan utama, Camilan, Minuman, atau Pencuci mulut. `station` stasiun pengerjaan. `unit_price_idr` harga per porsi. `unit_food_cost_idr` biaya bahan resep per porsi. `base_prep_minutes` durasi dasar simulasi sebelum antrean dan variasi. |
| `recipes` | `menu_id` menu yang memakai bahan. `ingredient_id` bahan yang dipakai. `grams_per_portion` berat bahan yang dipakai per porsi. |
| `ingredients` | `ingredient_id` identitas bahan. `ingredient_name` nama bahan. `ingredient_category` kelompok bahan. `unit_cost_idr_per_g` biaya bahan per gram. |
| `inventory_daily` | `stock_date` tanggal catatan stok. `branch_id` cabang penyimpan. `ingredient_id` bahan yang dicatat. `opening_g`, `received_g`, `used_g`, `waste_g`, `closing_g` saldo awal, penerimaan, pemakaian resep, limbah, dan saldo akhir dalam gram. `reorder_point_g` batas stok akhir untuk peringatan pembelian ulang. `waste_reason` alasan limbah jika ada. |
| `feedback` | `feedback_id` identitas ulasan. `order_id` pesanan yang diulas. `reviewed_at` waktu ulasan. `rating` penilaian 1–5. `topic` label topik. `comment` teks ulasan sintetis berbahasa Indonesia. |

Nilai kosong menandai kolom yang tidak berlaku untuk suatu kejadian. Pesanan dibatalkan sebelum persiapan, jadi rincian menu tetap tersedia dengan omzet dan biaya yang diakui sebesar nol. Dua belas pesanan selesai memiliki kategori pembayaran `Tidak tercatat` setelah proses pembersihan.

## Filter dan rumus KPI

Untuk filter tanggal dan cabang, gunakan `orders.order_date` dan `orders.branch_id`. Untuk filter kategori menu, hubungkan `orders → order_items → menu` dan pilih `menu.category`. Setelah memfilter kategori, jumlahkan omzet dan biaya dari rincian yang cocok. Untuk jumlah pesanan dan waktu persiapan tingkat pesanan, hitung setiap `order_id` yang cocok satu kali. Okupansi dan limbah dihitung pada tingkat cabang dan tanggal. Stok dicatat per bahan, sehingga kategori bahan tersedia untuk analisis inventaris.

| KPI | Cara menghitung | Nilai seluruh periode |
|---|---|---:|
| Total Revenue | Jumlah `revenue_idr` pesanan selesai | Rp206.751.000 |
| Total Orders | Jumlah `order_id` unik dari semua status | 2.125 |
| Avg. Preparation Time | Rata-rata `prep_minutes` pesanan selesai | 23,89 menit |
| Delayed Orders | Pesanan selesai dengan `prep_minutes > prep_sla_minutes` | 777 dari 2.056 (37,79%) |
| Occupancy Rate | Total menit penggunaan meja dibagi total menit meja tersedia selama jam buka | 15,90% |
| Food Profit Margin | (Omzet − biaya bahan terjual) ÷ omzet | 55,18% |
| Food Waste | Jumlah `waste_g` ÷ 1.000 | 51,904 kg |

Margin tersebut mengukur omzet setelah biaya bahan yang terjual. Gaji, sewa, limbah bahan, pajak, dan biaya lain berada di luar rumus ini.

Contoh pemicu insight yang bisa diuji pada dataset ini mencakup persentase pesanan terlambat di atas 10%, margin menu di bawah 25%, saldo akhir di bawah batas pemesanan ulang, dan persentase limbah harian per bahan di atas 10% dari total pemakaian dan limbah bahan tersebut. Dashboard menampilkan saldo akhir pada tanggal terakhir yang dipilih.

## Sumber dan pembersihan

[Generator Python](generate_dataset.py) memakai NumPy dengan seed `61143`. Simulasi membentuk dua jam ramai, volume lebih tinggi saat akhir pekan, stasiun bakar lebih lambat di Cabang Pesisir, dan variasi harga, permintaan, serta limbah. Pemakaian bahan dihitung dari jumlah porsi terjual dikalikan resep. Ulasan diambil dari frasa sintetis yang dipilih berdasarkan waktu tunggu dan penilaian.

Folder `raw/` memuat data mentah dan folder `clean/` memuat data siap analisis. Pada dua tabel transaksi mentah, duplikasi, nilai kosong, format campuran, dan durasi tidak wajar sengaja disimulasikan. [Log pembersihan](cleaning_log.csv) mencatat 74 masalah serta cara penanganannya. Kolom kosong yang memang tidak berlaku dipertahankan.

Dari root proyek, jalankan perintah berikut untuk membuat ulang CSV. Perintah ini menulis ulang CSV hasil generasi dan log pembersihan.

```text
python data/generate_dataset.py
```

Pemeriksaan data mencakup keunikan kunci, relasi antartabel, rekonsiliasi omzet dan biaya bahan, serta keseimbangan saldo stok.
