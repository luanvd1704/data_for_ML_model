# HPG Stock Price Prediction

Dự án dự đoán giá cổ phiếu HPG (Hòa Phát Group) sử dụng Machine Learning với dữ liệu từ thị trường chứng khoán Việt Nam và các yếu tố vĩ mô.

## 📁 Cấu trúc Project

```
HPG_Stock_Prediction/
│
├── data/                           # Tất cả dữ liệu
│   ├── raw/                        # Dữ liệu gốc (không sửa)
│   │   ├── china_hrc_prices.csv    # Giá thép Trung Quốc
│   │   ├── vietnam_pmi.csv         # PMI Việt Nam
│   │   └── raw_materials.xlsx      # Giá nguyên liệu
│   │
│   ├── processed/                  # Dữ liệu đã xử lý
│   │   └── HPG_complete_features.xlsx
│   │
│   └── final/                      # Dataset cuối cùng
│       └── HPG_final_dataset.xlsx
│
├── scripts/                        # Python scripts
│   ├── 01_fetch_china_hrc.py       # Lấy giá thép TQ
│   ├── 02_build_hpg_features.py    # Build HPG features
│   └── 03_merge_final_dataset.py   # Merge tất cả
│
├── notebooks/                      # Jupyter notebooks
│   └── 01_eda.ipynb                # Exploratory Data Analysis
│
├── utils/                          # Helper scripts
│   ├── check_data_sync.py          # Kiểm tra đồng bộ dữ liệu
│   └── check_final_dataset.py      # Kiểm tra dataset cuối
│
├── config/                         # Configuration
│   └── config.json                 # API keys & settings
│
├── docs/                           # Documentation
│   └── vnstock-reference.md        # VNStock reference
│
├── backup/                         # Old scripts
│
└── README.md                       # File này
```

---

## 🎯 Mục tiêu

Dự đoán giá cổ phiếu HPG dựa trên:
- **32 features** từ HPG (OHLCV, technical indicators, fundamentals)
- **Giá thép Trung Quốc** (China HRC futures)
- **PMI Việt Nam** (chỉ số sản xuất)
- **Giá nguyên liệu** (raw materials)

---

## 📊 Dữ liệu

### 1. **HPG Stock Data** (32 features)
- **Nguồn**: VNSTOCK API + XNOAPI
- **Gồm**: OHLCV, technical indicators, fundamentals, events
- **Thời gian**: 2022-01-01 đến hiện tại

### 2. **China HRC Prices** (giá thép Trung Quốc)
- **Nguồn**: akshare (Sina Finance)
- **Symbol**: HC0 (HRC futures)
- **Update**: Chạy `scripts/01_fetch_china_hrc.py`

### 3. **Vietnam PMI** (chỉ số sản xuất)
- **Nguồn**: S&P Global Vietnam PMI
- **Frequency**: Monthly
- **Update**: Thủ công (CSV file)

### 4. **Raw Materials** (giá nguyên liệu)
- **Nguồn**: File Excel
- **Frequency**: Monthly
- **Update**: Thủ công

---

## 🚀 Workflow

### **Bước 1: Lấy dữ liệu giá thép Trung Quốc**
```bash
cd scripts
python 01_fetch_china_hrc.py
```
- Output: `data/raw/china_hrc_prices.csv`

### **Bước 2: Build HPG features**
```bash
cd scripts
python 02_build_hpg_features.py --mode full
```
- Output: `data/processed/HPG_complete_features.xlsx`
- Options:
  - `--mode full`: Build từ đầu
  - `--mode update`: Update incremental

### **Bước 3: Merge tất cả dữ liệu**
```bash
cd scripts
python 03_merge_final_dataset.py
```
- Output: `data/final/HPG_final_dataset.xlsx`

### **Bước 4: EDA & Modeling**
```bash
jupyter notebook notebooks/01_eda.ipynb
```

---

## ⚙️ Cài đặt

### Requirements
```bash
pip install pandas numpy openpyxl
pip install vnstock xnoapi
pip install akshare
pip install jupyter matplotlib seaborn
```

### Config
Edit `config/config.json`:
```json
{
    "api_key": "YOUR_XNOAPI_KEY",
    "symbols": ["HPG"],
    "start_date": "2022-01-01",
    "data_folder": "../data/processed/",
    "price_unit": "VND"
}
```

---

## 🔍 Utilities

### Check data synchronization
```bash
cd utils
python check_data_sync.py
```
Kiểm tra date ranges của tất cả data sources.

### Check final dataset quality
```bash
cd utils
python check_final_dataset.py
```
Kiểm tra missing values, outliers, duplicates.

---

## 📝 Dataset Cuối Cùng

**File**: `data/final/HPG_final_dataset.xlsx`

**Columns**:
- **HPG features** (32): OHLCV, technical, fundamentals
- **China HRC** (3): giá thép USD, volume, return
- **Vietnam PMI** (3): PMI, above_50, change
- **Raw materials** (n): giá nguyên liệu

**Total**: ~40+ columns, ~1000 rows

---

## 🎓 Tài liệu tham khảo

- [VNStock Documentation](https://vnstock.site/)
- [XNOAPI Documentation](https://xnoapi.com/)
- [akshare Documentation](https://akshare.akfamily.xyz/)

---

## 📌 Notes

### Data Update Schedule
- **HPG data**: Daily (auto update với `--mode update`)
- **China HRC**: Manual (chạy script)
- **PMI**: Monthly (manual CSV update)
- **Raw materials**: Monthly (manual Excel update)

### Known Issues
- PMI data có thể lag 1-2 tháng (chờ official release)
- China HRC có thể thiếu holidays
- ATO/ATC volume có thể missing cho một số ngày

---

## 👤 Author

Project dự đoán giá HPG

---

## 📄 License

For educational purposes only.
