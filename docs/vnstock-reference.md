# VNStock - Tài liệu tham khảo

> Thư viện vnstock để lấy dữ liệu chứng khoán Việt Nam
>
> Nguồn dữ liệu: VCI, TCBS

---

## 1. Dữ liệu Giá (Price Data)

### Lịch sử giá (OHLCV)
**Nguồn:** VCI

**Mô tả:** Lấy giá Open, High, Low, Close, Vol theo ngày/giờ.

**Code:**
```python
Vnstock().stock(symbol='HPG', source='VCI').quote.history(
    start='2024-01-01',
    end='2024-12-31',
    interval='1D'
)
```

### Khớp lệnh (Intraday)
**Nguồn:** VCI

**Mô tả:** Dữ liệu từng lệnh khớp (tick-by-tick) hoặc nến phút trong ngày.

**Code:**
```python
Vnstock().stock(symbol='HPG', source='VCI').quote.intraday(page_size=5000)
```

### Độ sâu giá (Depth)
**Nguồn:** VCI

**Mô tả:** Xem 3 bước giá chờ Mua/Bán tốt nhất hiện tại.

**Code:**
```python
Vnstock().stock(symbol='HPG', source='VCI').quote.depth()
```

### Giao dịch khối ngoại
**Nguồn:** VCI

**Mô tả:** Xem khối ngoại mua/bán ròng từng ngày.

**Code:**
```python
Vnstock().stock(symbol='HPG', source='VCI').quote.foreign(
    start='2024-01-01',
    end='2024-12-31'
)
```

---

## 2. Tài chính (Financials)

### Cân đối kế toán
**Nguồn:** VCI / TCBS

**Mô tả:** Tài sản, Nợ, Vốn chủ sở hữu (theo Quý/Năm).

**Code:**
```python
Vnstock().stock(symbol='HPG', source='VCI').finance.balance_sheet(
    period='quarter',
    lang='vi'
)
```

### Kết quả kinh doanh
**Nguồn:** VCI / TCBS

**Mô tả:** Doanh thu, Lợi nhuận gộp, LN sau thuế...

**Code:**
```python
Vnstock().stock(symbol='HPG', source='VCI').finance.income_statement(
    period='quarter',
    lang='vi'
)
```

### Lưu chuyển tiền tệ
**Nguồn:** VCI / TCBS

**Mô tả:** Dòng tiền kinh doanh, đầu tư, tài chính.

**Code:**
```python
Vnstock().stock(symbol='HPG', source='VCI').finance.cash_flow(
    period='year',
    lang='vi'
)
```

### Chỉ số tài chính
**Nguồn:** VCI

**Mô tả:** PE, PB, ROE, ROA, EPS, Margin...

**Code:**
```python
Vnstock().stock(symbol='HPG', source='VCI').finance.ratio(
    period='quarter',
    lang='vi'
)
```

---

## 3. Doanh nghiệp (Profile)

### Tổng quan công ty
**Nguồn:** TCBS

**Mô tả:** Ngành nghề, tóm tắt kinh doanh, số lượng NV.

**Code:**
```python
Vnstock().stock(symbol='HPG', source='TCBS').company.overview()
```

### Hồ sơ niêm yết
**Nguồn:** TCBS

**Mô tả:** Ngày niêm yết, số lượng cổ phiếu lưu hành.

**Code:**
```python
Vnstock().stock(symbol='HPG', source='TCBS').company.profile()
```

### Cổ đông lớn
**Nguồn:** TCBS

**Mô tả:** Danh sách cổ đông và % nắm giữ.

**Code:**
```python
Vnstock().stock(symbol='HPG', source='TCBS').company.shareholders()
```

### Ban lãnh đạo
**Nguồn:** TCBS

**Mô tả:** Danh sách HĐQT, Ban GĐ.

**Code:**
```python
Vnstock().stock(symbol='HPG', source='TCBS').company.officers()
```

### Công ty con
**Nguồn:** TCBS

**Mô tả:** Danh sách công ty con và liên kết.

**Code:**
```python
Vnstock().stock(symbol='HPG', source='TCBS').company.subsidiaries()
```

---

## 4. Sự kiện & Tin tức

### Tin tức
**Nguồn:** TCBS

**Mô tả:** Tin tức báo chí liên quan mã cổ phiếu.

**Code:**
```python
Vnstock().stock(symbol='HPG', source='TCBS').company.news()
```

### Lịch sự kiện
**Nguồn:** TCBS

**Mô tả:** Cổ tức, Phát hành thêm, Họp ĐHCĐ.

**Code:**
```python
Vnstock().stock(symbol='HPG', source='TCBS').company.events()
```

### Giao dịch nội bộ
**Nguồn:** TCBS

**Mô tả:** Lãnh đạo mua/bán cổ phiếu.

**Code:**
```python
Vnstock().stock(symbol='HPG', source='TCBS').company.insider_deals()
```

---

## 5. Công cụ (Tools)

### Bộ lọc (Screener)
**Nguồn:** TCBS

**Mô tả:** Lọc cổ phiếu theo tiêu chí (PE, EPS, Ngành...).

**Code:**
```python
Vnstock().stock(source='TCBS').screener.stock(params={...})
```

### So sánh định giá
**Nguồn:** TCBS

**Mô tả:** So sánh định giá mã với ngành.

**Code:**
```python
Vnstock().stock(symbol='HPG', source='TCBS').company.valuation_rating()
```

---

## 6. Khác (Misc)

### Danh sách mã
**Nguồn:** VCI

**Mô tả:** Lấy list toàn bộ mã trên sàn.

**Code:**
```python
Vnstock().listing.all_symbols()
```

### Phái sinh
**Nguồn:** VCI

**Mô tả:** Lịch sử giá VN30F1M...

**Code:**
```python
Vnstock().stock(symbol='VN30F1M', source='VCI').quote.history(...)
```

---

## Tham số thường dùng

### period
- `'quarter'` - Theo quý
- `'year'` - Theo năm

### lang
- `'vi'` - Tiếng Việt
- `'en'` - Tiếng Anh

### interval (cho history)
- `'1D'` - Theo ngày
- `'1H'` - Theo giờ
- `'15m'` - Theo 15 phút

### source
- `'VCI'` - Dữ liệu từ VCI
- `'TCBS'` - Dữ liệu từ TCBS

---

*File tham khảo này được tạo để sử dụng lâu dài khi làm việc với vnstock*
