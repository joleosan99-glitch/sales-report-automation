"""
Automated Sales Report Pipeline
================================
Jalankan file ini untuk generate dan kirim laporan otomatis.

Usage:
    python main.py

Output:
    - Email laporan terkirim ke EMAIL_TO
    - grafik_penjualan.png tersimpan di output/
    - hasil_analisis.txt tersimpan di output/
"""

import os
import sys

# Pastikan path benar
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

def main():
    print("Starting Automated Sales Report Pipeline...")
    print("="*50)
    
    # Import dan jalankan pipeline
    from laporan_email import run_pipeline
    run_pipeline()
    
    print("="*50)
    print("Pipeline completed successfully!")

if __name__ == "__main__":
    main()