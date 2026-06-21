# Automated Sales Report with AI Analysis

## Overview
An automated Python pipeline that reads sales data, 
generates visualizations, performs AI-powered analysis, 
and sends a formatted HTML email report — all in one click.

## Business Value
- Eliminates manual report creation (saves 2-3 hours/week)
- AI-generated insights highlight trends and anomalies
- Consistent report format every time
- Scalable to any dataset size

## How It Works


# CSV Data → Pandas Processing → Matplotlib Charts →
# OpenAI Analysis → HTML Email Report

## Tech Stack
- Python 3.12
- Pandas — data processing
- Matplotlib — chart generation
- OpenAI API (GPT-4o mini) — AI analysis
- SMTP/Gmail — automated email delivery

## Setup
1. Clone this repository
2. Install dependencies:

# pip install pandas matplotlib openai python-dotenv
3. Copy `.env.example` to `.env` and fill in your credentials
4. Run the pipeline:


# python src/laporan_email.py

## Sample Output
- Automated HTML email with embedded charts
- Color-coded performance table (achieved vs not achieved)
- AI-generated executive summary with recommendations

## Skills Demonstrated
- Python automation
- Data pipeline design
- AI/LLM integration
- Data visualization
- Email automation