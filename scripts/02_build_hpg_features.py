# -*- coding: utf-8 -*-
"""
build_complete_features.py

Tổng hợp features từ VNSTOCK + XNOAPI cho cổ phiếu Việt Nam
- 32 features hoàn chỉnh
- Hỗ trợ multi-symbol
- Hỗ trợ incremental update

Usage:
    python build_complete_features.py --mode full
    python build_complete_features.py --mode update
    python build_complete_features.py --mode add --symbol VCB
"""

import datetime as dt
import json
import os
import sys
import argparse
from pathlib import Path
from typing import List, Optional, Dict

import numpy as np
import pandas as pd
from vnstock import Vnstock
from xnoapi import client as xno_client
from xnoapi.vn.data.stocks import Company, Quote


# ============================================================================
# 1. CONFIG & SETUP
# ============================================================================

def load_config(config_file='../config/config.json'):
    """Load configuration from JSON file"""
    if not os.path.exists(config_file):
        raise FileNotFoundError(f"Config file not found: {config_file}")

    with open(config_file, 'r', encoding='utf-8') as f:
        config = json.load(f)

    return config


def save_config(config, config_file='../config/config.json'):
    """Save configuration to JSON file"""
    with open(config_file, 'w', encoding='utf-8') as f:
        json.dump(config, f, indent=4, ensure_ascii=False)


def ensure_data_folder(folder_path):
    """Create data folder if not exists"""
    Path(folder_path).mkdir(parents=True, exist_ok=True)


def get_master_file_path(symbol, data_folder):
    """Get path to master file for a symbol"""
    return os.path.join(data_folder, f"{symbol}_complete_features.xlsx")


def check_existing_data(symbol, data_folder):
    """
    Check if master file exists and return last date

    Returns:
        (exists: bool, last_date: dt.date or None)
    """
    file_path = get_master_file_path(symbol, data_folder)

    if not os.path.exists(file_path):
        return False, None

    try:
        df = pd.read_excel(file_path)
        if df.empty:
            return False, None

        last_date = pd.to_datetime(df['date']).max().date()
        return True, last_date
    except Exception as e:
        print(f" Warning: Error reading existing file for {symbol}: {e}")
        return False, None


# ============================================================================
# 2. VNSTOCK FUNCTIONS
# ============================================================================

def fetch_daily_ohlcv_vnstock(symbol: str, start: str, end: str) -> pd.DataFrame:
    """Fetch daily OHLCV data using vnstock"""
    try:
        stock = Vnstock().stock(symbol=symbol, source='VCI')
        df = stock.quote.history(start=start, end=end, interval='1D')

        if df is None or df.empty:
            raise ValueError(f"No daily history for {symbol} in [{start}, {end}]")

        df = df.copy()

        # Rename columns
        rename_map = {'time': 'date', 'Date': 'date'}
        for old, new in rename_map.items():
            if old in df.columns:
                df.rename(columns={old: new}, inplace=True)

        df['date'] = pd.to_datetime(df['date']).dt.date
        df['symbol'] = symbol

        required = ['date', 'open', 'high', 'low', 'close', 'volume']
        df = df[['symbol'] + required].copy()
        df = df.sort_values(['symbol', 'date'])

        return df

    except Exception as e:
        print(f" Error fetching OHLCV for {symbol}: {e}")
        return pd.DataFrame()


def compute_price_features(df: pd.DataFrame) -> pd.DataFrame:
    """Compute price and technical features"""
    df = df.copy().sort_values('date')

    # Daily return
    df['daily_ret'] = df['close'].pct_change()

    # Gap, intraday return, range
    df['gap_open'] = df['open'] / df['close'].shift(1) - 1
    df['intraday_return'] = df['close'] / df['open'] - 1
    df['Intraday_Range'] = (df['high'] - df['low']) / df['low']

    # Lagged returns
    df['return_lag_1'] = df['daily_ret']
    df['return_lag_5'] = df['close'] / df['close'].shift(5) - 1

    # Rolling volatility
    df['rolling_std_5'] = df['daily_ret'].rolling(window=5, min_periods=5).std()

    # RSI
    delta = df['close'].diff()
    gain = np.where(delta > 0, delta, 0.0)
    loss = np.where(delta < 0, -delta, 0.0)
    roll_gain = pd.Series(gain, index=df.index).rolling(14, min_periods=14).mean()
    roll_loss = pd.Series(loss, index=df.index).rolling(14, min_periods=14).mean()
    rs = roll_gain / roll_loss
    df['rsi_14'] = 100 - (100 / (1 + rs))

    # MACD
    ema12 = df['close'].ewm(span=12, adjust=False).mean()
    ema26 = df['close'].ewm(span=26, adjust=False).mean()
    macd = ema12 - ema26
    signal = macd.ewm(span=9, adjust=False).mean()
    df['macd_diff'] = macd - signal

    # OBV
    sign = np.sign(df['close'].diff().fillna(0))
    df['OBV'] = (sign * df['volume']).cumsum()

    # ATR
    prev_close = df['close'].shift(1)
    tr1 = df['high'] - df['low']
    tr2 = (df['high'] - prev_close).abs()
    tr3 = (df['low'] - prev_close).abs()
    tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
    df['ATR_14'] = tr.rolling(window=14, min_periods=14).mean()

    # Close Position
    intraday_range = df['high'] - df['low']
    df['Close_Position'] = np.where(
        intraday_range != 0,
        (df['close'] - df['low']) / intraday_range,
        np.nan,
    )

    return df


def fetch_vnindex_features(start: str, end: str) -> pd.DataFrame:
    """Fetch VNINDEX features using vnstock"""
    try:
        stock = Vnstock().stock(symbol='VNINDEX', source='VCI')
        df_vni = stock.quote.history(start=start, end=end, interval='1D')

        if df_vni is None or df_vni.empty:
            raise ValueError("Cannot get VNINDEX history")

        df_vni = df_vni.copy()

        rename_map = {'time': 'date', 'Date': 'date'}
        for old, new in rename_map.items():
            if old in df_vni.columns:
                df_vni.rename(columns={old: new}, inplace=True)

        df_vni['date'] = pd.to_datetime(df_vni['date']).dt.date
        df_vni = df_vni.sort_values('date')

        df_vni['vnindex_ret_lag1'] = df_vni['close'].pct_change()
        ma20 = df_vni['close'].rolling(window=20, min_periods=20).mean()
        df_vni['vnindex_trend'] = (df_vni['close'] > ma20).astype(float)

        out = df_vni.set_index('date')[['vnindex_ret_lag1', 'vnindex_trend']]
        out.index.name = 'date'
        return out

    except Exception as e:
        print(f" Warning: Cannot get VNINDEX features: {e}")
        return pd.DataFrame()


def add_calendar_features(df: pd.DataFrame) -> pd.DataFrame:
    """Add calendar features: weekday, is_quarter_end, Is_Month_End"""
    df = df.copy()
    dt_index = pd.to_datetime(df['date'])
    df['weekday'] = dt_index.dt.weekday

    # Month end
    month_end = dt_index + pd.offsets.MonthEnd(0)
    df['Is_Month_End'] = (dt_index == month_end).astype(float)

    # Quarter end
    df['is_quarter_end'] = (
        df['Is_Month_End'] * dt_index.dt.month.isin([3, 6, 9, 12])
    ).astype(float)

    return df


def get_events_features_vnstock(symbol: str, start_date: str, end_date: str) -> pd.DataFrame:
    """Get events features from vnstock company.events()"""
    try:
        stock = Vnstock().stock(symbol=symbol, source='TCBS')
        events = stock.company.events()

        if events is None or events.empty:
            return pd.DataFrame()

        events = events.copy()

        # Parse date
        if 'notify_date' not in events.columns or 'event_name' not in events.columns:
            return pd.DataFrame()

        events['event_date'] = pd.to_datetime(events['notify_date'], errors='coerce').dt.date
        events = events.dropna(subset=['event_date'])

        # Find earnings events
        event_names_lower = events['event_name'].astype(str).str.lower()

        earnings_mask = event_names_lower.str.contains('financial statement|bctc', na=False)
        if 'event_code' in events.columns:
            earnings_mask = earnings_mask | (events['event_code'] == 'KQQY')

        earn_events = events[earnings_mask].copy()

        # Find dividend events
        dividend_mask = event_names_lower.str.contains('dividend|co tuc', na=False)
        if 'event_code' in events.columns:
            dividend_mask = dividend_mask | (events['event_code'] == 'ISS')

        div_events = events[dividend_mask].copy()

        # For dividends, use exer_right_date if available
        if 'exer_right_date' in div_events.columns:
            div_events['div_date'] = pd.to_datetime(div_events['exer_right_date'], errors='coerce').dt.date
            invalid_date = dt.date(1753, 1, 1)
            div_events.loc[div_events['div_date'] == invalid_date, 'div_date'] = div_events['event_date']
        else:
            div_events['div_date'] = div_events['event_date']

        print(f"  Found {len(earn_events)} earnings events, {len(div_events)} dividend events")

        # Create daily features
        start = pd.to_datetime(start_date).date()
        end = pd.to_datetime(end_date).date()

        date_range = pd.date_range(start=start, end=end, freq='D')
        date_range = [d.date() for d in date_range]

        results = []
        for d in date_range:
            # Earnings
            earn_before = earn_events[earn_events['event_date'] <= d]
            if earn_before.empty:
                is_earn = 0.0
                days_since = np.nan
            else:
                last_earn = earn_before['event_date'].max()
                is_earn = float(last_earn == d)
                days_since = float((d - last_earn).days)

            # Dividend
            is_div = float(not div_events[div_events['div_date'] == d].empty)

            results.append({
                'date': d,
                'is_earnings_date': is_earn,
                'Days_Since_Earnings': days_since,
                'is_dividend_date': is_div
            })

        result_df = pd.DataFrame(results)
        result_df = result_df.set_index('date')

        return result_df

    except Exception as e:
        print(f"   Warning: Cannot get events: {e}")
        return pd.DataFrame()


def get_ato_atc_features_vnstock(symbol: str, start_date: str, end_date: str) -> pd.DataFrame:
    """Get ATO/ATC volume ratios from vnstock intraday history"""
    try:
        stock = Vnstock().stock(symbol=symbol, source='VCI')

        print(f"  Fetching intraday data (interval=5m)...")
        df_intra = stock.quote.history(start=start_date, end=end_date, interval='5m')

        if df_intra is None or df_intra.empty:
            return pd.DataFrame()

        df_intra = df_intra.copy()

        # Parse datetime
        if 'time' not in df_intra.columns:
            return pd.DataFrame()

        df_intra['datetime'] = pd.to_datetime(df_intra['time'])
        df_intra['date'] = df_intra['datetime'].dt.date
        df_intra['time_of_day'] = df_intra['datetime'].dt.time

        # Filter valid trading data
        df_intra = df_intra[df_intra['volume'] > 0]

        # ATO/ATC time ranges
        ato_start = dt.time(9, 0)
        ato_end = dt.time(9, 15)
        atc_start = dt.time(14, 30)
        atc_end = dt.time(15, 0)

        results = []
        for date in df_intra['date'].unique():
            day_df = df_intra[df_intra['date'] == date]

            total_vol = day_df['volume'].sum()

            if total_vol == 0:
                ato_ratio = np.nan
                atc_ratio = np.nan
            else:
                ato_vol = day_df[(day_df['time_of_day'] >= ato_start) &
                                 (day_df['time_of_day'] <= ato_end)]['volume'].sum()
                atc_vol = day_df[(day_df['time_of_day'] >= atc_start) &
                                 (day_df['time_of_day'] <= atc_end)]['volume'].sum()

                ato_ratio = float(ato_vol / total_vol) if total_vol > 0 else np.nan
                atc_ratio = float(atc_vol / total_vol) if total_vol > 0 else np.nan

            results.append({
                'date': date,
                'ATO_Volume_Ratio': ato_ratio,
                'ATC_Volume_Ratio': atc_ratio
            })

        result_df = pd.DataFrame(results)
        result_df = result_df.set_index('date')

        print(f"  Got ATO/ATC for {len(result_df)} days")

        return result_df

    except Exception as e:
        print(f"   Warning: Cannot get ATO/ATC: {e}")
        import traceback
        traceback.print_exc()
        return pd.DataFrame()


# ============================================================================
# 3. XNOAPI FUNCTIONS
# ============================================================================

def init_xno_client(api_key: str) -> None:
    """Initialize XNO API client"""
    xno_client(apikey=api_key)


def get_quarterly_ratios_xnoapi(symbol: str, start_date: str, end_date: str) -> pd.DataFrame:
    """
    Get PB and days_inventory from xnoapi quarterly data

    Returns DataFrame with index=date, columns=['pb', 'days_inventory']
    """
    try:
        comp = Company(symbol)
        ratios = comp.ratio_summary()

        if ratios is None or ratios.empty:
            return pd.DataFrame()

        # Check required columns
        if 'quarter' not in ratios.columns or 'year' not in ratios.columns:
            return pd.DataFrame()

        if 'priceToBook' not in ratios.columns and 'daysInventory' not in ratios.columns:
            return pd.DataFrame()

        # Create date from quarter + year
        def quarter_to_date(row):
            q = int(row['quarter'])
            y = int(row['year'])

            if q == 5:  # TTM
                return dt.date(y, 12, 31)
            elif q == 1:
                return dt.date(y, 3, 31)
            elif q == 2:
                return dt.date(y, 6, 30)
            elif q == 3:
                return dt.date(y, 9, 30)
            elif q == 4:
                return dt.date(y, 12, 31)
            else:
                return dt.date(y, 12, 31)

        ratios['date'] = ratios.apply(quarter_to_date, axis=1)
        ratios = ratios.sort_values('date')

        # Select columns
        cols_to_keep = ['date']
        rename_map = {}
        if 'priceToBook' in ratios.columns:
            cols_to_keep.append('priceToBook')
            rename_map['priceToBook'] = 'pb'
        if 'daysInventory' in ratios.columns:
            cols_to_keep.append('daysInventory')
            rename_map['daysInventory'] = 'days_inventory'

        ratios = ratios[cols_to_keep].copy()
        ratios = ratios.rename(columns=rename_map)
        ratios = ratios.set_index('date')

        # Forward fill to daily
        start = pd.to_datetime(start_date).date()
        end = pd.to_datetime(end_date).date()

        # Expand start to get quarterly data from 1 year before
        start_expanded = start - pd.DateOffset(years=1)
        if hasattr(start_expanded, 'date'):
            start_expanded = start_expanded.date()

        date_range_expanded = pd.date_range(start=start_expanded, end=end, freq='D')
        date_range_expanded = [d.date() for d in date_range_expanded]
        daily_df_expanded = pd.DataFrame(index=date_range_expanded)
        daily_df_expanded.index.name = 'date'

        daily_df_expanded = daily_df_expanded.join(ratios, how='left')
        daily_df_expanded = daily_df_expanded.ffill()

        # Only keep original range
        daily_df = daily_df_expanded.loc[start:end]

        return daily_df

    except Exception as e:
        print(f"   Warning: Could not get quarterly ratios: {e}")
        return pd.DataFrame()


def get_foreign_net_ratio_xnoapi(symbol: str) -> float:
    """
    Get foreign_net_ratio = (buy_vol - sell_vol) / (buy_vol + sell_vol)

    Uses latest snapshot from foreign trading data
    """
    try:
        from xnoapi.vn.data import get_stock_foreign_trading
        df = get_stock_foreign_trading(symbol)

        if df is None or df.empty:
            return np.nan

        row = df.iloc[0]
        buy_vol = row.get('buy_vol', np.nan)
        sell_vol = row.get('sell_vol', np.nan)

        if pd.isna(buy_vol) or pd.isna(sell_vol):
            return np.nan

        total = buy_vol + sell_vol
        if total == 0:
            return np.nan

        return float((buy_vol - sell_vol) / total)

    except Exception:
        return np.nan


# ============================================================================
# 4. MERGE & BUILD FUNCTIONS
# ============================================================================

def build_features_for_symbol(
    symbol: str,
    api_key: str,
    start_date: str,
    end_date: str = None
) -> pd.DataFrame:
    """
    Build complete features for a single symbol

    Combines VNSTOCK (29 features) + XNOAPI (3 features) = 32 features
    """
    if end_date is None:
        end_date = dt.date.today().strftime("%Y-%m-%d")

    print(f"\n{'='*70}")
    print(f"BUILDING FEATURES FOR {symbol}")
    print(f"{'='*70}")
    print(f"Date range: {start_date} to {end_date}")

    # Step 1: OHLCV + Technical from VNSTOCK
    print("\n1. Fetching OHLCV + Technical (vnstock)...")
    price_df = fetch_daily_ohlcv_vnstock(symbol, start_date, end_date)
    if price_df.empty:
        print(f" No price data for {symbol}")
        return pd.DataFrame()

    print(f"   Got {len(price_df)} days of price data")
    feat_df = compute_price_features(price_df)
    print(f"   Computed technical features")

    # Step 2: VNINDEX from VNSTOCK
    print("\n2. Fetching VNINDEX features (vnstock)...")
    vnindex_df = fetch_vnindex_features(start_date, end_date)
    if not vnindex_df.empty:
        feat_df = feat_df.set_index('date')
        feat_df = feat_df.join(vnindex_df, how='left')
        feat_df = feat_df.reset_index()
        print(f"   Added VNINDEX features")
    else:
        feat_df['vnindex_ret_lag1'] = np.nan
        feat_df['vnindex_trend'] = np.nan
        print(f"    No VNINDEX data")

    # Step 3: Calendar features
    print("\n3. Adding calendar features...")
    feat_df = add_calendar_features(feat_df)
    print(f"   Added calendar features")

    # Step 4: Events from VNSTOCK
    print("\n4. Fetching events (vnstock)...")
    events_df = get_events_features_vnstock(symbol, start_date, end_date)
    if not events_df.empty:
        feat_df = feat_df.set_index('date')
        feat_df = feat_df.join(events_df, how='left')
        feat_df = feat_df.reset_index()
        print(f"   Added events features")
    else:
        feat_df['is_earnings_date'] = 0.0
        feat_df['Days_Since_Earnings'] = np.nan
        feat_df['is_dividend_date'] = 0.0
        print(f"    No events data")

    # Step 5: ATO/ATC from VNSTOCK
    print("\n5. Fetching ATO/ATC (vnstock)...")
    ato_atc_df = get_ato_atc_features_vnstock(symbol, start_date, end_date)
    if not ato_atc_df.empty:
        feat_df = feat_df.set_index('date')
        feat_df = feat_df.join(ato_atc_df, how='left')
        feat_df = feat_df.reset_index()
        print(f"   Added ATO/ATC features")
    else:
        feat_df['ATO_Volume_Ratio'] = np.nan
        feat_df['ATC_Volume_Ratio'] = np.nan
        print(f"    No ATO/ATC data")

    # Step 6: PB + days_inventory from XNOAPI
    print("\n6. Fetching PB & days_inventory (xnoapi)...")
    init_xno_client(api_key)
    quarterly_ratios = get_quarterly_ratios_xnoapi(symbol, start_date, end_date)
    if not quarterly_ratios.empty:
        feat_df = feat_df.set_index('date')
        feat_df = feat_df.join(quarterly_ratios, how='left')
        feat_df = feat_df.reset_index()
        print(f"   Added PB & days_inventory")
    else:
        feat_df['pb'] = np.nan
        feat_df['days_inventory'] = np.nan
        print(f"    No quarterly ratios")

    # Step 7: Foreign net ratio from XNOAPI
    print("\n7. Fetching foreign_net_ratio (xnoapi)...")
    foreign_ratio = get_foreign_net_ratio_xnoapi(symbol)
    feat_df['foreign_net_ratio'] = foreign_ratio
    if not pd.isna(foreign_ratio):
        print(f"   Added foreign_net_ratio = {foreign_ratio:.4f}")
    else:
        print(f"    No foreign trading data")

    # Step 8: Order columns
    ordered_cols = [
        'symbol', 'date',
        # Price OHLCV
        'open', 'high', 'low', 'close', 'volume',
        # Technical
        'daily_ret', 'gap_open', 'intraday_return', 'Intraday_Range',
        'return_lag_1', 'return_lag_5', 'rolling_std_5',
        'rsi_14', 'macd_diff', 'OBV', 'ATR_14', 'Close_Position',
        # Fundamental
        'pb', 'days_inventory',
        # VNINDEX
        'vnindex_ret_lag1', 'vnindex_trend',
        # Foreign
        'foreign_net_ratio',
        # Calendar
        'weekday', 'is_quarter_end', 'Is_Month_End',
        # Events
        'is_earnings_date', 'Days_Since_Earnings', 'is_dividend_date',
        # Intraday
        'ATO_Volume_Ratio', 'ATC_Volume_Ratio',
    ]

    cols_existing = [c for c in ordered_cols if c in feat_df.columns]
    feat_df = feat_df[cols_existing].copy()

    print(f"\n{'='*70}")
    print(f" COMPLETED: {len(feat_df)} rows, {len(feat_df.columns)} columns")
    print(f"{'='*70}\n")

    return feat_df


def update_incremental(symbol: str, config: dict) -> bool:
    """
    Update existing master file with new data (incremental)

    Returns:
        True if update successful, False otherwise
    """
    data_folder = config['data_folder']
    file_path = get_master_file_path(symbol, data_folder)

    # Check if file exists
    exists, last_date = check_existing_data(symbol, data_folder)

    if not exists:
        print(f" No existing file for {symbol}. Use --mode full to build from scratch.")
        return False

    # Calculate date range for update
    today = dt.date.today()
    next_date = last_date + dt.timedelta(days=1)

    if next_date > today:
        print(f" {symbol} is already up to date (last date: {last_date})")
        return True

    print(f"\n Updating {symbol}...")
    print(f"   Last date in file: {last_date}")
    print(f"   Fetching: {next_date} to {today}")

    # Fetch new data
    new_data = build_features_for_symbol(
        symbol=symbol,
        api_key=config['api_key'],
        start_date=next_date.strftime("%Y-%m-%d"),
        end_date=today.strftime("%Y-%m-%d")
    )

    if new_data.empty:
        print(f" No new data for {symbol}")
        return False

    # Load existing data
    existing_data = pd.read_excel(file_path)

    # Append new data
    combined_data = pd.concat([existing_data, new_data], ignore_index=True)
    combined_data = combined_data.drop_duplicates(subset=['date'], keep='last')
    combined_data = combined_data.sort_values('date')

    # Save
    combined_data.to_excel(file_path, index=False, engine='openpyxl')

    new_days = len(new_data)
    total_days = len(combined_data)

    print(f"    Added {new_days} new day(s)")
    print(f"   Total: {total_days} days")

    return True


def build_full(symbol: str, config: dict) -> bool:
    """
    Build full dataset from scratch

    Returns:
        True if build successful, False otherwise
    """
    data_folder = config['data_folder']
    start_date = config['start_date']

    # Build features
    df_features = build_features_for_symbol(
        symbol=symbol,
        api_key=config['api_key'],
        start_date=start_date
    )

    if df_features.empty:
        print(f" Failed to build features for {symbol}")
        return False

    # Save to file
    file_path = get_master_file_path(symbol, data_folder)
    df_features.to_excel(file_path, index=False, engine='openpyxl')

    print(f"\n{'='*70}")
    print(f" SAVED TO: {file_path}")
    print(f"   Total rows: {len(df_features)}")
    print(f"   Columns: {len(df_features.columns)}")
    print(f"   Date range: {df_features['date'].min()} to {df_features['date'].max()}")
    print(f"{'='*70}\n")

    return True


def add_new_symbol(symbol: str, config: dict, config_file: str) -> bool:
    """
    Add a new symbol to the system

    1. Build full dataset for new symbol
    2. Add to config.json

    Returns:
        True if successful, False otherwise
    """
    # Check if symbol already exists
    if symbol in config['symbols']:
        print(f" {symbol} already exists in config. Use --mode full or --mode update instead.")
        return False

    print(f"\n{'='*70}")
    print(f"ADDING NEW SYMBOL: {symbol}")
    print(f"{'='*70}\n")

    # Build full dataset
    success = build_full(symbol, config)

    if not success:
        return False

    # Add to config
    config['symbols'].append(symbol)
    save_config(config, config_file)

    print(f"\n Successfully added {symbol} to config")
    print(f"   Updated symbols: {config['symbols']}")

    return True


# ============================================================================
# 5. MAIN FUNCTION
# ============================================================================

def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(description='Build complete stock features from VNSTOCK + XNOAPI')
    parser.add_argument('--mode', type=str, required=True,
                       choices=['full', 'update', 'add'],
                       help='Mode: full (build from scratch), update (incremental), add (new symbol)')
    parser.add_argument('--symbol', type=str, default=None,
                       help='Symbol to process (optional, processes all if not specified)')
    parser.add_argument('--config', type=str, default='../config/config.json',
                       help='Path to config file (default: ../config/config.json)')

    args = parser.parse_args()

    # Load config
    try:
        config = load_config(args.config)
    except FileNotFoundError:
        print(f" Config file not found: {args.config}")
        print("   Please create config.json first.")
        sys.exit(1)

    # Ensure data folder exists
    ensure_data_folder(config['data_folder'])

    # Determine which symbols to process
    if args.symbol:
        symbols = [args.symbol]
    else:
        symbols = config['symbols']

    # Process based on mode
    if args.mode == 'full':
        print(f"\n{'='*70}")
        print(f"MODE: FULL BUILD")
        print(f"Symbols: {symbols}")
        print(f"{'='*70}\n")

        for symbol in symbols:
            build_full(symbol, config)

    elif args.mode == 'update':
        print(f"\n{'='*70}")
        print(f"MODE: INCREMENTAL UPDATE")
        print(f"Symbols: {symbols}")
        print(f"{'='*70}\n")

        for symbol in symbols:
            update_incremental(symbol, config)

    elif args.mode == 'add':
        if not args.symbol:
            print(" --symbol is required for --mode add")
            sys.exit(1)

        add_new_symbol(args.symbol, config, args.config)

    print("\n All operations completed!")


if __name__ == "__main__":
    main()
