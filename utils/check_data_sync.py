"""
Check date ranges of all data sources
"""
import pandas as pd
import numpy as np

print("="*80)
print("CHECKING DATE RANGES OF ALL DATA SOURCES")
print("="*80)

# 1. HPG Final Dataset
print("\n1. HPG FINAL DATASET")
hpg_final = pd.read_excel('stock_data/HPG_final_dataset.xlsx')
hpg_final['date'] = pd.to_datetime(hpg_final['date'])
print(f"   Date range: {hpg_final['date'].min()} to {hpg_final['date'].max()}")
print(f"   Total rows: {len(hpg_final)}")
print(f"   Total days: {(hpg_final['date'].max() - hpg_final['date'].min()).days}")

# 2. China HRC Steel Prices
print("\n2. CHINA HRC STEEL PRICES (china_hrc_domestic_prices.csv)")
china_df = pd.read_csv('china_hrc_domestic_prices.csv')
china_df['date'] = pd.to_datetime(china_df['date'])
print(f"   Date range: {china_df['date'].min()} to {china_df['date'].max()}")
print(f"   Total rows: {len(china_df)}")
print(f"   Total days: {(china_df['date'].max() - china_df['date'].min()).days}")

# 3. Vietnam PMI
print("\n3. VIETNAM PMI (vietnam_pmi_2022_2025 (1).csv)")
pmi_df = pd.read_csv('vietnam_pmi_2022_2025 (1).csv')
pmi_df['Date'] = pd.to_datetime(pmi_df['Date'], format='%Y-%m')
print(f"   Date range: {pmi_df['Date'].min()} to {pmi_df['Date'].max()}")
print(f"   Total rows: {len(pmi_df)}")
print(f"   Frequency: Monthly")

# 4. Raw Materials
print("\n4. RAW MATERIALS (gia_nguyen_lieu (1).xlsx)")
try:
    raw_df = pd.read_excel('gia_nguyen_lieu (1).xlsx')

    # Find date column
    date_col = None
    for col in raw_df.columns:
        col_lower = str(col).lower()
        if 'date' in col_lower or 'ng' in col_lower or 'time' in col_lower or 'thang' in col_lower:
            date_col = col
            break

    if date_col:
        raw_df[date_col] = pd.to_datetime(raw_df[date_col], errors='coerce')
        raw_df = raw_df.dropna(subset=[date_col])
        print(f"   Date range: {raw_df[date_col].min()} to {raw_df[date_col].max()}")
        print(f"   Total rows: {len(raw_df)}")

        # Check frequency
        diffs = raw_df[date_col].sort_values().diff().dt.days.dropna()
        print(f"   Average interval: {diffs.mean():.1f} days")
        if diffs.mean() > 25:
            print(f"   Frequency: Monthly")
        else:
            print(f"   Frequency: Daily/Weekly")
    else:
        print("   ERROR: No date column found!")
except Exception as e:
    print(f"   ERROR: {str(e)[:100]}")

# 5. Check Coverage
print("\n" + "="*80)
print("DATE COVERAGE ANALYSIS")
print("="*80)

hpg_start = hpg_final['date'].min()
hpg_end = hpg_final['date'].max()

print(f"\nHPG data period: {hpg_start.date()} to {hpg_end.date()}")

# China HRC coverage
china_start = china_df['date'].min()
china_end = china_df['date'].max()
china_before_hpg = (hpg_start - china_start).days
china_after_hpg = (china_end - hpg_end).days

print(f"\nChina HRC:")
print(f"  Period: {china_start.date()} to {china_end.date()}")
if china_start > hpg_start:
    print(f"  ⚠️ Starts {(china_start - hpg_start).days} days AFTER HPG data starts")
elif china_before_hpg > 0:
    print(f"  ✓ Starts {china_before_hpg} days before HPG data")
else:
    print(f"  ✓ Starts on same day as HPG data")

if china_end < hpg_end:
    print(f"  ⚠️ Ends {(hpg_end - china_end).days} days BEFORE HPG data ends")
elif china_after_hpg > 0:
    print(f"  ✓ Ends {china_after_hpg} days after HPG data")
else:
    print(f"  ✓ Ends on same day as HPG data")

# PMI coverage
pmi_start = pmi_df['Date'].min()
pmi_end = pmi_df['Date'].max()

print(f"\nVietnam PMI:")
print(f"  Period: {pmi_start.date()} to {pmi_end.date()}")
if pmi_start > hpg_start:
    months_diff = ((pmi_start.year - hpg_start.year) * 12 + pmi_start.month - hpg_start.month)
    print(f"  ⚠️ Starts {months_diff} months AFTER HPG data starts")
elif pmi_start < hpg_start:
    months_diff = ((hpg_start.year - pmi_start.year) * 12 + hpg_start.month - pmi_start.month)
    print(f"  ✓ Starts {months_diff} months before HPG data")

if pmi_end < hpg_end:
    months_diff = ((hpg_end.year - pmi_end.year) * 12 + hpg_end.month - pmi_end.month)
    print(f"  ⚠️ Ends {months_diff} months BEFORE HPG data ends")
elif pmi_end > hpg_end:
    months_diff = ((pmi_end.year - hpg_end.year) * 12 + pmi_end.month - hpg_end.month)
    print(f"  ✓ Ends {months_diff} months after HPG data")

# Raw materials coverage
if date_col:
    raw_start = raw_df[date_col].min()
    raw_end = raw_df[date_col].max()

    print(f"\nRaw Materials:")
    print(f"  Period: {raw_start.date()} to {raw_end.date()}")
    if raw_start > hpg_start:
        months_diff = ((raw_start.year - hpg_start.year) * 12 + raw_start.month - hpg_start.month)
        print(f"  ⚠️ Starts {months_diff} months AFTER HPG data starts")

    if raw_end < hpg_end:
        months_diff = ((hpg_end.year - raw_end.year) * 12 + hpg_end.month - raw_end.month)
        print(f"  ⚠️ Ends {months_diff} months BEFORE HPG data ends")

# Check missing data in final dataset
print("\n" + "="*80)
print("MISSING DATA IN FINAL DATASET")
print("="*80)

china_cols = [c for c in hpg_final.columns if 'china' in c.lower()]
pmi_cols = [c for c in hpg_final.columns if 'pmi' in c.lower()]
raw_cols = [c for c in hpg_final.columns if c.startswith('raw_')]

print(f"\nChina HRC columns: {len(china_cols)}")
for col in china_cols:
    missing = hpg_final[col].isnull().sum()
    missing_pct = missing / len(hpg_final) * 100
    if missing > 0:
        print(f"  {col}: {missing} missing ({missing_pct:.1f}%)")
        # Show date range of available data
        available = hpg_final[hpg_final[col].notnull()]
        if len(available) > 0:
            print(f"    Available from: {available['date'].min().date()} to {available['date'].max().date()}")

print(f"\nPMI columns: {len(pmi_cols)}")
for col in pmi_cols:
    missing = hpg_final[col].isnull().sum()
    missing_pct = missing / len(hpg_final) * 100
    if missing > 0:
        print(f"  {col}: {missing} missing ({missing_pct:.1f}%)")
        available = hpg_final[hpg_final[col].notnull()]
        if len(available) > 0:
            print(f"    Available from: {available['date'].min().date()} to {available['date'].max().date()}")

if len(raw_cols) > 0:
    print(f"\nRaw material columns: {len(raw_cols)}")
    # Show summary for first few columns
    for col in raw_cols[:3]:
        missing = hpg_final[col].isnull().sum()
        missing_pct = missing / len(hpg_final) * 100
        if missing > 0:
            print(f"  {col}: {missing} missing ({missing_pct:.1f}%)")
            available = hpg_final[hpg_final[col].notnull()]
            if len(available) > 0:
                print(f"    Available from: {available['date'].min().date()} to {available['date'].max().date()}")

print("\n" + "="*80)
print("CHECK COMPLETED")
print("="*80 + "\n")
