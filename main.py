"""
pdftool - PDF 頁面擷取與合併工具

從 JSON 設定檔讀取多個 PDF 來源，擷取指定頁面後合併輸出為單一 PDF。

使用方式:
    uv run main.py config.json
    uv run main.py config.json --dry-run
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from pypdf import PdfReader, PdfWriter


def load_config(config_path: str) -> dict:
    """讀取並驗證 JSON 設定檔。"""
    path = Path(config_path)
    if not path.exists():
        print(f"[錯誤] 設定檔不存在: {path}", file=sys.stderr)
        sys.exit(1)

    try:
        with open(path, "r", encoding="utf-8") as f:
            config = json.load(f)
    except json.JSONDecodeError as e:
        print(f"[錯誤] JSON 解析失敗: {e}", file=sys.stderr)
        sys.exit(1)

    # 驗證必要欄位
    if "input" not in config or not isinstance(config["input"], list):
        print('[錯誤] 設定檔缺少 "input" 陣列', file=sys.stderr)
        sys.exit(1)

    if "output" not in config or not isinstance(config["output"], str):
        print('[錯誤] 設定檔缺少 "output" 字串', file=sys.stderr)
        sys.exit(1)

    if len(config["input"]) == 0:
        print("[錯誤] input 陣列不可為空", file=sys.stderr)
        sys.exit(1)

    for i, entry in enumerate(config["input"]):
        if "file" not in entry or not isinstance(entry["file"], str):
            print(f'[錯誤] input[{i}] 缺少 "file" 字串', file=sys.stderr)
            sys.exit(1)
        if "pages" in entry and not isinstance(entry["pages"], list):
            print(f'[錯誤] input[{i}] 的 "pages" 必須為陣列', file=sys.stderr)
            sys.exit(1)

    return config


def resolve_path(file_path: str, base_dir: Path) -> Path:
    """解析檔案路徑，支援相對路徑（相對於設定檔所在目錄）。"""
    p = Path(file_path)
    if not p.is_absolute():
        p = base_dir / p
    return p.resolve()


def parse_pages(pages_spec: list[int | str] | None, total_pages: int) -> list[int]:
    """
    解析頁碼規格，回傳 0-based 頁碼清單。

    支援格式:
      - None / 空陣列 → 全部頁面
      - 整數 (1-based): 例如 [1, 3, 5]
      - 字串範圍: 例如 ["1-3", "5-7"]
      - 混合: [1, "3-5", 8]
    """
    if not pages_spec:
        return list(range(total_pages))

    result: list[int] = []
    for item in pages_spec:
        if isinstance(item, int):
            # 1-based → 0-based
            idx = item - 1
            if idx < 0 or idx >= total_pages:
                print(f"[警告] 頁碼 {item} 超出範圍 (共 {total_pages} 頁)，已略過", file=sys.stderr)
                continue
            result.append(idx)
        elif isinstance(item, str) and "-" in item:
            parts = item.split("-", 1)
            try:
                start = int(parts[0])
                end = int(parts[1])
            except ValueError:
                print(f'[警告] 無法解析頁碼範圍 "{item}"，已略過', file=sys.stderr)
                continue
            for page_num in range(start, end + 1):
                idx = page_num - 1
                if idx < 0 or idx >= total_pages:
                    print(f"[警告] 頁碼 {page_num} 超出範圍 (共 {total_pages} 頁)，已略過", file=sys.stderr)
                    continue
                result.append(idx)
        else:
            # 嘗試當作整數字串
            try:
                page_num = int(item)
                idx = page_num - 1
                if idx < 0 or idx >= total_pages:
                    print(f"[警告] 頁碼 {page_num} 超出範圍 (共 {total_pages} 頁)，已略過", file=sys.stderr)
                    continue
                result.append(idx)
            except (ValueError, TypeError):
                print(f'[警告] 無法解析頁碼 "{item}"，已略過', file=sys.stderr)
                continue

    return result


def merge_pdfs(config: dict, base_dir: Path, dry_run: bool = False) -> None:
    """依設定擷取頁面並合併輸出。"""
    writer = PdfWriter()
    total_added = 0

    for i, entry in enumerate(config["input"]):
        file_path = resolve_path(entry["file"], base_dir)

        if not file_path.exists():
            print(f"[錯誤] 檔案不存在: {file_path}", file=sys.stderr)
            sys.exit(1)

        try:
            reader = PdfReader(str(file_path))
        except Exception as e:
            print(f"[錯誤] 無法讀取 PDF: {file_path} — {e}", file=sys.stderr)
            sys.exit(1)

        num_pages = len(reader.pages)
        pages_spec = entry.get("pages", None)
        page_indices = parse_pages(pages_spec, num_pages)

        if not page_indices:
            pages_desc = "(無有效頁面)"
        elif len(page_indices) == num_pages:
            pages_desc = f"全部 {num_pages} 頁"
        else:
            pages_desc = f"{len(page_indices)} 頁: {[p + 1 for p in page_indices]}"

        print(f"  [{i + 1}] {file_path.name} ({num_pages} 頁) → 擷取 {pages_desc}")

        if dry_run:
            total_added += len(page_indices)
            continue

        for idx in page_indices:
            writer.add_page(reader.pages[idx])
            total_added += 1

    # 輸出
    output_path = resolve_path(config["output"], base_dir)

    if dry_run:
        print(f"\n  [模擬] 將合併 {total_added} 頁 -> {output_path}")
        return

    # 確保輸出目錄存在
    output_path.parent.mkdir(parents=True, exist_ok=True)

    try:
        with open(output_path, "wb") as f:
            writer.write(f)
    except Exception as e:
        print(f"[錯誤] 寫入失敗: {output_path} — {e}", file=sys.stderr)
        sys.exit(1)

    print(f"\n  [OK] 完成: 合併 {total_added} 頁 -> {output_path}")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="PDF 頁面擷取與合併工具",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
JSON 設定檔格式:
{
    "input": [
        {"file": "report.pdf", "pages": [1, "3-5", 8]},
        {"file": "appendix.pdf"}
    ],
    "output": "merged.pdf"
}

pages 格式:
  - 省略或空陣列: 擷取全部頁面
  - 整數 (1-based): [1, 3, 5]
  - 字串範圍: ["1-3", "5-7"]
  - 混合: [1, "3-5", 8]
        """,
    )
    parser.add_argument("config", help="JSON 設定檔路徑")
    parser.add_argument("--dry-run", action="store_true", help="模擬執行，不實際產生檔案")

    args = parser.parse_args()

    config_path = Path(args.config).resolve()
    base_dir = config_path.parent

    print(f"pdftool - PDF 頁面擷取與合併工具")
    print(f"設定檔: {config_path}\n")

    config = load_config(str(config_path))
    merge_pdfs(config, base_dir, dry_run=args.dry_run)


if __name__ == "__main__":
    main()
