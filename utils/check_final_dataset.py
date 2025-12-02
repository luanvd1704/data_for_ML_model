"""
Check HPG_final_dataset.xlsx for anomalies
"""
import pandas as pd
import numpy as np

print("="*80)
print("CHECKING HPG_final_dataset.xlsx FOR ANOMALIES")
print("="*80)

# Load data
df = pd.read_excel('stock_data/HPG_final_dataset.xlsx')
df['date'] = pd.to_datetime(df['date'])

# Basic info
print(f"\n1. BASIC INFO")
print(f"   Shape: {df.shape[0]} rows × {df.shape[1]} columns")
print(f"   Date range: {df['date'].min()} to {df['date'].max()}")
print(f"   Total days: {(df['date'].max() - df['date'].min()).days}")

# Check for duplicates
print(f"\n2. DUPLICATE CHECK")
dup_dates = df['date'].duplicated().sum()
print(f"   Duplicate dates: {dup_dates}")
if dup_dates > 0:
    print(f"   ⚠️ WARNING: Found {dup_dates} duplicate dates!")
    print(f"   Duplicated dates:")
    print(df[df['date'].duplicated(keep=False)]['date'].value_counts())

# Check date gaps
print(f"\n3. DATE CONTINUITY CHECK")
df_sorted = df.sort_values('date').reset_index(drop=True)
date_diffs = df_sorted['date'].diff().dt.days.dropna()
large_gaps = date_diffs[date_diffs > 7]  # More than a week
if len(large_gaps) > 0:
    print(f"   ⚠️ Found {len(large_gaps)} date gaps > 7 days:")
    for idx in large_gaps.index[:5]:  # Show first 5
        prev_date = df_sorted.loc[idx-1, 'date']
        curr_date = df_sorted.loc[idx, 'date']
        gap = (curr_date - prev_date).days
        print(f"   - Gap of {gap} days: {prev_date.date()} to {curr_date.date()}")
    if len(large_gaps) > 5:
        print(f"   ... and {len(large_gaps)-5} more")
else:
    print(f"   ✓ No large date gaps found")

# Missing values
print(f"\n4. MISSING VALUES")
missing = df.isnull().sum()
missing_pct = (missing / len(df) * 100).round(2)
has_missing = missing[missing > 0].sort_values(ascending=False)

if len(has_missing) > 0:
    print(f"   Found {len(has_missing)} columns with missing values:")
    for col, count in has_missing.head(10).items():
        pct = missing_pct[col]
        print(f"   - {col}: {count} ({pct}%)")
    if len(has_missing) > 10:
        print(f"   ... and {len(has_missing)-10} more columns")
else:
    print(f"   ✓ No missing values found!")

# Check for infinite values
print(f"\n5. INFINITE VALUES CHECK")
numeric_cols = df.select_dtypes(include=[np.number]).columns
inf_cols = []
for col in numeric_cols:
    if np.isinf(df[col]).any():
        inf_count = np.isinf(df[col]).sum()
        inf_cols.append((col, inf_count))

if len(inf_cols) > 0:
    print(f"   ⚠️ Found infinite values in {len(inf_cols)} columns:")
    for col, count in inf_cols[:10]:
        print(f"   - {col}: {count} infinite values")
else:
    print(f"   ✓ No infinite values found")

# Check for extreme outliers in key columns
print(f"\n6. OUTLIER CHECK (Key Columns)")
key_cols = ['close', 'volume', 'china_hrc_usd', 'vn_pmi']
existing_key_cols = [c for c in key_cols if c in df.columns]

for col in existing_key_cols:
    values = df[col].dropna()
    if len(values) > 0:
        q1 = values.quantile(0.25)
        q3 = values.quantile(0.75)
        iqr = q3 - q1
        lower_bound = q1 - 3 * iqr
        upper_bound = q3 + 3 * iqr

        outliers = values[(values < lower_bound) | (values > upper_bound)]
        if len(outliers) > 0:
            print(f"\n   {col}:")
            print(f"   - Range: {values.min():.2f} to {values.max():.2f}")
            print(f"   - Outliers: {len(outliers)} ({len(outliers)/len(values)*100:.1f}%)")
            if len(outliers) <= 5:
                print(f"   - Values: {outliers.tolist()}")
        else:
            print(f"\n   {col}: ✓ No extreme outliers")

# Check for negative values where they shouldn't be
print(f"\n7. NEGATIVE VALUES CHECK")
positive_cols = ['close', 'high', 'low', 'open', 'volume', 'china_hrc_usd', 'vn_pmi']
existing_pos_cols = [c for c in positive_cols if c in df.columns]

negative_found = []
for col in existing_pos_cols:
    neg_count = (df[col] < 0).sum()
    if neg_count > 0:
        negative_found.append((col, neg_count))

if len(negative_found) > 0:
    print(f"   ⚠️ Found negative values in {len(negative_found)} columns:")
    for col, count in negative_found:
        print(f"   - {col}: {count} negative values")
else:
    print(f"   ✓ No unexpected negative values")

# Check for zero volumes
print(f"\n8. ZERO VOLUME CHECK")
if 'volume' in df.columns:
    zero_vol = (df['volume'] == 0).sum()
    if zero_vol > 0:
        print(f"   ⚠️ Found {zero_vol} days with zero volume ({zero_vol/len(df)*100:.1f}%)")
    else:
        print(f"   ✓ No zero volume days")

# Data type check
print(f"\n9. DATA TYPES")
print(f"   Numeric columns: {len(df.select_dtypes(include=[np.number]).columns)}")
print(f"   Object columns: {len(df.select_dtypes(include=['object']).columns)}")
print(f"   Datetime columns: {len(df.select_dtypes(include=['datetime64']).columns)}")

# Column groups
print(f"\n10. COLUMN GROUPS")
hpg_cols = [c for c in df.columns if not any(x in c.lower() for x in ['china', 'pmi', 'raw_'])]
china_cols = [c for c in df.columns if 'china' in c.lower()]
pmi_cols = [c for c in df.columns if 'pmi' in c.lower()]
raw_cols = [c for c in df.columns if c.startswith('raw_')]

print(f"   HPG stock features: {len(hpg_cols)}")
print(f"   China HRC features: {len(china_cols)}")
print(f"   PMI features: {len(pmi_cols)}")
print(f"   Raw material features: {len(raw_cols)}")

# Summary statistics for key columns
print(f"\n11. SUMMARY STATISTICS (Key Columns)")
summary_cols = ['close', 'volume', 'return', 'china_hrc_usd', 'vn_pmi']
existing_summary = [c for c in summary_cols if c in df.columns]

if len(existing_summary) > 0:
    print(df[existing_summary].describe().to_string())

print(f"\n{'='*80}")
print("CHECK COMPLETED")
print(f"{'='*80}\n")
