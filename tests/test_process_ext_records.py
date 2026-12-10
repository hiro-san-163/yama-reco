from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from openpyxl import Workbook, load_workbook

from scripts.process_ext_records import (
    JSON_FIELDS,
    calculate_duration,
    normalize_dates,
    process_member,
    read_source_workbook,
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
