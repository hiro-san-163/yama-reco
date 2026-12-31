from __future__ import annotations

import csv
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from openpyxl import Workbook, load_workbook

from scripts import process_ext_records
from scripts.process_ext_records import (
    JSON_FIELDS,
    calculate_duration,
    normalize_dates,
    process_member,
    read_source_csv,
    read_source_workbook,
    require_data_path,
    write_members_manifest,
)


class ExternalRecordTests(unittest.TestCase):
    def test_normalize_dates_cleans_nan_and_copies_summary(self) -> None:
        record = normalize_dates(
            {
                "date_s": "2026-12-20",
                "date_e": "2026-12-22",
                "duration": "nan",
                "record_id": "123456",
                "title": " 山名 ",
                "area": "エリア",
                "genre": "ハイキング",
                "members": float("nan"),
                "summary": "署名除去しない本文",
                "sm2": "以前の要約",
                "yamareco_url": " https://www.yamareco.com/modules/yamareco/detail-123456.html ",
            }
        )
        self.assertEqual(record["duration"], "3")
        self.assertEqual(record["members"], "")
        self.assertEqual(record["summary"], "署名除去しない本文")
        self.assertEqual(record["sm2"], record["summary"])
        self.assertEqual(tuple(record), JSON_FIELDS)

    def test_calculate_duration_is_one_for_day_trip(self) -> None:
        self.assertEqual(calculate_duration("2026-12-10", "2026-12-10"), "1")

    def test_existing_master_creates_backup_before_update(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            master = root / "SB_records.xlsx"
            json_path = root / "SBrecords.json"
            source = root / "SB_records20261210.xlsx"

            from scripts import process_ext_records

            source_workbook = Workbook()
            source_sheet = source_workbook.active
            source_sheet.append(["日程", "場所", "エリア", "ジャンル", "感想", "URL"])
            source_sheet.append(
                [
                    "2026年12月10日（日帰り）",
                    "新山",
                    "エリア",
                    "ハイキング",
                    "本文",
                    "https://www.yamareco.com/modules/yamareco/detail-123456.html",
                ]
            )
            source_workbook.save(source)

            master_workbook = Workbook()
            master_sheet = master_workbook.active
            master_sheet.append(
                ["日程", "場所", "エリア", "ジャンル", "感想", "URL"]
            )
            master_sheet.append(
                [
                    "2026年11月10日（日帰り）",
                    "既存山",
                    "エリア",
                    "ハイキング",
                    "既存本文",
                    "https://www.yamareco.com/modules/yamareco/detail-111111.html",
                ]
            )
            master_workbook.save(master)

            original_config = process_ext_records.MEMBERS_CONFIG
            process_ext_records.MEMBERS_CONFIG = {
                "sb": {
                    "display_name": "silverboy",
                    "master": master,
                    "json": json_path,
                }
            }
            try:
                added, duplicates, total, _, _ = process_ext_records.process_member(
                    "sb", source
                )
            finally:
                process_ext_records.MEMBERS_CONFIG = original_config

            self.assertEqual((added, duplicates, total), (1, 0, 2))
            backups = list(root.glob("SB_records.backup_*.xlsx"))
            self.assertEqual(len(backups), 1)

    def test_read_source_excel_supports_missing_members_and_nan(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "source.xlsx"
            workbook = Workbook()
            worksheet = workbook.active
            worksheet.append(
                [
                    "日程",
                    "場所",
                    "エリア",
                    "ジャンル",
                    "メンバー",
                    "感想",
                    "URL",
                ]
            )
            worksheet.append(
                [
                    "2026年12月20日～12月22日",
                    " 山名 ",
                    "山域",
                    "ハイキング",
                    None,
                    "本文",
                    "https://www.yamareco.com/modules/yamareco/detail-123456.html",
                ]
            )
            workbook.save(path)

            records = read_source_workbook(path)

        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["date_s"], "2026-12-20")
        self.assertEqual(records[0]["date_e"], "2026-12-22")
        self.assertEqual(records[0]["duration"], "3")
        self.assertEqual(records[0]["members"], "")
        self.assertEqual(records[0]["sm2"], "本文")

    def test_csv_import_merges_by_record_id_and_backups_existing_json(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "STrecords20261231.csv"
            json_path = root / "STrecords.json"
            existing_json = json.dumps(
                [
                    {
                        "date_s": "2026-12-27",
                        "date_e": "2026-12-27",
                        "duration": "1",
                        "record_id": "10756589",
                        "title": "既存記録",
                        "area": "紀泉高原",
                        "genre": "雪山ハイキング",
                        "members": "",
                        "summary": "既存本文",
                        "sm2": "既存本文",
                        "yamareco_url": "https://www.yamareco.com/modules/yamareco/detail-10756589.html",
                    }
                ],
                ensure_ascii=False,
                indent=2,
            )
            json_path.write_text(existing_json, encoding="utf-8")

            with source.open("w", encoding="utf-8-sig", newline="") as output_file:
                writer = csv.writer(output_file)
                writer.writerow(
                    [
                        "日程",
                        "場所",
                        "エリア",
                        "ジャンル",
                        "メンバー",
                        "天気",
                        "コースタイム",
                        "コース状況およびその他の情報",
                        "感想",
                        "URL",
                    ]
                )
                writer.writerow(
                    [
                        "2026年12月29日（日帰り）",
                        "今年の納山会、金剛山",
                        "金剛山・岩湧山",
                        "ハイキング",
                        "tonton2916、syoutann",
                        "",
                        "",
                        "積雪あり",
                        "元の感想, そのまま保持",
                        "https://www.yamareco.com/modules/yamareco/detail-10770673.html",
                    ]
                )
                writer.writerow(
                    [
                        "2026年12月27日（日帰り）",
                        "重複する記録",
                        "紀泉高原",
                        "ハイキング",
                        "",
                        "",
                        "",
                        "",
                        "この行は既存IDで重複",
                        "https://www.yamareco.com/modules/yamareco/detail-10756589.html",
                    ]
                )

            from scripts import process_ext_records

            original_config = process_ext_records.MEMBERS_CONFIG
            process_ext_records.MEMBERS_CONFIG = {
                "st": {
                    "display_name": "ショウタン",
                    "input_pattern": "STrecords*.csv",
                    "json_filename": json_path.name,
                    "badge_bg_color": "rgba(140, 90, 40, 0.16)",
                    "badge_text_color": "#8b4b1a",
                    "master": root / "unused.xlsx",
                    "json": json_path,
                }
            }
            try:
                added, duplicates, total, master, output_json = (
                    process_ext_records.process_member("st", source)
                )
                repeated_added, repeated_duplicates, repeated_total, _, _ = (
                    process_ext_records.process_member("st", source)
                )
            finally:
                process_ext_records.MEMBERS_CONFIG = original_config

            self.assertEqual((added, duplicates, total), (1, 1, 2))
            self.assertIsNone(master)
            self.assertEqual(output_json, json_path)
            saved = json.loads(json_path.read_text(encoding="utf-8"))
            self.assertEqual(
                [record["record_id"] for record in saved],
                ["10770673", "10756589"],
            )
            self.assertEqual(saved[0]["date_s"], "2026-12-29")
            self.assertEqual(saved[0]["summary"], "元の感想, そのまま保持")
            self.assertEqual(saved[0]["sm2"], saved[0]["summary"])
            self.assertEqual(tuple(saved[0]), JSON_FIELDS)
            self.assertFalse(any("weather" in record for record in saved))

            backups = list(root.glob("STrecords.backup_*.json"))
            self.assertEqual(len(backups), 1)
            self.assertEqual(backups[0].read_text(encoding="utf-8"), existing_json)

            self.assertEqual(
                (repeated_added, repeated_duplicates, repeated_total), (0, 2, 2)
            )
            self.assertEqual(len(list(root.glob("STrecords.backup_*.json"))), 1)

    def test_member_manifest_contains_search_display_configuration(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            manifest_path = Path(directory) / "external_members.json"
            write_members_manifest(manifest_path)
            members = json.loads(manifest_path.read_text(encoding="utf-8"))

        self.assertEqual([member["id"] for member in members], ["sb", "st"])
        self.assertEqual(members[1]["json_filename"], "STrecords.json")
        self.assertEqual(members[1]["badge_text_color"], "#8b4b1a")

    def test_cli_data_path_guard_rejects_files_outside_data(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            data_dir = Path(directory) / "data"
            data_dir.mkdir()
            inside = data_dir / "records.csv"
            outside = Path(directory) / "records.csv"
            with patch.object(process_ext_records, "DATA_DIR", data_dir):
                self.assertEqual(require_data_path(inside), inside.resolve())
                with self.assertRaisesRegex(ValueError, "must be inside"):
                    require_data_path(outside)

    def test_cli_discovers_new_member_csv_and_writes_json_and_manifest(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            data_dir = Path(directory)
            input_path = data_dir / "XXrecords20261231.csv"
            input_path.write_text(
                "日程,場所,URL\n"
                "2026年12月29日（日帰り）,新規山行,"
                "https://www.yamareco.com/modules/yamareco/detail-10770673.html\n",
                encoding="utf-8",
            )
            member_config = {
                "xx": {
                    "display_name": "テストメンバー",
                    "input_pattern": "XXrecords*.csv",
                    "json_filename": "XXrecords.json",
                    "badge_bg_color": "rgba(60, 100, 140, 0.14)",
                    "badge_text_color": "#345678",
                }
            }
            manifest_path = data_dir / "external_members.json"

            with (
                patch.object(process_ext_records, "DATA_DIR", data_dir),
                patch.object(process_ext_records, "MEMBERS_MANIFEST", manifest_path),
                patch.object(process_ext_records, "MEMBERS_CONFIG", member_config),
                redirect_stdout(StringIO()) as output,
            ):
                exit_code = process_ext_records.main(["--member", "xx"])

            self.assertEqual(exit_code, 0)
            records = json.loads(
                (data_dir / "XXrecords.json").read_text(encoding="utf-8")
            )
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            self.assertEqual(records[0]["record_id"], "10770673")
            self.assertEqual(manifest[0]["id"], "xx")
            self.assertIn("新規追加件数: 1", output.getvalue())

    def test_csv_import_requires_numeric_id_in_record_url(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "records.csv"
            path.write_text(
                "日程,場所,URL\n2026年12月29日（日帰り）,山名,https://example.com/\n",
                encoding="utf-8",
            )
            with self.assertRaisesRegex(ValueError, "no numeric record ID"):
                read_source_csv(path)

    def test_json_fallback_initializes_master_and_recalculates_duration(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            master = root / "ST_records.xlsx"
            json_path = root / "STrecords.json"
            source = root / "ST_records20261210.xlsx"
            json_path.write_text(
                json.dumps(
                    [
                        {
                            "date_s": "2026-05-17",
                            "date_e": "2026-05-17",
                            "duration": "nan",
                            "record_id": "9734940",
                            "title": "既存山行",
                            "area": "近畿",
                            "genre": "ハイキング",
                            "members": "nan",
                            "summary": "既存本文",
                            "sm2": "古い要約",
                            "yamareco_url": "https://www.yamareco.com/modules/yamareco/detail-9734940.html",
                        }
                    ],
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )

            workbook = Workbook()
            worksheet = workbook.active
            worksheet.append(
                ["日程", "場所", "エリア", "ジャンル", "メンバー", "感想", "URL"]
            )
            worksheet.append(
                [
                    "2026年12月04日（日帰り）",
                    "新しい山",
                    "エリア",
                    "ハイキング",
                    "ショウタン",
                    "新しい本文",
                    "https://www.yamareco.com/modules/yamareco/detail-10674261.html",
                ]
            )
            workbook.save(source)

            import scripts.process_ext_records as process_ext_records

            original_config = process_ext_records.MEMBERS_CONFIG
            process_ext_records.MEMBERS_CONFIG = {
                "st": {
                    "display_name": "ショウタン",
                    "master": master,
                    "json": json_path,
                }
            }
            try:
                added, duplicates, total, _, _ = process_ext_records.process_member(
                    "st", source
                )
            finally:
                process_ext_records.MEMBERS_CONFIG = original_config

            self.assertEqual((added, duplicates, total), (1, 0, 2))
            saved = json.loads(json_path.read_text(encoding="utf-8"))
            self.assertEqual(saved[0]["record_id"], "10674261")
            self.assertEqual(saved[1]["duration"], "1")
            self.assertEqual(saved[1]["members"], "")
            self.assertEqual(saved[1]["sm2"], saved[1]["summary"])

            master_workbook = load_workbook(master, read_only=True, data_only=True)
            master_sheet = master_workbook.active
            self.assertEqual(
                [cell.value for cell in next(master_sheet.iter_rows())],
                list(JSON_FIELDS),
            )
            master_workbook.close()


if __name__ == "__main__":
    unittest.main()
