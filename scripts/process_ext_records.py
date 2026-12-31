"""
■ ファイルの概要
このスクリプトは、他者の山行記録CSVを既存のメンバー別JSONへ差分統合します。
従来のExcel入力にも対応し、CSV入力ではメンバー別正本Excelを作成しません。
入出力・設定マニフェスト・バックアップはdataフォルダーにまとめます。
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import math
import re
import shutil
import sys
from datetime import date, datetime
from pathlib import Path
from typing import Any

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill


ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"

MEMBERS_CONFIG = {
    "sb": {
        "display_name": "silverboy",
        "input_pattern": "SBrecords*.csv",
        "json_filename": "SBrecords.json",
        "badge_bg_color": "rgba(30, 100, 180, 0.14)",
        "badge_text_color": "#1e5ab0",
        "master": DATA_DIR / "SB_records.xlsx",
    },
    "st": {
        "display_name": "ショウタン",
        "input_pattern": "STrecords*.csv",
        "json_filename": "STrecords.json",
        "badge_bg_color": "rgba(140, 90, 40, 0.16)",
        "badge_text_color": "#8b4b1a",
        "master": DATA_DIR / "ST_records.xlsx",
    },
}

MEMBERS_MANIFEST = DATA_DIR / "external_members.json"

JSON_FIELDS = (
    "date_s",
    "date_e",
    "duration",
    "record_id",
    "title",
    "area",
    "genre",
    "members",
    "summary",
    "sm2",
    "yamareco_url",
)

SOURCE_ALIASES = {
    "日程": "date_s_source",
    "場所": "title",
    "エリア": "area",
    "ジャンル": "genre",
    "メンバー": "members",
    "感想": "summary",
    "記録ページのURL": "yamareco_url",
    "URL": "yamareco_url",
    "コース状況およびその他の情報": "course_note_source",
    "コース状況及びその他情報": "course_note_source",
    "コース状況およびその他情報": "course_note_source",
}

RECORD_ID_RE = re.compile(r"detail-(\d+)\.html", re.IGNORECASE)
DATE_RANGE_RE = re.compile(r"\s*(?:～|〜|~|から)\s*", re.IGNORECASE)
JAPANESE_DATE_RE = re.compile(
    r"^(?:(?P<year>\d{4})\s*年\s*)?"
    r"(?:(?P<month>\d{1,2})\s*月\s*)?"
    r"(?P<day>\d{1,2})\s*日?$"
)
DATE_ANNOTATION_RE = re.compile(r"[（(][^）)]*[）)]$")


# ▼ 入力データや処理内容のエラーを表す例外
class ProcessError(ValueError):
    pass


# ▼ 空欄や欠損値かどうかを判定
def is_nan(value: Any) -> bool:
    if value is None:
        return True
    if isinstance(value, str):
        return value.strip() == "" or value.strip().lower() == "nan"
    if isinstance(value, float):
        return math.isnan(value)
    return False


# ▼ 値を記録用の文字列に整える
def clean_text(value: Any) -> str:
    if is_nan(value):
        return ""
    if isinstance(value, (datetime, date)):
        return value.date().isoformat() if isinstance(value, datetime) else value.isoformat()
    return str(value)


# ▼ 前後の空白を除いた文字列にする
def clean_trimmed(value: Any) -> str:
    return clean_text(value).strip()


# ▼ Excelや日本語表記の日付を日付型に変換
def parse_date_part(value: Any, default_year: int | None = None, default_month: int | None = None) -> date:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        epoch = datetime(1899, 12, 30)
        try:
            return (epoch + __import__("datetime").timedelta(days=float(value))).date()
        except (OverflowError, ValueError) as error:
            raise ProcessError(f"Invalid Excel date serial: {value!r}") from error

    text = clean_trimmed(value)
    text = re.sub(r"[（(]日帰り[）)]$", "", text).strip()
    text = DATE_ANNOTATION_RE.sub("", text).strip()
    text = text.replace("/", "-").replace(".", "-")
    iso_match = re.fullmatch(r"(\d{4})-(\d{1,2})-(\d{1,2})", text)
    if iso_match:
        try:
            return date(*(int(part) for part in iso_match.groups()))
        except ValueError as error:
            raise ProcessError(f"Invalid date: {text!r}") from error

    match = JAPANESE_DATE_RE.fullmatch(text)
    if match is None:
        raise ProcessError(f"Unrecognized date value: {value!r}")
    year = int(match.group("year")) if match.group("year") else default_year
    month = int(match.group("month")) if match.group("month") else default_month
    day = int(match.group("day"))
    if year is None or month is None:
        raise ProcessError(f"Date is missing a year or month: {value!r}")
    try:
        return date(year, month, day)
    except ValueError as error:
        raise ProcessError(f"Invalid date {value!r}: {error}") from error


# ▼ 日程欄から開始日と終了日を読み取る
def parse_schedule(value: Any) -> tuple[str, str]:
    if is_nan(value):
        raise ProcessError("The schedule/date cell is empty.")
    schedule = clean_trimmed(value)
    parts = DATE_RANGE_RE.split(schedule, maxsplit=1)
    start = parse_date_part(parts[0])
    if len(parts) == 1:
        return start.isoformat(), start.isoformat()

    end = parse_date_part(parts[1], default_year=start.year, default_month=start.month)
    if end < start:
        raise ProcessError(
            f"End date {end.isoformat()} is before start date {start.isoformat()}."
        )
    return start.isoformat(), end.isoformat()


# ▼ 開始日と終了日から山行日数を計算
def calculate_duration(date_s: str, date_e: str) -> str:
    start = date.fromisoformat(date_s)
    end = date.fromisoformat(date_e or date_s)
    if end < start:
        raise ProcessError(
            f"End date {end.isoformat()} is before start date {start.isoformat()}."
        )
    return str((end - start).days + 1)


# ▼ 記録の日付や各項目を共通形式にそろえる
def normalize_dates(record: dict[str, Any]) -> dict[str, str]:
    date_s = clean_trimmed(record.get("date_s"))
    date_e = clean_trimmed(record.get("date_e"))
    if not date_s:
        raise ProcessError("record_id has no date_s.")
    try:
        date.fromisoformat(date_s)
    except ValueError as error:
        raise ProcessError(f"Invalid date_s: {date_s!r}") from error
    if date_e:
        try:
            date.fromisoformat(date_e)
        except ValueError as error:
            raise ProcessError(f"Invalid date_e: {date_e!r}") from error
    else:
        date_e = date_s

    url = clean_trimmed(record.get("yamareco_url"))
    record_id = clean_trimmed(record.get("record_id"))
    if not record_id:
        match = RECORD_ID_RE.search(url)
        record_id = match.group(1) if match else ""

    summary = clean_text(record.get("summary"))
    normalized = {
        "date_s": date_s,
        "date_e": date_e,
        "duration": calculate_duration(date_s, date_e),
        "record_id": record_id,
        "title": clean_trimmed(record.get("title")),
        "area": clean_trimmed(record.get("area")),
        "genre": clean_trimmed(record.get("genre")),
        "members": clean_trimmed(record.get("members")),
        "summary": summary,
        "sm2": summary,
        "yamareco_url": url,
    }
    return normalized


# ▼ 重複確認に使う記録IDまたはURLを取得
def record_key(record: dict[str, str]) -> str:
    record_id = clean_trimmed(record.get("record_id"))
    if record_id:
        return record_id
    return clean_trimmed(record.get("yamareco_url"))


# ▼ 作業用Excelを読み込み、記録データに変換
def read_source_workbook(path: Path) -> list[dict[str, str]]:
    path = path.resolve()
    if not path.is_file():
        raise ProcessError(f"Input workbook does not exist: {path}")
    try:
        workbook = load_workbook(path, read_only=True, data_only=True)
    except (OSError, ValueError) as error:
        raise ProcessError(f"Could not open workbook {path}: {error}") from error
    if len(workbook.worksheets) != 1:
        workbook.close()
        raise ProcessError(
            f"Expected exactly one worksheet in {path}, found {len(workbook.worksheets)}."
        )

    worksheet = workbook.worksheets[0]
    rows = worksheet.iter_rows(values_only=False)
    header_cells = next(rows, None)
    if header_cells is None:
        workbook.close()
        raise ProcessError(f"The workbook is empty: {path}")

    columns: dict[str, int] = {}
    for index, cell in enumerate(header_cells):
        if is_nan(cell.value):
            continue
        header = str(cell.value).strip()
        if header in SOURCE_ALIASES:
            field = SOURCE_ALIASES[header]
            if field in columns:
                workbook.close()
                raise ProcessError(f"Duplicate header: {header!r}")
            columns[field] = index
        elif header in JSON_FIELDS:
            if header in columns:
                workbook.close()
                raise ProcessError(f"Duplicate header: {header!r}")
            columns[header] = index

    required = {"title", "yamareco_url"}
    if "date_s_source" not in columns and "date_s" not in columns:
        required.add("date_s")
    missing = required - set(columns)
    if missing:
        workbook.close()
        raise ProcessError("Missing required columns: " + ", ".join(sorted(missing)))

    records: list[dict[str, str]] = []
    try:
        epoch = workbook.epoch
        for row_number, cells in enumerate(rows, start=2):
            values = {
                field: (cells[index].value if index < len(cells) else None)
                for field, index in columns.items()
            }
            if all(is_nan(value) for value in values.values()):
                continue
            for field, index in columns.items():
                cell = cells[index] if index < len(cells) else None
                if cell is not None and cell.data_type == "f":
                    raise ProcessError(
                        f"Formula cells are not supported ({cell.coordinate})."
                    )

            date_value = values.get("date_s_source", values.get("date_s"))
            if epoch is not None:
                if isinstance(date_value, (int, float)) and not isinstance(date_value, bool):
                    date_value = parse_date_part(date_value)
            date_s, date_e = parse_schedule(date_value)
            url = clean_trimmed(values.get("yamareco_url"))
            match = RECORD_ID_RE.search(url)
            record = {
                "date_s": date_s,
                "date_e": date_e,
                "duration": calculate_duration(date_s, date_e),
                "record_id": match.group(1) if match else "",
                "title": clean_trimmed(values.get("title")),
                "area": clean_trimmed(values.get("area")),
                "genre": clean_trimmed(values.get("genre")),
                "members": clean_trimmed(values.get("members")),
                "summary": clean_text(values.get("summary")),
                "sm2": "",
                "yamareco_url": url,
            }
            record["sm2"] = record["summary"]
            records.append(normalize_dates(record))
    finally:
        workbook.close()
    if not records:
        raise ProcessError(f"The workbook contains no records: {path}")
    return records


# ▼ ヤマレコCSVを読み込み、既存JSONと同じ項目へ変換
def read_source_csv(path: Path) -> list[dict[str, str]]:
    path = path.resolve()
    if not path.is_file():
        raise ProcessError(f"Input CSV does not exist: {path}")
    try:
        raw_bytes = path.read_bytes()
    except OSError as error:
        raise ProcessError(f"Could not read CSV {path}: {error}") from error

    try:
        text = raw_bytes.decode("utf-8-sig")
    except UnicodeDecodeError:
        try:
            text = raw_bytes.decode("cp932")
        except UnicodeDecodeError as error:
            raise ProcessError(f"CSV encoding is not UTF-8 or CP932: {path}") from error

    reader = csv.DictReader(io.StringIO(text, newline=""), strict=True)
    if reader.fieldnames is None:
        raise ProcessError(f"The CSV is empty: {path}")

    columns: dict[str, str] = {}
    for raw_header in reader.fieldnames:
        if raw_header is None:
            continue
        header = raw_header.strip()
        field = SOURCE_ALIASES.get(header, header if header in JSON_FIELDS else "")
        if field and field in columns:
            raise ProcessError(f"Duplicate CSV header for {field!r}: {header!r}")
        if field:
            columns[field] = raw_header

    required = {"title", "yamareco_url"}
    if "date_s_source" not in columns and "date_s" not in columns:
        required.add("date_s")
    missing = required - set(columns)
    if missing:
        raise ProcessError("Missing required CSV columns: " + ", ".join(sorted(missing)))

    records: list[dict[str, str]] = []
    for row_number, row in enumerate(reader, start=2):
        values = {
            field: row.get(header, "")
            for field, header in columns.items()
        }
        if all(is_nan(value) for value in values.values()):
            continue

        date_value = values.get("date_s_source", values.get("date_s"))
        date_s, date_e = parse_schedule(date_value)
        url = clean_trimmed(values.get("yamareco_url"))
        match = RECORD_ID_RE.search(url)
        if match is None:
            raise ProcessError(
                f"CSV row {row_number} has no numeric record ID in its Yamareco URL."
            )

        summary = clean_text(values.get("summary"))
        records.append(
            {
                "date_s": date_s,
                "date_e": date_e,
                "duration": calculate_duration(date_s, date_e),
                "record_id": match.group(1),
                "title": clean_trimmed(values.get("title")),
                "area": clean_trimmed(values.get("area")),
                "genre": clean_trimmed(values.get("genre")),
                "members": clean_trimmed(values.get("members")),
                "summary": summary,
                "sm2": summary,
                "yamareco_url": url,
            }
        )

    if not records:
        raise ProcessError(f"The CSV contains no records: {path}")
    return records


# ▼ 正本Excelを読み込み、記録データに変換
def read_master_workbook(path: Path) -> list[dict[str, str]]:
    path = path.resolve()
    if not path.is_file():
        raise ProcessError(f"Master workbook does not exist: {path}")
    try:
        workbook = load_workbook(path, read_only=True, data_only=True)
    except (OSError, ValueError) as error:
        raise ProcessError(f"Could not open master workbook {path}: {error}") from error
    if len(workbook.worksheets) != 1:
        workbook.close()
        raise ProcessError(
            f"Expected exactly one worksheet in {path}, found {len(workbook.worksheets)}."
        )
    worksheet = workbook.worksheets[0]
    rows = worksheet.iter_rows(values_only=False)
    header_cells = next(rows, None)
    if header_cells is None:
        workbook.close()
        raise ProcessError(f"The master workbook is empty: {path}")

    normalized_headers = [str(cell.value).strip() if not is_nan(cell.value) else "" for cell in header_cells]
    if all(field in normalized_headers for field in JSON_FIELDS):
        columns = {field: normalized_headers.index(field) for field in JSON_FIELDS}
        records: list[dict[str, str]] = []
        try:
            for row_number, cells in enumerate(rows, start=2):
                raw = {
                    field: (cells[index].value if index < len(cells) else None)
                    for field, index in columns.items()
                }
                if all(is_nan(value) for value in raw.values()):
                    continue
                records.append(normalize_dates(raw))
        finally:
            workbook.close()
        if not records:
            raise ProcessError(f"The master workbook contains no records: {path}")
        return records

    workbook.close()
    return read_source_workbook(path)


# ▼ 代替の正本JSONを読み込み、記録データに変換
def read_json_records(path: Path) -> list[dict[str, str]]:
    path = path.resolve()
    if not path.is_file():
        raise ProcessError(f"JSON file does not exist: {path}")
    try:
        with path.open("r", encoding="utf-8") as input_file:
            value = json.load(input_file)
    except (OSError, json.JSONDecodeError) as error:
        raise ProcessError(f"Could not read JSON {path}: {error}") from error
    if not isinstance(value, list):
        raise ProcessError(f"JSON must contain an array: {path}")

    records: list[dict[str, str]] = []
    seen: set[str] = set()
    for index, raw in enumerate(value, start=1):
        if not isinstance(raw, dict):
            raise ProcessError(f"JSON record {index} must be an object.")
        record = normalize_dates(raw)
        key = record_key(record)
        if not key:
            raise ProcessError(f"JSON record {index} has no record_id or yamareco_url.")
        if key in seen:
            raise ProcessError(f"Duplicate record key in JSON: {key}")
        seen.add(key)
        records.append(record)
    return records


# ▼ 記録一覧を正本Excelとして保存
def write_master_workbook(path: Path, records: list[dict[str, str]]) -> None:
    path = path.resolve()
    path.parent.mkdir(parents=True, exist_ok=True)
    workbook = Workbook()
    worksheet = workbook.active
    worksheet.title = "records"
    worksheet.append(JSON_FIELDS)

    header_fill = PatternFill("solid", fgColor="375A7F")
    for cell in worksheet[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = header_fill
        cell.alignment = Alignment(vertical="top", wrap_text=True)

    for record in records:
        worksheet.append([record[field] for field in JSON_FIELDS])
        for cell in worksheet[worksheet.max_row]:
            cell.alignment = Alignment(vertical="top", wrap_text=True)

    worksheet.freeze_panes = "A2"
    worksheet.auto_filter.ref = worksheet.dimensions
    for column_cells in worksheet.columns:
        letter = column_cells[0].column_letter
        width = min(max(len(str(cell.value or "")) for cell in column_cells) + 2, 60)
        worksheet.column_dimensions[letter].width = max(width, 12)
    workbook.save(path)
    workbook.close()


# ▼ 記録一覧をJSONとして保存
def write_json(path: Path, records: list[dict[str, str]]) -> None:
    path = path.resolve()
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.tmp")
    try:
        with temporary.open("w", encoding="utf-8", newline="\n") as output_file:
            json.dump(records, output_file, ensure_ascii=False, indent=2)
            output_file.write("\n")
        temporary.replace(path)
    finally:
        if temporary.exists():
            temporary.unlink()


# ▼ 更新前ファイルのタイムスタンプ付きバックアップを作成
def create_backup(source_path: Path) -> Path:
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_path = source_path.with_name(
        f"{source_path.stem}.backup_{timestamp}{source_path.suffix}"
    )
    counter = 1
    while backup_path.exists():
        backup_path = source_path.with_name(
            f"{source_path.stem}.backup_{timestamp}_{counter}{source_path.suffix}"
        )
        counter += 1
    shutil.copy2(source_path, backup_path)
    return backup_path


# ▼ メンバー設定を検索画面が読み込むJSONへ出力
def write_members_manifest(path: Path | None = None) -> None:
    members = [
        {
            "id": member_id,
            "display_name": config["display_name"],
            "json_filename": config["json_filename"],
            "badge_bg_color": config["badge_bg_color"],
            "badge_text_color": config["badge_text_color"],
        }
        for member_id, config in MEMBERS_CONFIG.items()
    ]
    if path is None:
        path = MEMBERS_MANIFEST
    path = path.resolve()
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.tmp")
    try:
        with temporary.open("w", encoding="utf-8", newline="\n") as output_file:
            json.dump(members, output_file, ensure_ascii=False, indent=2)
            output_file.write("\n")
        temporary.replace(path)
    finally:
        if temporary.exists():
            temporary.unlink()


# ▼ 記録を日付とIDの新しい順に並べる
def sort_records(records: list[dict[str, str]]) -> list[dict[str, str]]:
    def sort_key(record: dict[str, str]) -> tuple[str, str]:
        return (record["date_s"], record_key(record))

    return sorted(records, key=sort_key, reverse=True)


# ▼ 指定メンバーの既存データに新しい記録を追加
def process_member(
    member: str,
    input_path: Path,
) -> tuple[int, int, int, Path | None, Path]:
    if member not in MEMBERS_CONFIG:
        raise ProcessError(
            f"Unknown member: {member}. Configured: {', '.join(MEMBERS_CONFIG)}"
        )
    config = MEMBERS_CONFIG[member]
    master_setting = config.get(
        "master", DATA_DIR / f"{member.upper()}_records.xlsx"
    )
    master_path = Path(master_setting).resolve()
    json_setting = (
        config["json"] if "json" in config else DATA_DIR / config["json_filename"]
    )
    json_path = Path(json_setting).resolve()
    input_path = input_path.resolve()

    if input_path.suffix.lower() == ".csv":
        source_records = read_source_csv(input_path)
        existing_records = (
            read_json_records(json_path) if json_path.is_file() else []
        )
        seen = {record["record_id"] for record in existing_records}
        new_records: list[dict[str, str]] = []
        duplicate_count = 0
        for record in source_records:
            record_id = record["record_id"]
            if record_id in seen:
                duplicate_count += 1
                continue
            seen.add(record_id)
            new_records.append(record)

        merged_records = sort_records(new_records + existing_records)
        if new_records:
            if json_path.is_file():
                create_backup(json_path)
            write_json(json_path, merged_records)
        return len(new_records), duplicate_count, len(merged_records), None, json_path

    if input_path.suffix.lower() != ".xlsx":
        raise ProcessError(f"Unsupported input file type: {input_path.suffix}")

    if master_path.is_file():
        master_records = read_master_workbook(master_path)
    elif json_path.is_file():
        master_records = read_json_records(json_path)
    else:
        raise ProcessError(
            f"Neither master workbook {master_path} nor fallback JSON {json_path} exists."
        )

    seen = {record_key(record) for record in master_records if record_key(record)}
    new_records: list[dict[str, str]] = []
    duplicate_count = 0
    for record in read_source_workbook(input_path):
        key = record_key(record)
        if not key:
            raise ProcessError("Input record has neither record_id nor yamareco_url.")
        if key in seen:
            duplicate_count += 1
            continue
        seen.add(key)
        new_records.append(record)

    merged_records = sort_records(new_records + master_records)
    if master_path.is_file():
        create_backup(master_path)
    if json_path.is_file():
        create_backup(json_path)
    write_master_workbook(master_path, merged_records)
    write_json(json_path, merged_records)
    return len(new_records), duplicate_count, len(merged_records), master_path, json_path


# ▼ コマンドライン引数の形式を定義
def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Merge external Yamareco CSV or Excel records into member JSON."
    )
    parser.add_argument(
        "--member",
        required=True,
        choices=tuple(MEMBERS_CONFIG),
        help="External member identifier.",
    )
    parser.add_argument(
        "--input",
        type=Path,
        help="Source CSV or legacy Excel file in data/. Defaults to the member CSV pattern.",
    )
    return parser


# ▼ メンバー設定のCSVパターンから入力ファイルを一意に決定
def find_input_csv(member: str) -> Path:
    pattern = MEMBERS_CONFIG[member]["input_pattern"]
    matches = sorted(DATA_DIR.glob(pattern))
    if not matches:
        raise ProcessError(f"No input CSV matches data/{pattern}.")
    if len(matches) > 1:
        names = ", ".join(path.name for path in matches)
        raise ProcessError(
            f"Multiple input CSV files match data/{pattern}: {names}. "
            "Specify one with --input."
        )
    return matches[0]


# ▼ 指定された入出力がdataフォルダー内にあることを確認
def require_data_path(path: Path) -> Path:
    resolved = path.resolve()
    try:
        resolved.relative_to(DATA_DIR.resolve())
    except ValueError as error:
        raise ProcessError(f"Data files must be inside {DATA_DIR}: {resolved}") from error
    return resolved


# ▼ 引数を読み取り、記録の取り込みを実行
def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        member = args.member.lower()
        config = MEMBERS_CONFIG[member]
        input_path = args.input if args.input is not None else find_input_csv(member)
        input_path = require_data_path(input_path)
        require_data_path(DATA_DIR / config["json_filename"])
        added, duplicates, total, master_path, json_path = process_member(
            member, input_path
        )
        write_members_manifest()
    except (OSError, ProcessError, csv.Error) as error:
        parser.error(str(error))

    print(f"新規追加件数: {added}")
    print(f"重複スキップ件数: {duplicates}")
    print(f"更新後総件数: {total}")
    if master_path is not None:
        print(f"正本Excel: {master_path}")
    print(f"本番JSON: {json_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
