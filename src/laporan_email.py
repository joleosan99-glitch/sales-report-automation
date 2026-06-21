import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from openai import OpenAI
from dotenv import load_dotenv
import os
import smtplib
import base64
from io import BytesIO
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.image import MIMEImage

# Load environment
load_dotenv()
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

print("="*50)
print("LAPORAN EMAIL OTOMATIS")
print("="*50)

# ============================================
# STAGE 1: LOAD DAN OLAH DATA
# ============================================
print("\n[Stage 1] Memuat data...")
df = pd.read_csv("data_penjualan.csv")

df['Pencapaian_%'] = round((df['Revenue'] / df['Target_Revenue']) * 100, 1)
df['Status'] = df['Pencapaian_%'].apply(
    lambda x: 'Tercapai ✓' if x >= 100 else 'Belum Tercapai ✗'
)

revenue_bulanan = df.groupby('Bulan')['Revenue'].sum().reset_index()
revenue_kategori = df.groupby('Kategori')['Revenue'].sum().reset_index()
tidak_tercapai = df[df['Status'] == 'Belum Tercapai ✗']

print(f"Data dimuat: {len(df)} baris")

# ============================================
# STAGE 2: BUAT GRAFIK
# ============================================
print("\n[Stage 2] Membuat grafik...")

fig, axes = plt.subplots(1, 3, figsize=(18, 6))
fig.suptitle('Laporan Penjualan Bulanan', fontsize=16, fontweight='bold')

bulan_order = ['Januari', 'Februari', 'Maret']

# Grafik 1 - Bar chart revenue per bulan
revenue_plot = revenue_bulanan.set_index('Bulan').reindex(bulan_order)
bars = axes[0].bar(revenue_plot.index, revenue_plot['Revenue'],
                   color=['#4472C4', '#ED7D31', '#A9D18E'])
axes[0].set_title('Revenue per Bulan', fontweight='bold')
axes[0].set_xlabel('Bulan')
axes[0].set_ylabel('Revenue (Rp)')
axes[0].tick_params(axis='x', rotation=45)
for bar, val in zip(bars, revenue_plot['Revenue']):
    axes[0].text(bar.get_x() + bar.get_width()/2, bar.get_height() + 100000,
                f'Rp {val:,.0f}', ha='center', va='bottom', fontsize=8)

# Grafik 2 - Pie chart per kategori
axes[1].pie(revenue_kategori['Revenue'],
            labels=revenue_kategori['Kategori'],
            autopct='%1.1f%%',
            colors=['#4472C4', '#ED7D31', '#A9D18E'],
            startangle=90)
axes[1].set_title('Revenue per Kategori', fontweight='bold')

# Grafik 3 - Pencapaian target per produk
pencapaian = df.groupby('Produk')['Pencapaian_%'].mean().reset_index()
colors = ['#A9D18E' if x >= 100 else '#FF6B6B' 
          for x in pencapaian['Pencapaian_%']]
axes[2].barh(pencapaian['Produk'], pencapaian['Pencapaian_%'], color=colors)
axes[2].axvline(x=100, color='black', linestyle='--', linewidth=1, label='Target 100%')
axes[2].set_title('Rata-rata Pencapaian Target (%)', fontweight='bold')
axes[2].set_xlabel('Pencapaian (%)')
axes[2].legend()

plt.tight_layout()

# Simpan grafik ke memory (bukan file)
buffer = BytesIO()
plt.savefig(buffer, format='png', dpi=150, bbox_inches='tight')
buffer.seek(0)
grafik_bytes = buffer.getvalue()
grafik_base64 = base64.b64encode(grafik_bytes).decode()
plt.close()

print("Grafik berhasil dibuat!")

# ============================================
# STAGE 3: ANALISIS AI
# ============================================
print("\n[Stage 3] Analisis AI...")

data_untuk_ai = f"""
Revenue per bulan:
{revenue_bulanan.to_string(index=False)}

Revenue per kategori:
{revenue_kategori.to_string(index=False)}

Produk belum mencapai target:
{tidak_tercapai[['Bulan','Produk','Pencapaian_%']].to_string(index=False)}
"""

response = client.chat.completions.create(
    model="gpt-4o-mini",
    messages=[
        {
            "role": "system",
            "content": """Kamu adalah senior data analyst spesialis retail.
            Buat laporan ringkas untuk manajer dalam bahasa Indonesia.
            Format: 2 paragraf insight + 3 bullet rekomendasi.
            Maksimal 150 kata."""
        },
        {
            "role": "user",
            "content": f"Analisis data penjualan ini:\n{data_untuk_ai}"
        }
    ]
)

analisis_ai = response.choices[0].message.content
print("Analisis AI selesai!")

# ============================================
# STAGE 4: BUAT EMAIL HTML
# ============================================
print("\n[Stage 4] Menyusun email...")

# Buat tabel HTML dari dataframe
def df_to_html_table(df):
    rows = ""
    for _, row in df.iterrows():
        status_color = "#A9D18E" if "Tercapai ✓" in str(row['Status']) else "#FF6B6B"
        rows += f"""
        <tr>
            <td>{row['Bulan']}</td>
            <td>{row['Produk']}</td>
            <td>{row['Kategori']}</td>
            <td>{row['Jumlah_Terjual']}</td>
            <td>Rp {row['Revenue']:,}</td>
            <td>Rp {row['Target_Revenue']:,}</td>
            <td>{row['Pencapaian_%']}%</td>
            <td style="background-color:{status_color}; 
                font-weight:bold;">{row['Status']}</td>
        </tr>"""
    return rows

html_content = f"""
<html>
<head>
<style>
    body {{ font-family: Arial, sans-serif; margin: 20px; }}
    h1 {{ color: #4472C4; }}
    h2 {{ color: #333; border-bottom: 2px solid #4472C4; padding-bottom: 5px; }}
    table {{ border-collapse: collapse; width: 100%; margin: 15px 0; }}
    th {{ background-color: #4472C4; color: white; padding: 10px; text-align: left; }}
    td {{ padding: 8px; border: 1px solid #ddd; }}
    tr:nth-child(even) {{ background-color: #f9f9f9; }}
    .insight {{ background-color: #EBF3FB; padding: 15px; 
                border-left: 4px solid #4472C4; margin: 15px 0; }}
    .footer {{ color: #888; font-size: 12px; margin-top: 30px; }}
</style>
</head>
<body>

<h1>📊 Laporan Penjualan Bulanan</h1>
<p>Laporan otomatis generated by Python + AI</p>

<h2>📈 Grafik Penjualan</h2>
<img src="data:image/png;base64,{grafik_base64}" 
     style="width:100%; max-width:900px;">

<h2>📋 Detail Data Penjualan</h2>
<table>
    <tr>
        <th>Bulan</th>
        <th>Produk</th>
        <th>Kategori</th>
        <th>Qty</th>
        <th>Revenue</th>
        <th>Target</th>
        <th>Pencapaian</th>
        <th>Status</th>
    </tr>
    {df_to_html_table(df)}
</table>

<h2>🤖 Analisis AI</h2>
<div class="insight">
    {analisis_ai.replace(chr(10), '<br>')}
</div>

<div class="footer">
    <p>Laporan ini dibuat otomatis oleh sistem AI Automation</p>
</div>

</body>
</html>
"""

# ============================================
# STAGE 5: KIRIM EMAIL
# ============================================
print("\n[Stage 5] Mengirim email...")

gmail_user = os.getenv("GMAIL_USER")
gmail_password = os.getenv("GMAIL_PASSWORD")
email_to = os.getenv("EMAIL_TO")

msg = MIMEMultipart("alternative")
msg["Subject"] = "📊 Laporan Penjualan Bulanan - Auto Generated"
msg["From"] = gmail_user
msg["To"] = email_to
msg.attach(MIMEText(html_content, "html"))

try:
    server = smtplib.SMTP_SSL("smtp.gmail.com", 465)
    server.login(gmail_user, gmail_password)
    server.sendmail(gmail_user, email_to, msg.as_string())
    server.quit()
    print("Email berhasil terkirim!")
except Exception as e:
    print(f"Error: {e}")

print("\n" + "="*50)
print("SELESAI! Laporan terkirim ke email.")
print("="*50)

def run_pipeline():
    """Main function to run the complete pipeline."""
    pass  # Semua kode yang sudah ada tetap di sini

if __name__ == "__main__":
    run_pipeline()