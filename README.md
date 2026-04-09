# pdftool

PDF 頁面擷取與合併工具。從 JSON 設定檔讀取多個 PDF 來源，擷取指定頁面後合併輸出為單一 PDF。

## 安裝

```bash
uv sync
```

## 使用方式

```bash
uv run main.py <config.json> [--dry-run]
```

### 參數

| 參數 | 說明 |
|---|---|
| `config.json` | JSON 設定檔路徑 |
| `--dry-run` | 模擬執行，僅顯示將處理的頁面，不產生輸出檔 |

## JSON 設定檔格式

```json
{
    "input": [
        {"file": "report.pdf", "pages": [1, "3-5", 8]},
        {"file": "appendix.pdf"}
    ],
    "output": "merged.pdf"
}
```

### 欄位說明

| 欄位 | 類型 | 必填 | 說明 |
|---|---|---|---|
| `input` | array | ✔ | PDF 來源清單 |
| `input[].file` | string | ✔ | PDF 檔案路徑（支援相對路徑，相對於設定檔所在目錄） |
| `input[].pages` | array | ✘ | 頁碼規格，省略則擷取全部頁面 |
| `output` | string | ✔ | 輸出 PDF 路徑 |

### pages 格式

- **省略或空陣列**: 擷取全部頁面
- **整數 (1-based)**: `[1, 3, 5]`
- **字串範圍**: `["1-3", "5-7"]`
- **混合**: `[1, "3-5", 8]`

## 範例

```bash
# 正式執行
uv run main.py sample_config.json

# 模擬執行（不產生檔案）
uv run main.py sample_config.json --dry-run
```
