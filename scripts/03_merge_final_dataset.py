"""
Merge HPG features with macro/industry indicators
to create the final complete dataset
"""

import pandas as pd
import numpy as np
from datetime import datetime

print("="*80)
print("MERGING HPG FEATURES WITH MACRO INDICATORS")
print("="*80)

# =============================================================================
# 1. Load HPG Base Features
# =============================================================================
print("\n1. Loading HPG base features...")
hpg_df = pd.read_excel('../data/processed/HPG_complete_features.xlsx')
hpg_df['date'] = pd.to_datetime(hpg_df['date'])
print(f"   HPG shape: {hpg_df.shape}")
print(f"   Date range: {hpg_df['date'].min()} to {hpg_df['date'].max()}")

# =============================================================================
# 2. Load and Process China HRC Steel Prices
# =============================================================================
print("\n2. Loading China HRC steel prices...")
china_df = pd.read_csv('../data/raw/china_hrc_prices.csv')
china_df['date'] = pd.to_datetime(china_df['date'])

# Select relevant columns
china_df = china_df[['date', 'close_usd', 'volume']].copy()
china_df = china_df.rename(columns={
    'close_usd': 'china_hrc_usd',
    'volume': 'china_hrc_volume'
})

print(f"   China HRC shape: {china_df.shape}")
print(f"   Date range: {china_df['date'].min()} to {china_df['date'].max()}")

# =============================================================================
# 3. Load and Process Vietnam PMI
# =============================================================================
print("\n3. Loading Vietnam PMI...")
pmi_df = pd.read_csv('../data/raw/vietnam_pmi.csv')

# Convert Date column (format: 2022-01) to datetime
pmi_df['year_month'] = pd.to_datetime(pmi_df['Date'], format='%Y-%m')
pmi_df = pmi_df[['year_month', 'PMI']].copy()
pmi_df = pmi_df.rename(columns={'PMI': 'vn_pmi'})

print(f"   PMI shape: {pmi_df.shape}")
print(f"   Date range: {pmi_df['year_month'].min()} to {pmi_df['year_month'].max()}")

# =============================================================================
# 4. Load and Process Raw Material Prices
# =============================================================================
print("\n4. Loading raw material prices...")
try:
    raw_df = pd.read_excel('../data/raw/raw_materials.xlsx')
    print(f"   Raw materials shape: {raw_df.shape}")
    print(f"   Columns: {len(raw_df.columns)} columns")

    # Try to find date column
    date_col = None
    for col in raw_df.columns:
        col_lower = str(col).lower()
        if 'date' in col_lower or 'ng' in col_lower or 'time' in col_lower or 'thang' in col_lower:
            date_col = col
            break

    if date_col:
        raw_df[date_col] = pd.to_datetime(raw_df[date_col], errors='coerce')
        raw_df = raw_df.dropna(subset=[date_col])
        raw_df = raw_df.rename(columns={date_col: 'date'})
        print(f"   Date range: {raw_df['date'].min()} to {raw_df['date'].max()}")

        # Keep only numeric columns
        numeric_cols = raw_df.select_dtypes(include=[np.number]).columns.tolist()
        raw_df = raw_df[['date'] + numeric_cols].copy()

        # Rename columns to avoid conflicts
        rename_map = {}
        for col in numeric_cols:
            if col != 'date':
                # Use simple ASCII names to avoid encoding issues
                col_idx = numeric_cols.index(col)
                rename_map[col] = f'raw_mat_{col_idx}'
        raw_df = raw_df.rename(columns=rename_map)

        print(f"   Extracted {len(numeric_cols)} numeric columns")
        has_raw_materials = True
    else:
        print("   Warning: No date column found in raw materials, skipping...")
        has_raw_materials = False

except Exception as e:
    print(f"   Warning: Could not load raw materials: {str(e)[:100]}")
    has_raw_materials = False

# =============================================================================
# 5. Merge All Data
# =============================================================================
print("\n5. Merging all datasets...")

# Start with HPG
final_df = hpg_df.copy()
print(f"   Starting with HPG: {final_df.shape}")

# Merge China HRC (daily)
final_df = final_df.merge(china_df, on='date', how='left')
print(f"   After China HRC: {final_df.shape}")

# Merge Vietnam PMI (monthly - need to expand to daily)
final_df['year_month'] = final_df['date'].dt.to_period('M').dt.to_timestamp()
final_df = final_df.merge(pmi_df, on='year_month', how='left')
final_df = final_df.drop('year_month', axis=1)
print(f"   After Vietnam PMI: {final_df.shape}")

# Merge Raw Materials (if available)
if has_raw_materials:
    final_df = final_df.merge(raw_df, on='date', how='left')
    print(f"   After raw materials: {final_df.shape}")

# =============================================================================
# 6. Create Additional Features
# =============================================================================
print("\n6. Creating additional features...")

# China HRC return
final_df['china_hrc_ret'] = final_df['china_hrc_usd'].pct_change()

# PMI indicators
final_df['pmi_above_50'] = (final_df['vn_pmi'] > 50).astype(float)
final_df['pmi_change'] = final_df['vn_pmi'].diff()

print(f"   Created 3 additional features")

# =============================================================================
# 7. Handle Missing Values
# =============================================================================
print("\n7. Handling missing values...")

# Forward fill PMI (monthly to daily)
final_df['vn_pmi'] = final_df['vn_pmi'].ffill()
final_df['pmi_above_50'] = final_df['pmi_above_50'].ffill()
final_df['pmi_change'] = final_df['pmi_change'].fillna(0)

# Forward fill raw materials (monthly to daily)
if has_raw_materials:
    raw_cols = [c for c in final_df.columns if c.startswith('raw_mat_')]
    for col in raw_cols:
        final_df[col] = final_df[col].ffill()
    print(f"   Forward-filled {len(raw_cols)} raw material columns")

# Report missing data
missing_summary = final_df.isnull().sum()
missing_pct = (missing_summary / len(final_df) * 100).round(2)
high_missing = missing_pct[missing_pct > 10]

if len(high_missing) > 0:
    print("\n   Columns with >10% missing:")
    for col, pct in high_missing.items():
        print(f"   - {col}: {pct}%")

# =============================================================================
# 8. Save Final Dataset
# =============================================================================
print("\n8. Saving final dataset...")

output_file = '../data/final/HPG_final_dataset.xlsx'
final_df.to_excel(output_file, index=False, engine='openpyxl')

print(f"\n{'='*80}")
print("FINAL DATASET CREATED SUCCESSFULLY")
print(f"{'='*80}")
print(f"\nFile: {output_file}")
print(f"Shape: {final_df.shape[0]} rows × {final_df.shape[1]} columns")
print(f"Date range: {final_df['date'].min()} to {final_df['date'].max()}")
print(f"\nColumn groups:")
print(f"  - HPG stock features: 32")
print(f"  - China HRC: 3")
print(f"  - Vietnam PMI: 3")
if has_raw_materials:
    raw_cols = len([c for c in final_df.columns if c.startswith('raw_')])
    print(f"  - Raw materials: {raw_cols}")
print(f"\nTotal columns: {final_df.shape[1]}")
print(f"\nDataset ready for modeling!")
print(f"{'='*80}\n")
