"""
Automated Sales Report Pipeline v2
====================================
Versi production dengan error handling dan logging.
"""

import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from openai import OpenAI
from dotenv import load_dotenv
import os
import smtplib
import logging
import base64
from io import BytesIO
from datetime import datetime
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.image import MIMEImage

# ============================================
# SETUP LOGGING
# ============================================
def setup_logging():
    """Setup logging ke file dan terminal sekaligus."""
    
    # Buat folder logs kalau belum ada
    log_dir = "../logs"
    os.makedirs(log_dir, exist_ok=True)
    
    # Nama file log berdasarkan tanggal
    log_file = f"{log_dir}/pipeline_{datetime.now().strftime('%Y%m%d')}.log"
    
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s [%(levelname)s] %(message)s',
        handlers=[
            logging.FileHandler(log_file, encoding='utf-8'),
            logging.StreamHandler()  # Tampil di terminal juga
        ]
    )
    return logging.getLogger(__name__)

logger = setup_logging()

# ============================================
# VALIDASI ENVIRONMENT
# ============================================
def validasi_environment():
    """Cek semua environment variables tersedia."""
    logger.info("Validasi environment variables...")
    
    required_vars = [
        "OPENAI_API_KEY",
        "GMAIL_USER", 
        "GMAIL_PASSWORD",
        "EMAIL_TO"
    ]
    
    missing = []
    for var in required_vars:
        if not os.getenv(var):
            missing.append(var)
    
    if missing:
        raise ValueError(f"Environment variables tidak ditemukan: {missing}")
    
    logger.info("Semua environment variables OK")

# ============================================
# LOAD DATA
# ============================================
def load_data(filepath):
    """Load dan validasi data CSV."""
    logger.info(f"Memuat data dari: {filepath}")
    
    # Cek file ada
    if not os.path.exists(filepath):
        raise FileNotFoundError(f"File tidak ditemukan: {filepath}")
    
    df = pd.read_csv(filepath)
    
    # Validasi kolom yang dibutuhkan
    required_columns = ['Bulan', 'Produk', 'Kategori', 
                       'Jumlah_Terjual', 'Revenue', 'Target_Revenue']
    missing_cols = [col for col in required_columns if col not in df.columns]
    
    if missing_cols:
        raise ValueError(f"Kolom tidak ditemukan di CSV: {missing_cols}")
    
    # Validasi data tidak kosong
    if len(df) == 0:
        raise ValueError("File CSV kosong — tidak ada data untuk diproses")
    
    logger.info(f"Data berhasil dimuat: {len(df)} baris, {len(df.columns)} kolom")
    return df

# ============================================
# PROSES DATA
# ============================================
def proses_data(df):
    """Hitung KPI dan tambah kolom kalkulasi."""
    logger.info("Memproses data...")
    
    df['Pencapaian_%'] = round(
        (df['Revenue'] / df['Target_Revenue']) * 100, 1
    )
    df['Status'] = df['Pencapaian_%'].apply(
        lambda x: 'Tercapai ✓' if x >= 100 else 'Belum Tercapai ✗'
    )
    
    revenue_bulanan = df.groupby('Bulan')['Revenue'].sum().reset_index()
    revenue_kategori = df.groupby('Kategori')['Revenue'].sum().reset_index()
    tidak_tercapai = df[df['Status'] == 'Belum Tercapai ✗']
    
    logger.info(f"Produk tidak mencapai target: {len(tidak_tercapai)} item")
    return df, revenue_bulanan, revenue_kategori, tidak_tercapai

# ============================================
# BUAT GRAFIK
# ============================================
def buat_grafik(df, revenue_bulanan, revenue_kategori):
    """Generate grafik dan return sebagai bytes."""
    logger.info("Membuat grafik...")
    
    try:
        fig, axes = plt.subplots(1, 3, figsize=(18, 6))
        fig.suptitle('Laporan Penjualan Bulanan', 
                    fontsize=16, fontweight='bold')

        bulan_order = ['Januari', 'Februari', 'Maret']
        revenue_plot = revenue_bulanan.set_index('Bulan').reindex(bulan_order)

        # Grafik 1 - Bar chart revenue per bulan
        bars = axes[0].bar(
            revenue_plot.index, 
            revenue_plot['Revenue'],
            color=['#4472C4', '#ED7D31', '#A9D18E']
        )
        axes[0].set_title('Revenue per Bulan', fontweight='bold')
        axes[0].set_xlabel('Bulan')
        axes[0].set_ylabel('Revenue (Rp)')
        axes[0].tick_params(axis='x', rotation=45)
        for bar, val in zip(bars, revenue_plot['Revenue']):
            axes[0].text(
                bar.get_x() + bar.get_width()/2,
                bar.get_height() + 100000,
                f'Rp {val:,.0f}', 
                ha='center', va='bottom', fontsize=8
            )

        # Grafik 2 - Pie chart per kategori
        axes[1].pie(
            revenue_kategori['Revenue'],
            labels=revenue_kategori['Kategori'],
            autopct='%1.1f%%',
            colors=['#4472C4', '#ED7D31', '#A9D18E'],
            startangle=90
        )
        axes[1].set_title('Revenue per Kategori', fontweight='bold')

        # Grafik 3 - Pencapaian target
        pencapaian = df.groupby('Produk')['Pencapaian_%'].mean().reset_index()
        colors = ['#A9D18E' if x >= 100 else '#FF6B6B' 
                 for x in pencapaian['Pencapaian_%']]
        axes[2].barh(pencapaian['Produk'], 
                    pencapaian['Pencapaian_%'], color=colors)
        axes[2].axvline(x=100, color='black', 
                       linestyle='--', linewidth=1, label='Target 100%')
        axes[2].set_title('Pencapaian Target (%)', fontweight='bold')
        axes[2].legend()

        plt.tight_layout()

        buffer = BytesIO()
        plt.savefig(buffer, format='png', dpi=150, bbox_inches='tight')
        buffer.seek(0)
        grafik_bytes = buffer.getvalue()
        plt.close()

        logger.info("Grafik berhasil dibuat")
        return grafik_bytes

    except Exception as e:
        logger.error(f"Gagal membuat grafik: {e}")
        raise

# ============================================
# ANALISIS AI
# ============================================
def analisis_ai(client, df, revenue_bulanan, 
                revenue_kategori, tidak_tercapai):
    """Kirim data ke OpenAI untuk analisis."""
    logger.info("Mengirim data ke AI untuk analisis...")
    
    try:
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
                    "content": f"Analisis data penjualan:\n{data_untuk_ai}"
                }
            ]
        )
        
        hasil = response.choices[0].message.content
        logger.info("Analisis AI selesai")
        return hasil
        
    except Exception as e:
        logger.error(f"Gagal analisis AI: {e}")
        # Fallback kalau AI gagal — tetap kirim laporan tanpa analisis AI
        return "Analisis AI tidak tersedia saat ini. Silakan review data secara manual."

# ============================================
# KIRIM EMAIL
# ============================================
def kirim_email(gmail_user, gmail_password, email_to, 
                df, analisis, grafik_bytes):
    """Buat dan kirim email HTML dengan grafik attachment."""
    logger.info(f"Mengirim email ke: {email_to}")
    
    # Buat tabel HTML
    rows = ""
    for _, row in df.iterrows():
        status_color = "#A9D18E" if "✓" in str(row['Status']) else "#FF6B6B"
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

    html_content = f"""
<html>
<head>
<style>
    body {{ font-family: Arial, sans-serif; margin: 20px; }}
    h1 {{ color: #4472C4; }}
    h2 {{ color: #333; border-bottom: 2px solid #4472C4; 
          padding-bottom: 5px; }}
    table {{ border-collapse: collapse; width: 100%; margin: 15px 0; }}
    th {{ background-color: #4472C4; color: white; 
          padding: 10px; text-align: left; }}
    td {{ padding: 8px; border: 1px solid #ddd; }}
    tr:nth-child(even) {{ background-color: #f9f9f9; }}
    .insight {{ background-color: #EBF3FB; padding: 15px;
                border-left: 4px solid #4472C4; margin: 15px 0; }}
    .footer {{ color: #888; font-size: 12px; margin-top: 30px; }}
</style>
</head>
<body>
<h1>📊 Laporan Penjualan Bulanan</h1>
<p>Generated: {datetime.now().strftime('%d %B %Y, %H:%M')}</p>

<h2>📎 Grafik Penjualan</h2>
<p><i>Grafik terlampir sebagai attachment</i></p>

<h2>📋 Detail Data Penjualan</h2>
<table>
    <tr>
        <th>Bulan</th><th>Produk</th><th>Kategori</th>
        <th>Qty</th><th>Revenue</th><th>Target</th>
        <th>Pencapaian</th><th>Status</th>
    </tr>
    {rows}
</table>

<h2>🤖 Analisis AI</h2>
<div class="insight">
    {analisis.replace(chr(10), '<br>')}
</div>

<div class="footer">
    <p>Laporan otomatis — Pipeline v2 dengan error handling</p>
</div>
</body>
</html>"""

    try:
        msg = MIMEMultipart("mixed")
        msg["Subject"] = f"📊 Laporan Penjualan - {datetime.now().strftime('%d %B %Y')}"
        msg["From"] = gmail_user
        msg["To"] = email_to
        msg.attach(MIMEText(html_content, "html"))

        # Attach grafik
        attachment = MIMEImage(grafik_bytes)
        attachment.add_header(
            'Content-Disposition', 'attachment',
            filename=f'grafik_{datetime.now().strftime("%Y%m%d")}.png'
        )
        msg.attach(attachment)

        server = smtplib.SMTP_SSL("smtp.gmail.com", 465)
        server.login(gmail_user, gmail_password)
        server.sendmail(gmail_user, email_to, msg.as_string())
        server.quit()
        
        logger.info("Email berhasil terkirim!")
        
    except smtplib.SMTPAuthenticationError:
        logger.error("Gmail authentication gagal — cek GMAIL_USER dan GMAIL_PASSWORD")
        raise
    except smtplib.SMTPException as e:
        logger.error(f"Gagal kirim email: {e}")
        raise

# ============================================
# MAIN PIPELINE
# ============================================
def run_pipeline():
    """Jalankan pipeline lengkap dengan error handling."""
    
    start_time = datetime.now()
    logger.info("="*50)
    logger.info("PIPELINE DIMULAI")
    logger.info("="*50)
    
    try:
        # Load environment
        load_dotenv()
        validasi_environment()
        
        # Setup OpenAI client
        client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
        
        # Jalankan pipeline
        df = load_data("../data/data_penjualan.csv")
        df, rev_bulanan, rev_kategori, tidak_tercapai = proses_data(df)
        grafik = buat_grafik(df, rev_bulanan, rev_kategori)
        analisis = analisis_ai(client, df, rev_bulanan, 
                              rev_kategori, tidak_tercapai)
        kirim_email(
            os.getenv("GMAIL_USER"),
            os.getenv("GMAIL_PASSWORD"),
            os.getenv("EMAIL_TO"),
            df, analisis, grafik
        )
        
        duration = (datetime.now() - start_time).seconds
        logger.info(f"PIPELINE SELESAI dalam {duration} detik")
        logger.info("="*50)
        
    except FileNotFoundError as e:
        logger.error(f"FILE ERROR: {e}")
    except ValueError as e:
        logger.error(f"DATA ERROR: {e}")
    except Exception as e:
        logger.error(f"UNEXPECTED ERROR: {e}")
        raise

if __name__ == "__main__":
    run_pipeline()