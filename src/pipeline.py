import pandas as pd
import matplotlib.pyplot as plt
import matplotlib
matplotlib.use('Agg')  # Simpan grafik ke file, tidak popup
from openai import OpenAI
from dotenv import load_dotenv
import os

# Load API key
load_dotenv()
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

print("="*50)
print("PIPELINE ANALISIS DATA PENJUALAN")
print("="*50)

# ============================================
# STAGE 1: LOAD DAN BERSIHKAN DATA
# ============================================
print("\n[Stage 1] Memuat data...")
df = pd.read_csv("data_penjualan.csv")
print(f"Data berhasil dimuat: {len(df)} baris")

# Tambahkan kolom kalkulasi
df['Pencapaian_%'] = round((df['Revenue'] / df['Target_Revenue']) * 100, 1)
df['Status'] = df['Pencapaian_%'].apply(
    lambda x: 'Tercapai' if x >= 100 else 'Tidak Tercapai'
)

print("\nData setelah diolah:")
print(df.to_string(index=False))

# ============================================
# STAGE 2: ANALISIS DENGAN PANDAS
# ============================================
print("\n[Stage 2] Menganalisis data...")

# Total revenue per bulan
revenue_bulanan = df.groupby('Bulan')['Revenue'].sum().reset_index()
revenue_bulanan.columns = ['Bulan', 'Total_Revenue']

# Total revenue per kategori
revenue_kategori = df.groupby('Kategori')['Revenue'].sum().reset_index()

# Produk yang tidak mencapai target
tidak_tercapai = df[df['Status'] == 'Tidak Tercapai'][
    ['Bulan', 'Produk', 'Revenue', 'Target_Revenue', 'Pencapaian_%']
]

print(f"\nRevenue per bulan:")
print(revenue_bulanan.to_string(index=False))
print(f"\nProduk tidak mencapai target: {len(tidak_tercapai)} item")

# ============================================
# STAGE 3: BUAT GRAFIK OTOMATIS
# ============================================
print("\n[Stage 3] Membuat grafik...")

fig, axes = plt.subplots(1, 2, figsize=(14, 6))
fig.suptitle('Laporan Analisis Penjualan', fontsize=14, fontweight='bold')

# Grafik 1 - Revenue per bulan
bulan_order = ['Januari', 'Februari', 'Maret']
revenue_plot = revenue_bulanan.set_index('Bulan').reindex(bulan_order)
axes[0].bar(revenue_plot.index, revenue_plot['Total_Revenue'], 
            color=['#4472C4', '#ED7D31', '#A9D18E'])
axes[0].set_title('Total Revenue per Bulan')
axes[0].set_xlabel('Bulan')
axes[0].set_ylabel('Revenue (Rp)')
axes[0].tick_params(axis='x', rotation=45)

# Grafik 2 - Revenue per kategori
axes[1].pie(revenue_kategori['Revenue'], 
            labels=revenue_kategori['Kategori'],
            autopct='%1.1f%%',
            colors=['#4472C4', '#ED7D31', '#A9D18E'])
axes[1].set_title('Revenue per Kategori')

plt.tight_layout()
plt.savefig('grafik_penjualan.png', dpi=150, bbox_inches='tight')
print("Grafik disimpan: grafik_penjualan.png")

# ============================================
# STAGE 4: ANALISIS AI
# ============================================
print("\n[Stage 4] Analisis AI...")

data_untuk_ai = f"""
Data penjualan 3 bulan terakhir:

Revenue per bulan:
{revenue_bulanan.to_string(index=False)}

Revenue per kategori:
{revenue_kategori.to_string(index=False)}

Produk tidak mencapai target:
{tidak_tercapai.to_string(index=False)}
"""

response = client.chat.completions.create(
    model="gpt-4o-mini",
    messages=[
        {
            "role": "system",
            "content": """Kamu adalah senior data analyst spesialis retail. 
            Buat laporan ringkas maksimal 150 kata dalam bahasa Indonesia 
            untuk level manajer. Fokus pada insight actionable."""
        },
        {
            "role": "user",
            "content": f"Analisis data berikut dan berikan 3 rekomendasi utama:\n{data_untuk_ai}"
        }
    ]
)

analisis_ai = response.choices[0].message.content

print("\nHasil Analisis AI:")
print(analisis_ai)

# ============================================
# STAGE 5: SIMPAN SEMUA OUTPUT
# ============================================
print("\n[Stage 5] Menyimpan output...")

with open("hasil_analisis.txt", "w", encoding="utf-8") as f:
    f.write("LAPORAN ANALISIS PENJUALAN\n")
    f.write("="*50 + "\n\n")
    f.write("REVENUE PER BULAN:\n")
    f.write(revenue_bulanan.to_string(index=False))
    f.write("\n\nREVENUE PER KATEGORI:\n")
    f.write(revenue_kategori.to_string(index=False))
    f.write("\n\nPRODUK TIDAK MENCAPAI TARGET:\n")
    f.write(tidak_tercapai.to_string(index=False))
    f.write("\n\nANALISIS AI:\n")
    f.write(analisis_ai)

print("Laporan disimpan: hasil_analisis.txt")
print("\n" + "="*50)
print("PIPELINE SELESAI!")
print("Output yang dihasilkan:")
print("1. grafik_penjualan.png")
print("2. hasil_analisis.txt")
print("="*50)