"""
Script lấy dữ liệu giá thép cán nóng HRC Trung Quốc từ akshare
Có chuyển đổi giá sang USD
"""

import akshare as ak
import pandas as pd
from datetime import datetime

def get_usd_cny_rate():
    """Lấy tỷ giá USD/CNY từ akshare, nếu không được thì dùng mặc định 7.25"""
    try:
        df_fx = ak.currency_boc_sina(symbol="美元", start_date="20251128", end_date="20251128")
        if df_fx is not None and len(df_fx) > 0:
            rate = float(df_fx.iloc[-1]['中行汇买价'])
            print(f"✅ Tỷ giá: 1 USD = {rate:.4f} CNY")
            return rate
    except:
        pass
    print(f"⚠️  Dùng tỷ giá mặc định: 1 USD = 7.25 CNY")
    return 7.25

def get_china_hrc_price():
    """Lấy dữ liệu giá thép HRC Trung Quốc"""
    print("=" * 60)
    print("LẤY DỮ LIỆU GIÁ THÉP HRC TRUNG QUỐC")
    print("=" * 60)
    
    try:
        print("🔄 Đang lấy dữ liệu...")
        df = ak.futures_zh_daily_sina(symbol="HC0")
        if df is None or len(df) == 0:
            print("❌ Không có dữ liệu!")
            return None

        usd_cny_rate = get_usd_cny_rate()
        df['date'] = pd.to_datetime(df['date'])
        df = df[df['date'] >= datetime(2022, 1, 1)].sort_values('date').reset_index(drop=True)
        print(f"✅ Đã lọc: {len(df)} dòng từ 2022-01-01")

        # Chuyển đổi sang USD
        price_cols = ['open', 'high', 'low', 'close', 'settle']
        for col in price_cols:
            if col in df.columns:
                df[f'{col}_usd'] = (df[col] / usd_cny_rate).round(2)

        # Sắp xếp cột
        ordered = ['date'] + [f'{c}{s}' for c in ['open', 'high', 'low', 'close'] for s in ['', '_usd']]
        ordered.extend(['volume', 'hold', 'settle', 'settle_usd'])
        df = df[[c for c in ordered if c in df.columns]]

        # Hiển thị thông tin
        print(f"\n📊 Dữ liệu: {len(df)} dòng, {len(df.columns)} cột")
        print(f"   Từ {df['date'].min().strftime('%Y-%m-%d')} đến {df['date'].max().strftime('%Y-%m-%d')}")
        
        latest = df.iloc[-1]
        print(f"\n💰 Giá mới nhất ({latest['date'].strftime('%Y-%m-%d')}):")
        print(f"   {latest['close']:,.0f} CNY/tấn = {latest['close_usd']:,.2f} USD/tấn")
        
        max_idx, min_idx = df['close'].idxmax(), df['close'].idxmin()
        print(f"\n📈 Cao nhất: {df.loc[max_idx, 'close']:,.0f} CNY ({df.loc[max_idx, 'date'].strftime('%Y-%m-%d')})")
        print(f"📉 Thấp nhất: {df.loc[min_idx, 'close']:,.0f} CNY ({df.loc[min_idx, 'date'].strftime('%Y-%m-%d')})")

        # Lưu CSV
        df_csv = df.copy()
        rename_map = {c: f'{c}_cny' for c in price_cols if c in df_csv.columns}
        df_csv = df_csv.rename(columns=rename_map)
        
        ordered_csv = ['date'] + [f'{b}{s}' for b in ['open', 'high', 'low', 'close'] for s in ['_cny', '_usd']]
        ordered_csv.extend(['volume', 'hold', 'settle_cny', 'settle_usd'])
        df_csv = df_csv[[c for c in ordered_csv if c in df_csv.columns]]
        
        output_file = "china_hrc_domestic_prices.csv"
        df_csv.to_csv(output_file, index=False, encoding='utf-8-sig')
        print(f"\n✅ Đã lưu: {output_file} ({len(df_csv)} dòng)")

        return df

    except Exception as e:
        print(f"❌ LỖI: {e}")
        import traceback
        traceback.print_exc()
        return None

if __name__ == "__main__":
    print("\n🎯 SCRIPT LẤY DỮ LIỆU GIÁ THÉP HRC TRUNG QUỐC\n")
    df = get_china_hrc_price()
    
    if df is not None and len(df) > 0:
        print("\n✅ HOÀN THÀNH!")
        print(f"Biến 'df' chứa {len(df)} dòng dữ liệu")
    else:
        print("\n❌ KHÔNG LẤY ĐƯỢC DỮ LIỆU")
