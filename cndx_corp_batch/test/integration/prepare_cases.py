"""結合テストのケース番号からDB投入計画と入力ファイルを作成する。"""

import argparse
import csv
import hashlib
import json
import os
import zipfile
from datetime import date, datetime, timedelta
from io import BytesIO, StringIO
from pathlib import Path

from sqlalchemy import MetaData, String, Table, column, create_engine, func, literal, literal_column, select, table as sql_table
from sqlalchemy.dialects import postgresql

from cndx_corp_batch.common.time import calc_offset_month

from ..insert_link_customer_30min_data import (
    SeedOptions as LinkOptions,
    _daily_rows,
    _source_values,
)
from ..insert_test_data import prepare_row
from ..prepare_link_customer_30min_cases import KEYS as LINK_KEYS, _existing_linked
from ..prepare_sales_user_handover_cases import (
    TABLE_NAMES as HANDOVER_TABLES,
    build_plan as handover_plan,
)

CATALOG = Path(__file__).with_name("cases.json")
DEFAULT_SETTINGS = json.loads(Path(__file__).with_name("database.example.json").read_text(encoding="utf-8"))
TABLES = {
    "import": "t_30min_import_mng",
    "customer": "t_arve_customer_info",
    "contract": "t_ep_contracted_power",
    "daily": "t_ep_electricity_data_30min",
    "report": "t_power_report_mng_info",
    "zip": "t_user_power_report_mng_info",
    "historical": "t_historical_arve_customer_info",
    "corporate": "m_corporate_basic",
    "details": "m_corporate_details_info",
    "staff": "m_staff_info",
    "building": "m_building",
    "linked": "t_electricity_data_30min",
}
SLOTS = tuple(f"t01_30t_syr{i:02}" for i in range(1, 49))
# 主キー制約が取得できない環境でも、定義書の主キー全列で既存行を識別する。
FALLBACK_KEYS = {
    **{TABLES["import" if kind == "management" else kind]: tuple(k.lower() for k in keys)
       for kind, keys in LINK_KEYS.items()},
    TABLES["report"]: ("supply_point_number", "target_year_month"),
    TABLES["contract"]: ("qsqb_dcis2_spl_pt_spc_no",),
    TABLES["historical"]: ("cmn_supplypointspecificnum__c", "acquisition_year_month"),
    TABLES["details"]: ("corporate_number", "agreement_category", "org_id"),
    TABLES["staff"]: ("corporate_number", "agreement_category", "org_id", "user_id"),
    HANDOVER_TABLES["handover"]: ("corporate_number", "handover_from_org_id", "handover_from_user_id"),
    HANDOVER_TABLES["A"]: ("corporate_number", "agreement_category", "org_id", "building_id", "energy_code",
                           "target_year_month", "registration_seq", "supply_menu", "supplier_reg_no"),
    HANDOVER_TABLES["B"]: ("corporate_number", "agreement_category", "org_id", "building_id", "energy_code",
                           "target_year", "registration_seq", "supplier_reg_no"),
    HANDOVER_TABLES["C"]: ("corporate_number", "agreement_category", "org_id", "energy_code",
                           "target_year_month", "registration_seq"),
    HANDOVER_TABLES["D"]: ("corporate_number", "agreement_category", "org_id", "energy_code",
                           "target_year", "fiscal_year", "registration_seq"),
    HANDOVER_TABLES["E"]: ("creation_id", "building_id", "report_classify"),
    HANDOVER_TABLES["G"]: ("corporate_number", "agreement_category", "org_id", "fiscal_year", "registration_seq"),
    HANDOVER_TABLES["H"]: ("corporate_number", "agreement_category", "org_id", "building_id",
                           "registration_seq", "fiscal_year"),
}
ZIP_KEYS = ("org_id", "sales_user_name", "target_year_month", "file_name")
REPORT_GROUPS = {"full": tuple(range(5, 13)), "zero": tuple(range(13, 21))}


def load_catalog():
    return json.loads(CATALOG.read_text(encoding="utf-8"))


def _month(value, offset=0):
    year, month = divmod(value.year * 12 + value.month - 1 + offset, 12)
    return date(year, month + 1, 1)


def _audit(plan):
    return {
        "created_by": plan["marker"],
        "created_at": datetime.combine(plan["batch_date"], datetime.min.time()),
        "updated_by": None,
        "updated_at": None,
    }


def _add(plan, table, **row):
    plan["rows"].setdefault(table, []).append({**_audit(plan), **row})


def _point(plan, index):
    return "999904" + f"{plan['start_id'] + index:016d}"


def _recovery_sql(plan, name, keys, changes=None):
    """準備PGの所有行だけを直すSQLを出力する。自動実行はしない。"""
    keys = {**keys, "created_by": plan["marker"]}
    names = dict.fromkeys([*keys, *(changes or {})])
    target = sql_table(name, *(column(key) for key in names), schema=plan["schema"])
    statement = target.delete() if changes is None else target.update().values(
        {key: literal(value) for key, value in changes.items()})
    statement = statement.where(*(target.c[key] == value for key, value in keys.items()))
    plan.setdefault("recovery_sql", []).append(str(statement.compile(
        dialect=postgresql.dialect(paramstyle="named"), compile_kwargs={"literal_binds": True})) + ";")


def _pdf_bytes(label):
    # ZIP入力用の1ページPDF。帳票内容の検証にはバッチで生成したPDFを使う。
    stream = f"BT /F1 12 Tf 40 750 Td ({label}) Tj ET".encode("ascii")
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] "
        b"/Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        f"<< /Length {len(stream)} >>\nstream\n".encode() + stream + b"\nendstream",
    ]
    result = bytearray(b"%PDF-1.4\n")
    offsets = []
    for i, obj in enumerate(objects, 1):
        offsets.append(len(result))
        result.extend(f"{i} 0 obj\n".encode() + obj + b"\nendobj\n")
    start = len(result)
    result.extend(f"xref\n0 6\n0000000000 65535 f \n".encode())
    for offset in offsets:
        result.extend(f"{offset:010d} 00000 n \n".encode())
    result.extend(f"trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n{start}\n%%EOF\n".encode())
    return bytes(result)


def file_bytes(item):
    if item["kind"] == "csv":
        buffer = StringIO(newline="")
        writer = csv.writer(buffer)
        writer.writerow(["供給地点番号", "速報確報区分", "取得年月日", "取得成否", "電力量仕訳コード", "仕訳形態コード", "欠測時間帯件数", "不正値時間帯件数"]
                        + [f"{slot // 2}:{'30' if slot % 2 else '00'}" for slot in range(48)])
        for row in item["rows"]:
            writer.writerow([row["t01_kyo_ctn_tok_no"], "確報", row["t01_get_ymd"], 0, 0, 0, 0, 0]
                            + [row[slot] for slot in SLOTS])
        return buffer.getvalue().encode("utf-8")
    content = _pdf_bytes(item["label"])
    if item["kind"] == "pdf":
        return content
    buffer = BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        info = zipfile.ZipInfo("integration_fixture.pdf", date_time=(2026, 1, 1, 0, 0, 0))
        info.compress_type = zipfile.ZIP_DEFLATED
        archive.writestr(info, content)
    return buffer.getvalue()


def _file(plan, name, kind="pdf"):
    path = str(Path(plan["file_root"], name))
    item = {"path": path, "kind": kind, "label": plan["marker"] + "_" + name}
    item["sha256"] = hashlib.sha256(file_bytes(item)).hexdigest()
    plan["files"].append(item)
    return path


def _reports(plan, settings, mode="standard", count=2, group=0):
    month = date.fromisoformat(plan["target_month"] + "-01")
    end = _month(month, 1)
    first = _month(end, -12)
    points = []
    for i in range(count):
        point = _point(plan, group + i)
        points.append(point)
        joined = i % 2 == 0
        _add(plan, TABLES["customer"], cmn_supplypointspecificnum__c=point,
             cmn_businesstype__c="2", cmn_kigyoid_fk__c=f"IT{plan['start_id'] + group + i:012d}",
             cmn_oldcustomernum__c="0011234567890123" if mode != "empty" else "",
             cmn_demandlocationfullname_ref__c=("名" * 1300 if mode == "full" else "結合テスト名義") if mode != "empty" else "",
             cmn_demandlocationaddress__c=("住" * 1300 if mode == "full" else "東京都千代田区（架空）") if mode != "empty" else "",
             recordtypeid="省エネサポートサービス" if joined else "未加入",
             cmn_user_performanceaccountabilityrep__c=f"IT担当{plan['start_id'] + group}",
             org_id=settings.get("org_id", "TEP"), user_org_name=settings.get("org_name", "東京電力エナジーパートナー株式会社"))
        if mode == "zip":
            continue
        _add(plan, TABLES["contract"], qsqb_dcis2_spl_pt_spc_no=point,
             qsqb_dcis2_hvpw_ctrt=2147483647 if mode == "full" else 0 if mode == "empty" and i == 2 else 1600)
        _add(plan, TABLES["import"], supply_point_number=point,
             target_year_month=month.strftime("%Y%m"), create_status="3",
             error_message="", linked_error_message="", linked_date=None)
        current = first
        while current < end and not (mode == "empty" and i == 1):
            values = ["0" if mode == "empty" else str(10 + current.month + slot % 12) for slot in range(48)]
            if mode == "full":
                # 全枠のkW換算値を10桁にし、日別・月別・順位表も整数部のフル桁にする。
                values = [str(900000000 + current.month * 1000000 + current.day * 10000 + slot * 100)
                          for slot in range(48)]
                if current.year == month.year and current.month == month.month and current.day <= 10:
                    # TOP50の月・曜日・時間帯別グラフにも2桁の回数を作る。
                    for slot in range(16, 21):
                        values[slot] = str(990000000 + current.day * 1000 + slot)
            if mode != "empty" and current == month + timedelta(days=14):
                values[34] = "999999999" if mode == "full" else "800"
            _add(plan, TABLES["daily"], t01_kyo_ctn_tok_no=point,
                 t01_get_ymd=current.strftime("%Y%m%d"), t01_kskj_ksu="0", t01_fsij_ksu="0",
                 **dict(zip(SLOTS, values, strict=True)))
            current += timedelta(days=1)
    return points


def _report_row(plan, point, index, status="3", zip_flg=False):
    month = plan["target_month"].replace("-", "")
    joined = index % 2 == 0
    company = next(row["cmn_kigyoid_fk__c"] for row in plan["rows"][TABLES["customer"]]
                   if row["cmn_supplypointspecificnum__c"] == point)
    name = f"{company}_{point}{'_syousapo' if joined else ''}_{month}.pdf"
    path = _file(plan, name) if status == "3" else ""
    _add(plan, TABLES["report"], supply_point_number=point, target_year_month=month,
         company_id=company, syousapo_flg=joined, create_status=status,
         zip_flg=zip_flg, file_name=name if path else "", file_path=path,
         report_created_at=_audit(plan)["created_at"] if path else None, error_message="")


def _zip_inputs(plan, settings, active=True, group=0):
    points = _reports(plan, settings, mode="zip", group=group)
    mixed = {5: "2", 6: "4", 7: "5"} if plan["suite"] == "KT1-3-04" else {}
    for i, point in enumerate(points):
        status = mixed.get(plan["case"], "3") if i else "3"
        _report_row(plan, point, i, status=status, zip_flg=not active)
        if status in ("4", "5"):
            plan["rows"][TABLES["report"]][-1]["error_message"] = (
                "数値変換警告" if status == "4" else "帳票作成エラー")
    if not active:
        name = "existing.zip"
        _add(plan, TABLES["zip"], org_id=settings["org_id"], user_org_name=settings["org_name"],
             sales_user_name=f"IT担当{plan['start_id']}", target_year_month=plan["target_month"].replace("-", ""),
             syousapo_flg=False, create_status="3", file_name=name,
             file_path=_file(plan, name, "zip"), file_created_at=_audit(plan)["created_at"])
        plan["notes"].append("existing.zipは更新なしの比較用。暗号化の検証にはバッチ生成物だけを使用する。")
    return points


def _zip_error(plan):
    for customer in plan["rows"][TABLES["customer"]]:
        normal = customer["cmn_user_performanceaccountabilityrep__c"]
        customer["cmn_user_performanceaccountabilityrep__c"] = "E" * 256
        _recovery_sql(plan, TABLES["customer"],
                      {"cmn_supplypointspecificnum__c": customer["cmn_supplypointspecificnum__c"]},
                      {"cmn_user_performanceaccountabilityrep__c": normal})
    plan["notes"].append("ARVE実績責任担当者を256文字にする。ARVEには格納できるが、生成するZIP名がファイル名上限を超え、DB更新・元PDF削除の前に異常終了する。recovery.sqlで担当者名を戻し、同じバッチを再実行する。")


def _handover(plan, settings):
    number = plan["case"]
    cases = [(19, 0)] if number != 4 else [(19, 0), (38, 10), (19, 20)]
    for unit, offset in cases:
        source = handover_plan(str(unit), start_id=plan["start_id"] + offset,
                               identifiers=settings.get("identifiers"),
                               agreement_category=settings["agreement_category"],
                               energy_code=settings["energy_code"])
        plan["identifiers"].update({f"{key}_{offset}": value for key, value in source["identifiers"].items()})
        for key, rows in source["rows"].items():
            for original in rows:
                row = {name.lower(): value for name, value in original.items()}
                row.update(_audit(plan))
                if key == "handover":
                    row.update(handover_schedule_date=plan["batch_date"].strftime("%Y%m%d"),
                               insert_datetime=_audit(plan)["created_at"] + timedelta(minutes=30))
                    if number == 1:
                        row.update(handover_status="0", handovered_at=_audit(plan)["created_at"])
                if number == 4 and offset == 20 and key == "staff":
                    continue
                plan["rows"].setdefault(HANDOVER_TABLES[key], []).append(row)
    if number == 3:
        target = plan["rows"][HANDOVER_TABLES["handover"]][0]
        conflict = {**plan["rows"][HANDOVER_TABLES["A"]][0], "org_id": target["handover_to_org_id"]}
        plan["rows"][HANDOVER_TABLES["A"]].append(conflict)
        keys = FALLBACK_KEYS[HANDOVER_TABLES["A"]]
        _recovery_sql(plan, HANDOVER_TABLES["A"], {key: conflict[key] for key in keys})
        _recovery_sql(plan, HANDOVER_TABLES["handover"],
                      {key: target[key] for key in ("corporate_number", "handover_from_org_id", "handover_from_user_id")},
                      {"handover_status": "1", "handovered_at": None})
        plan["notes"].append("引継先組織に主キーが衝突する月別建物エネルギー行を置き、引継UPDATEで主キー重複エラーを発生させる。業務更新はロールバックされるが、現行バッチは別トランザクションで引継状態3を記録するため、仕様書の更新ゼロ件とは差がある。recovery.sqlで衝突行削除・予定状態への復帰後に再実行する。")
    plan["commands"].append(_command("sales_user_handover_batch", plan))
    if number == 4:
        plan["manual_actions"].append("正常・建物マスタ不足によるエラー・引継元担当者なしによる予定削除の3法人を確認する。")
    plan["notes"].append("引継用ユーザー・組織・同意ルート・エネルギーマスタは既存検証マスタを使用する。必要に応じて設定JSONのidentifiers等を指定する。")


def _retention(plan, settings):
    from ...domains.periodic_delete.jobs.periodic_delete_job import months_before

    batch_at = plan["batch_at"]
    reference_at = calc_offset_month(
        batch_at, settings.get("cut_off_day", 15),
        settings.get("report_month_offset_before", 3),
        settings.get("report_month_offset_after", 2),
    )
    if plan["case"] in (5, 6):
        # 実行環境の設定が設計と異なる場合でも、期待値は設計日で固定する。
        plan["identifiers"]["configured_reference"] = reference_at.isoformat()
        reference_at = calc_offset_month(batch_at, 16, 3, 2)
        plan["notes"].append("設計では15日まで3か月前、16日から2か月前。実設定と設計の基準日を比較し、差異を記録する。")
    plan["identifiers"]["retention_reference"] = reference_at.isoformat()
    for i, expired in enumerate((False,) if plan["case"] == 1 else (False, True)):
        point = _point(plan, i)
        two = _month(reference_at, -24 - int(expired)).strftime("%Y%m")
        five = _month(reference_at, -60 - int(expired)).strftime("%Y%m")
        six = _month(reference_at, -6 - int(expired)).strftime("%Y%m")
        day = months_before(reference_at, 60) - timedelta(days=int(expired))
        name = f"retention_{i}.zip"
        _add(plan, TABLES["zip"], org_id=settings["org_id"],
             user_org_name=settings["org_name"], sales_user_name=f"IT担当{plan['start_id']}",
             target_year_month=two, syousapo_flg=False, create_status="3",
             file_name=name, file_path=_file(plan, name, "zip"), file_created_at=batch_at)
        _add(plan, TABLES["report"], supply_point_number=point, target_year_month=two,
             syousapo_flg=False, create_status="3", zip_flg=True)
        _add(plan, TABLES["daily"], t01_kyo_ctn_tok_no=point, t01_get_ymd=day.strftime("%Y%m%d"),
             t01_kskj_ksu="0", t01_fsij_ksu="0", **dict.fromkeys(SLOTS, "0"))
        _add(plan, TABLES["import"], supply_point_number=point, target_year_month=five,
             create_status="3", linked_date=None)
        _add(plan, TABLES["historical"], cmn_supplypointspecificnum__c=point, acquisition_year_month=six)
    if plan["case"] in (3, 4):
        expired = plan["rows"][TABLES["zip"]][1]
        error_name = "retention_error.txt"
        error_path = str(Path(plan["file_root"], error_name)) if plan["case"] == 3 else None
        error_row = {**expired, "file_name": error_name, "file_path": error_path}
        plan["rows"][TABLES["zip"]].append(error_row)
        plan["identifiers"].update(error_zip_file_name=error_name, error_zip_file_path=error_path)
        if plan["case"] == 3:
            keys = ZIP_KEYS
            _recovery_sql(plan, TABLES["zip"], {key: error_row[key] for key in keys}, {"file_path": None})
            plan["notes"].append("不正な拡張子のretention_error.txtでZIP削除時にValueErrorを発生させる。実ファイルは作らない。並列処理のため正常ZIPの削除と例外の順序は個別ログを採取し、処理後の残存行と区別する。")
            plan["notes"].append("recovery.sqlで不正行のfile_pathをNULLにして、同じ実行日時で再実行する。パス未設定の行はファイル操作を省略して管理行だけ削除できる。")
        else:
            plan["rows"][TABLES["zip"]].remove(expired)
            plan["files"] = [item for item in plan["files"] if item["path"] != expired["file_path"]]
            plan["notes"].append("正常な期限切れZIP・管理行は削除済み、エラー行のパスはNULLへ修正済み、後続4テーブルは未削除の再実行開始状態を用意する。")
    plan["commands"].append(_command("periodic_delete", plan, timestamp=True))
    plan["notes"].append("切替日と前後の月数設定で補正した実行日時を基準に、保持期間ちょうどの残存行と、期限超過の削除行を用意する。")


def _add_link_point(plan, settings, index, *, existing):
    serial = plan["start_id"] + index
    point = _point(plan, index)
    target = plan["target_month"]
    now = _audit(plan)["created_at"]
    options = LinkOptions(target_month=target, count=1, start_id=serial)
    values = _source_values(serial, point, options, now)
    values = {key: {k.lower(): v for k, v in row.items()} for key, row in values.items()}
    corporate = f"{9800000000000 + serial:013d}"
    org = settings.get("org_id", "TEP")
    building = values["building"]
    building.update(corporate_number=corporate, building_id=corporate + "IT01", org_id=org,
                    agreement_org=org, agreement_category=settings["agreement_category"])
    values["corporate"].update(corporate_number=corporate,
                               company_address_prefecture="13", company_address_city="千代田区（架空）")
    for key in ("corporate", "building", "customer", "management"):
        values[key].update(_audit(plan))
    daily = [{k.lower(): v for k, v in row.items()}
             for row in _daily_rows(point, serial, *options.period(), options, now)]
    for row in daily:
        row.update(_audit(plan))
    for key, table in (("corporate", "corporate"), ("customer", "customer"), ("management", "import"),
                       ("building", "building")):
        plan["rows"].setdefault(TABLES[table], []).append(values[key])
    plan["rows"].setdefault(TABLES["daily"], []).extend(daily)
    _add(plan, TABLES["details"], corporate_number=corporate,
         agreement_category=building["agreement_category"], org_id=org, delete_flg=False)
    if settings.get("user_id"):
        _add(plan, TABLES["staff"], corporate_number=corporate,
             agreement_category=building["agreement_category"], org_id=org,
             user_id=settings["user_id"], consent_receipt_date="20260101", delete_flg=False)
    plan["rows"].setdefault(TABLES["linked"], [])
    if existing:
        upper = {key: {k.upper(): v for k, v in row.items()} for key, row in values.items()}
        for day in daily:
            row = {k.lower(): v for k, v in _existing_linked(upper, {k.upper(): v for k, v in day.items()}).items()}
            row.update(_audit(plan), delete_flg=False, arve_corp_name="上書き前ARVE名義",
                       arve_office_code="999", arve_customer_number="9999999999999")
            plan["rows"][TABLES["linked"]].append(row)
    return values, daily


def _link_batch(plan, settings):
    number = plan["case"]
    first, daily = _add_link_point(plan, settings, 0, existing=number == 1)
    plan["commands"].append(_command("link_customer_30min", plan))
    plan["notes"].append("A後半の紐付けバッチのみ起動する。前半の外部取込は実行しない。起動前にevidence.sqlで全体の対象地点と対象年月を確認する。")
    if number == 1:
        first["management"]["linked_date"] = _audit(plan)["created_at"]
        plan["identifiers"]["linked_point"] = _point(plan, 0)
        plan["notes"].append("紐付け済みの比較用1地点を置く。対象0件で管理行・生データが変わらないことを確認する。")
        return

    second, _ = _add_link_point(plan, settings, 1, existing=True)
    plan["identifiers"].update(insert_point=_point(plan, 0), update_point=_point(plan, 1))
    plan["notes"].append("新規・上書き各1地点。正常時は管理2件の紐付け日時と生データのEP事業所コード3桁＋番号13桁、更新者（実行ユーザー）を確認する。")
    if number == 3:
        row = daily[0]
        slot = SLOTS[6]
        keys = {key: row[key] for key in ("t01_kyo_ctn_tok_no", "t01_get_ymd")}
        _recovery_sql(plan, TABLES["daily"], {**keys, slot: "AB"}, {slot: row[slot]})
        row[slot] = "AB"
        plan["identifiers"].update(error_date=row["t01_get_ymd"], error_column=slot)
        plan["notes"].append("先頭地点の月初日第7枠だけAB。2地点を同じ処理単位で取得し、生データのロールバックと管理2件のエラーを確認する。EPの前後比較後、recovery.sqlで1枠だけ戻して同じコマンドを再実行する。")
    elif number == 4:
        for values in (first, second):
            values["management"]["linked_error_message"] = 'invalid input syntax for type numeric: "AB"'
        plan["notes"].append("再実行後は両地点の紐付けエラーが空欄、紐付け日時が設定済みになることを確認する。")


def _link(plan, settings, *, batch_only=False):
    number = None if batch_only else plan["case"]
    values, daily = _add_link_point(plan, settings, 0, existing=number in (1, 2, 6, 9))
    serial = plan["start_id"]
    building = values["building"]
    corporate = building["corporate_number"]
    point = building["supply_point_number"]
    now = _audit(plan)["created_at"]
    plan["identifiers"].update(corporate_number=corporate, supply_point_number=point,
                               building_id=building["building_id"], ep_office_code=building["ep_office_code"],
                               ep_customer_number=building["ep_customer_number"])
    if number == 3:
        plan["rows"][TABLES["building"]] = []
        plan["manual_actions"].append("画面から、計画JSONのbuilding_id・ep_office_code・ep_customer_number・supply_point_numberで拠点を新規登録してから連携バッチを実行する。")
    if number in (4, 5, 9):
        if number == 9:
            plan["manual_actions"].append("連携直後とCSV登録後で、対象日、同じ拠点の別日、別拠点の同日を比較する。")
        else:
            building["ep_customer_number"] = "0000000000000"
            building["supply_point_number"] = None
            plan["manual_actions"].append("画面で拠点のお客さま番号を計画JSONのep_customer_numberへ更新し、供給地点が設定されたことを確認してからバッチを実行する。")
        if number in (5, 9):
            if number == 5:
                plan["rows"][TABLES["daily"]] = []
            control = {**building, "building_id": corporate + "IT02", "supply_point_number": _point(plan, 1),
                       "ep_customer_number": f"{serial + 1:013d}"}
            plan["rows"][TABLES["building"]].append(control)
            upper = {key: {k.upper(): v for k, v in row.items()} for key, row in values.items()}
            upper["building"] = {key.upper(): value for key, value in control.items()}
            control_day = {**daily[0], "t01_kyo_ctn_tok_no": control["supply_point_number"]}
            linked = {k.lower(): v for k, v in _existing_linked(upper, {k.upper(): v for k, v in control_day.items()}).items()}
            linked.update(_audit(plan), delete_flg=False)
            plan["rows"][TABLES["linked"]].append(linked)
            plan["identifiers"].update(comparison_building_id=control["building_id"],
                                       comparison_supply_point_number=control["supply_point_number"])
            if number == 5:
                plan["notes"].append("更新先地点のEP30分値を置かず、画面同期・連携バッチのどちらでも結合結果0件にする。別拠点に既存生データ1件を置き、件数・監査項目が変わらないことも比較する。")
    if number == 6:
        values["management"]["linked_date"] = now
        plan["manual_actions"].append("画面で拠点を削除後、連携バッチを実行する。画面同期で生データが削除され、バッチ後も再登録されないことを確認する。")
    if number in (2, 9):
        item = {"path": str(Path(plan["file_root"], "upload_30min.csv")), "kind": "csv", "rows": daily}
        if number == 9:
            new_value = "123" if str(daily[0][SLOTS[0]]) != "123" else "124"
            item["rows"] = [{**daily[0], SLOTS[0]: new_value}]
            plan["identifiers"].update(upload_date=daily[0]["t01_get_ymd"], upload_first_slot=new_value)
        item["sha256"] = hashlib.sha256(file_bytes(item)).hexdigest()
        plan["files"].append(item)
        plan["manual_actions"].append("連携後にCSVを登録し、ARVE3項目を確認する。" + (
            "No.2の現行期待値は保持。変更要求の消去はNo.9で判定する。" if number == 2 else
            "変更要求No.106では登録日のみ空欄。現行処理は保持するため差異を記録する。"))
        plan["notes"].append("upload_30min.csvはUTF-8（BOMなし）の供給地点番号形式。画面側に合わせてorg_idはTEPを使用する。")
    plan["commands"].append(_command("link_customer_30min", plan))
    if not batch_only:
        plan["notes"].append("EP管理者でログインする。ユーザー・組織・同意ルートは検証環境の既存マスタを使用し、org_id・user_idを設定する。")


def _command(entrypoint, plan, timestamp=False):
    when = plan["batch_at"].isoformat() if timestamp else plan["batch_date"].isoformat()
    return f"python -m cndx_corp_batch.entrypoints.{entrypoint} --batch-date {when}"


def _prepare_import_noop(plan, settings):
    point = plan["identifiers"]["supply_point_number"]
    _add(plan, TABLES["historical"], cmn_supplypointspecificnum__c=point,
         acquisition_year_month=_month(plan["batch_date"], 1).strftime("%Y%m"))
    # 1～14日起動も含め、既存の古い契約電力が全件削除されるのを防ぐ。
    delete_before = calc_offset_month(plan["batch_date"], settings.get("cut_off_day", 15), -1, 0)
    _add(plan, TABLES["contract"], qsqb_dcis2_spl_pt_spc_no=point, qsqb_dcis2_hvpw_ctrt=1600,
         created_at=datetime.combine(delete_before, datetime.min.time()))
    plan["commands"].insert(0, _command("import_30min_cust", plan))
    plan["notes"].append("A前半のARVE再取込は未来月の履歴、契約電力削除は削除判定日以上のcreated_at、通常・新規EP取込は管理状態3で抑止する。投入時に全ARVE地点の取込対象残存を検査し、残っていれば登録をロールバックする。")
    plan["notes"].append("CronJobは--batch-dateを渡さず実際のJST起動日を使う。準備の--batch-dateはその起動日に合わせ、起動前にcheck_kt1_4_01_a_noop.sqlで全体PASSを確認する。明細のcase_numberは空文字にする。")


def _parallel(plan, settings, *, link_only=False):
    if link_only:
        _link(plan, settings, batch_only=True)
        point = plan["identifiers"]["supply_point_number"]
        _prepare_import_noop(plan, settings)
        # A後半の地点はB/Cに流さない。
        _report_row(plan, point, 0, status="4", zip_flg=True)
        if plan["case"] == 5:
            # B専用地点は紐付け済み。B完了後もzip_flgは維持され、Cの起動順に依存しない。
            report_point = _reports(plan, settings, count=1, group=1)[0]
            plan["rows"][TABLES["import"]][-1]["linked_date"] = _audit(plan)["created_at"]
            _report_row(plan, report_point, 0, status="2", zip_flg=True)
            plan["identifiers"].update(link_point=point, report_point=report_point)
            plan["notes"].append("Bは別の紐付け済み地点の状態2を処理し、状態3・PDF1件を確認する。両地点ともZIP化済み扱いのためCは対象0件。")
        else:
            plan["notes"].append("B/Cは対象0件。紐付け地点のレポート管理を状態4・ZIP化済み扱いにして除外する。")
        plan["commands"].extend(_command(name, plan) for name in ("generate_all_power_report", "user_power_report"))
        plan["notes"].append("electricvis_middle_data_cronjob.yamlの起動順で、A前半は起動して空振りし、A後半だけが紐付け処理を行う。API通信・画面操作は不要。")
        plan["notes"].append("取込完了・未紐付けの1地点と対象月の日別EP30分値を準備する。連携後は生データが日数分登録され、linked_dateが設定される。")
        plan["notes"].append("元仕様のA前半によるARVE・契約電力・EP30分値の取込更新は未検証となる。前半の空振りと後半の紐付け、B/Cの空振りを確認する。")
        return
    number = plan["case"]
    if number in (1, 2, 3, 5):
        points = _reports(plan, settings, group=0)
    if number in (1, 5):
        if number == 5:
            plan["identifiers"].update(import_point=points[0], report_point=points[1])
            plan["manual_actions"].append("取込地点のみ外部応答を準備する。Aの確定前にBの対象登録、A・Bの確定前にCの抽出を行い、各時刻を保存する。")
        for row in plan["rows"][TABLES["import"]]:
            if number == 1 or row["supply_point_number"] == points[0]:
                row["create_status"] = "1"
        for row in plan["rows"][TABLES["customer"]]:
            _add(plan, TABLES["historical"], cmn_supplypointspecificnum__c=row["cmn_supplypointspecificnum__c"],
                 acquisition_year_month=_month(plan["batch_date"], -2).strftime("%Y%m"))
        if number == 1:
            plan["manual_actions"].append("外部検証環境へ本計画の供給地点を含むARVE・EP応答データを用意する。AをAPI利用可能時間に起動し、B/CはAの取込確定前に空振りとなる順序で確認する。")
        plan["notes"].append("Aの外部API・TDVデータはローカルDB投入だけでは準備できない。生成済みの顧客・契約電力・日別実績を連携元の準備値として使用する。")
    else:
        # AのARVE再取得を抑止し、取込完了行により通常・新規顧客の抽出も0件にする。
        for row in list(plan["rows"].get(TABLES["customer"], [])):
            _add(plan, TABLES["historical"], cmn_supplypointspecificnum__c=row["cmn_supplypointspecificnum__c"],
                 acquisition_year_month=_month(plan["batch_date"], 1).strftime("%Y%m"))
    if number in (3, 4):
        points = _zip_inputs(plan, settings, group=100)
        for point in points:
            _add(plan, TABLES["import"], supply_point_number=point,
                 target_year_month=plan["target_month"].replace("-", ""), create_status="3", linked_date=None)
            _add(plan, TABLES["historical"], cmn_supplypointspecificnum__c=point,
                 acquisition_year_month=_month(plan["batch_date"], 1).strftime("%Y%m"))
    if number in (2, 3):
        plan["manual_actions"].append("Bの作成が未完了の間にCの対象取得を実行し、B作成分が同じ試行でZIP対象に入らないことを確認する。ケース3はC専用の別担当者の完了済み2PDFが対象。")
    plan["commands"].extend(_command(name, plan) for name in ("import_30min_cust", "generate_all_power_report", "user_power_report"))
    plan["notes"].append("3コマンドはCronJobで同時起動する。厳密な空振りの再現には対象取得のタイミング制御が必要。DBには対象ケース以外の対象行を置かない。")


def build_plan(suite, case, *, batch_at=None, settings=None, output_dir=Path("output/integration"), link_only=False):
    settings = {**DEFAULT_SETTINGS, **(settings or {})}
    settings["identifiers"] = {**DEFAULT_SETTINGS["identifiers"], **(settings.get("identifiers") or {})}
    catalog = load_catalog()
    if suite not in catalog:
        raise ValueError(f"不明な仕様書: {suite}")
    if str(case) not in {str(row["number"]) for row in catalog[suite]["cases"]}:
        raise ValueError(f"{suite}のケース番号が不正です: {case}")
    number = int(case)
    if link_only and (suite != "KT1-4-01" or number not in (1, 5)):
        raise ValueError("--link-onlyはKT1-4-01のケース1・5専用です")
    boundary_day = {5: 15, 6: 16}.get(number) if suite == "KT1-3-06" else None
    default_day = 10 if suite in ("KT1-3-02", "KT1-3-03", "KT1-3-04") and number == 1 else 16
    batch_at = batch_at or datetime(2026, 12, boundary_day or default_day, 2)
    if not isinstance(batch_at, datetime) or batch_at.tzinfo is not None:
        raise ValueError("batch-dateはタイムゾーンなしの日時を指定してください")
    if boundary_day and batch_at.day != boundary_day:
        raise ValueError(f"定期削除ケース{number}は{boundary_day}日を指定してください")
    suffix = suite.replace("KT1-", "").replace("-", "")
    start_id = int(suffix) * 1000 + number * 30
    marker = f"it_{suite}_{number}"
    cutoff = settings.get("cut_off_day", 15)
    offset = settings.get("report_month_offset_before", 3) if batch_at.day < cutoff else settings.get("report_month_offset_after", 2)
    month = _month(batch_at, -offset)
    plan = {
        "suite": suite, "case": number, "source": catalog[suite]["source"],
        "sheet": catalog[suite]["sheet"],
        "specification": next(row for row in catalog[suite]["cases"] if row["number"] == number),
        "marker": marker, "start_id": start_id, "batch_at": batch_at,
        "schema": settings.get("schema", "db_corp"),
        "batch_date": batch_at.date(), "target_month": month.strftime("%Y-%m"),
        "file_root": str((Path(output_dir) / f"{suite}_{number}" / "files").resolve()),
        "identifiers": {}, "rows": {}, "files": [], "commands": [], "manual_actions": [],
        "notes": ["マスタデータ_r1.xlsxは既存マスタの参照資料として扱い、一括投入・上書きしない。"],
        "zip_month_settings": {
            "final_meter_reading_date": cutoff - 1,
            "offset_month_1": settings.get("report_month_offset_before", 3),
            "offset_month_2": settings.get("report_month_offset_after", 2),
        },
        "environment": {
            "CUT_OFF_DAY": str(cutoff), "REPORT_MONTH_OFFSET_BEFORE": str(settings.get("report_month_offset_before", 3)),
            "REPORT_MONTH_OFFSET_AFTER": str(settings.get("report_month_offset_after", 2)),
        },
    }
    if link_only:
        # 通常モードとの識別キー・所有者・計画出力の衝突を避ける。
        plan.update(execution_mode="link_only", marker=marker + "_link_only", start_id=start_id + 20,
                    file_root=str((Path(output_dir) / f"{suite}_{number}_link_only" / "files").resolve()))
    plan["environment"]["REPORT_OUTPUT_DIR"] = str(Path(plan["file_root"]).parent / "generated_reports")
    plan["environment"]["USER_POWER_REPORT_FILE_PATH"] = str(Path(plan["file_root"]).parent / "generated_zips")
    plan["notes"].append("バッチ側のDB接続設定は準備PGとは別。commandsは参考であり自動実行しない。environmentの対象年月設定もバッチ側へ合わせる。")
    if suite == "KT1-3-02":
        _link_batch(plan, settings)
    elif suite == "KT1-3-03":
        mode = "full" if number in REPORT_GROUPS["full"] else "empty" if number in REPORT_GROUPS["zero"] else "standard"
        points = _reports(plan, settings, mode=mode, count=3 if mode == "empty" else 2)
        if number == 21:
            row = plan["rows"][TABLES["daily"]][-1]
            keys = {key: row[key] for key in ("t01_kyo_ctn_tok_no", "t01_get_ymd")}
            _recovery_sql(plan, TABLES["daily"], keys, {SLOTS[0]: row[SLOTS[0]]})
            row[SLOTS[0]] = "AB"
            plan["identifiers"].update(normal_point=points[0], warning_point=points[1], warning_date=row["t01_get_ymd"])
            plan["commands"].append(_command("user_power_report", plan))
            plan["manual_actions"].append("帳票作成後、状態3・4とPDF一覧を保存してからZIP作成を実行する。")
        if 5 <= number <= 12:
            plan["identifiers"]["report_files"] = {
                point: f"{customer['cmn_kigyoid_fk__c']}_{point}{'_syousapo' if i == 0 else ''}_{plan['target_month'].replace('-', '')}.pdf"
                for i, (point, customer) in enumerate(zip(points, plan["rows"][TABLES["customer"]], strict=True))
            }
            plan["notes"].append("整数部のフル桁用。全48枠の入力は9桁、kW換算後は10桁。日別電力量は11桁、月別電力量は13桁。TOP10・50位も10桁、TOP50の月・曜日・時間帯別の最多回数は2桁。小数部は対象外。")
        if mode == "empty":
            plan["identifiers"].update(zip(("zero_usage", "no_daily_rows", "zero_contract"), points, strict=True))
            plan["notes"].append("ゼロ電力量・実績なし・契約電力ゼロの3地点が抽出対象。実績なし・契約電力ゼロは変換時のエラーとPDF有無を確認する。")
        if number == 1:
            for row in plan["rows"][TABLES["import"]]:
                row["create_status"] = "1"
            plan["notes"].append("日付だけでは対象0件にならないため、取込未完了の管理行で対象を除外する。日付範囲はCronJob側でも設定する。")
        if number == 3:
            customer = plan["rows"][TABLES["customer"]][0]
            normal_company = customer["cmn_kigyoid_fk__c"]
            # ARVE側のVARCHAR(1300)には入るが、転記先の企業IDはVARCHAR(14)。
            customer["cmn_kigyoid_fk__c"] += "X"
            plan["identifiers"].update(error_supply_point=points[0],
                                       error_company_id=customer["cmn_kigyoid_fk__c"])
            _recovery_sql(plan, TABLES["customer"], {"cmn_supplypointspecificnum__c": points[0]},
                          {"cmn_kigyoid_fk__c": normal_company})
            comparison = _reports(plan, settings, mode="zip", count=1, group=10)[0]
            _report_row(plan, comparison, 0, zip_flg=True)
            plan["notes"].append("先頭地点のARVE企業IDを15文字にして、作成対象登録SQLの転記先company_id（VARCHAR(14)）で桁数超過エラーを発生させる。例外注入は不要。登録トランザクションがロールバックされ、ワーカー・PDF作成へ進まずバッチが異常終了する。")
            plan["notes"].append("比較用にZIP化済みのレポート管理行・既存PDFを1件置く。recovery.sqlで企業IDを14文字へ戻せる。")
        if number == 4:
            for i, point in enumerate(points):
                _report_row(plan, point, i, status="5")
            plan["rows"][TABLES["contract"]][1]["qsqb_dcis2_hvpw_ctrt"] = 0
            _recovery_sql(plan, TABLES["contract"], {"qsqb_dcis2_spl_pt_spc_no": points[1]},
                          {"qsqb_dcis2_hvpw_ctrt": 1600})
            plan["notes"].append("状態5の2地点のうち片方を契約電力0にする。再実行で正常地点は状態3、契約電力0は帳票変換のValueErrorで状態5となる。recovery.sqlで契約電力を戻して再実行できる。現行処理は失敗時にも予定ファイルパスを記録するため、エラー行のパス空白という期待とは差がある。")
        plan["commands"].insert(0, _command("generate_all_power_report", plan))
    elif suite == "KT1-3-04":
        _zip_inputs(plan, settings, active=number != 1)
        if number == 3:
            _zip_error(plan)
        plan["commands"].append(_command("user_power_report", plan))
        plan["notes"].append("同じ担当者の加入・未加入2地点のうち状態3だけに検証用PDFを置く。帳票内容はKT1-3-03で確認する。")
        if number == 1:
            plan["notes"].append("現行ZIP対象SQLは日付だけで除外しないため、ZIP化済フラグで対象0件にする。日付範囲はCronJob側でも設定する。")
    elif suite == "KT1-3-05":
        _handover(plan, settings)
    elif suite == "KT1-3-06":
        _retention(plan, settings)
    elif suite == "KT1-4-01":
        _parallel(plan, settings, link_only=link_only)
    elif number <= 6 or number == 9:
        _link(plan, settings)
        if number in (1, 2, 9):
            _prepare_import_noop(plan, settings)
            plan["notes"].append("electricvis_middle_data_cronjob.yamlの前半は空振りし、後半で既存生データのARVE3項目を上書きする。")
    else:
        primary = settings["rep_org_id"]
        comparison = settings["comparison_org_id"]
        # 旧2社の識別キーを維持し、追加地点も次ケースの開始番号（+30）より前に収める。
        organizations = [
            (primary, settings["rep_org_name"], 0),
            ("REPKAY", "ケイウッドエナジーソリューション株式会社", 2),
            ("REPPER", "パーソルマーケティング株式会社", 4),
            (comparison, settings["comparison_org_name"], 10),
            ("REPVED", "ヴェーダエナジーソリューション株式会社", 6),
        ]
        org_ids = [org for org, _, _ in organizations]
        if len(set(org_ids)) != len(org_ids):
            raise ValueError("検索対象REPはそれぞれ別の組織を指定してください")
        for org, name, group in organizations:
            _zip_inputs(plan, {**settings, "org_id": org, "org_name": name}, group=group)
        plan["identifiers"].update(search_org_id=primary, comparison_org_id=comparison,
                                   search_org_ids=org_ids)
        plan["commands"].append(_command("user_power_report", plan))
        plan["manual_actions"].append("先にZIP作成バッチを実行し、その生成結果を画面で検索・ダウンロードする。ログインは既存のEP管理者（ケース7）またはREP管理者（ケース8）を使う。")
        plan["manual_actions"].append("ケース7はEP画面で5社を順に選択し、各社のZIP2件を検索・ダウンロードする。ケース8は各社のREP管理者でログインし、自社のZIP2件だけが表示され、ダウンロードできることを確認する。")
        plan["notes"].append("REPITM・REPKAY・REPPER・REPSEK・REPVEDの5社（REPITM/REPSEKは設定で変更可）に加入・未加入PDFを各1件、計10件置く。ZIP作成後は各社2件、計10件。組織検索で他組織のZIPが混入しないことも確認する。受領マスタにはREPKEYではなくREPKAYが登録されている。プルダウンは実環境で確認する。")
    if suite in ("KT1-3-02", "KT1-3-03", "KT1-3-04", "KT1-3-05", "KT1-3-06") and number == 4:
        plan["notes"].append("ケース4は再実行開始時の状態を準備する。ケース3からの実際の失敗履歴も確認する場合は、ケース3を実行後にrecovery.sqlで原因だけを取り除き、reset・再投入をせず同じケース3のバッチを再実行する。")
    return plan


def evidence_sql(plan):
    """実行前後に同じ条件で比較できる参照SQL。準備PGでは実行しない。"""
    rows = plan["rows"]
    lines = [f"-- {plan['suite']} No.{plan['case']} / {plan['batch_at']} / {plan['target_month']}"]

    def emit(statement):
        lines.append(str(statement.compile(
            dialect=postgresql.dialect(paramstyle="named"), compile_kwargs={"literal_binds": True})) + ";")

    def snapshot(name, key, values, *, before=None, fields=()):
        table = sql_table(name, column(key), schema=plan["schema"])
        condition = table.c[key] < before if before else table.c[key].in_(sorted(set(values)))
        columns = [column(k) for k in fields] if fields else [literal_column("*")]
        statement = select(literal(name).label("source_table"), *columns).select_from(table).where(condition)
        if fields:
            statement = statement.order_by(*columns)
        lines.append(f"-- {name}")
        emit(statement)

    def source(kind, *keys):
        return sql_table(TABLES[kind], *(column(key) for key in keys), schema=plan["schema"])

    month = plan["target_month"].replace("-", "")
    if plan["suite"] == "KT1-3-02":
        # 連携バッチはケース外の未紐付け地点も処理する。
        m = source("import", "supply_point_number", "target_year_month", "create_status", "linked_date")
        b = source("building", "supply_point_number", "delete_flg")
        point = m.c.supply_point_number
        active = select(b.c.supply_point_number).where(
            b.c.supply_point_number == point, b.c.delete_flg.is_(False)).exists()
        emit(select(m.c.target_year_month, point).where(
            m.c.target_year_month == month, m.c.create_status == "3", m.c.linked_date.is_(None),
            point > "", active).order_by(point))
    if plan["suite"] == "KT1-3-03":
        # 地点で絞ると他ケースの処理対象を見落とす。登録と再処理を別々に数える。
        customer = source("customer", "cmn_supplypointspecificnum__c")
        keys = ("supply_point_number", "target_year_month", "create_status")
        imported, report = source("import", *keys), source("report", *keys)
        point = imported.c.supply_point_number
        exists = select(report.c.supply_point_number).where(
            report.c.supply_point_number == point, report.c.target_year_month == month).exists()
        emit(select(func.count().label("new_targets")).select_from(
            customer.join(imported, customer.c.cmn_supplypointspecificnum__c == point)).where(
                imported.c.target_year_month == month, imported.c.create_status == "3", ~exists))
        emit(select(func.count().label("pending_targets")).select_from(report).where(
            report.c.target_year_month == month, report.c.create_status.in_(("2", "5"))))

    if plan["suite"] == "KT1-3-05":
        corps = [row["corporate_number"] for row in rows[HANDOVER_TABLES["handover"]]]
        for name in HANDOVER_TABLES.values():
            snapshot(name, "corporate_number", corps)
    elif plan["suite"] == "KT1-3-06":
        # ログは全地点の削除件数。境界の比較行も別に残す。
        for kind, keys in (
            ("zip", ("target_year_month", "file_id", "file_name")),
            ("report", ("target_year_month", "supply_point_number")),
            ("daily", ("t01_get_ymd", "t01_kyo_ctn_tok_no")),
            ("import", ("target_year_month", "supply_point_number")),
            ("historical", ("acquisition_year_month", "cmn_supplypointspecificnum__c")),
        ):
            name = TABLES[kind]
            snapshot(name, keys[0], [], before=rows[name][0][keys[0]], fields=keys)
            key = "sales_user_name" if kind == "zip" else keys[1]
            snapshot(name, key, [row[key] for row in rows[name]])
    else:
        customers = rows[TABLES["customer"]]
        points = [row["cmn_supplypointspecificnum__c"] for row in customers]
        for kind, key in (("customer", "cmn_supplypointspecificnum__c"),
                          ("contract", "qsqb_dcis2_spl_pt_spc_no"), ("import", "supply_point_number"),
                          ("daily", "t01_kyo_ctn_tok_no"), ("historical", "cmn_supplypointspecificnum__c"),
                          ("report", "supply_point_number")):
            snapshot(TABLES[kind], key, points)
        if TABLES["building"] in rows:
            corps = [r["corporate_number"] for r in rows[TABLES["corporate"]]]
            snapshot(TABLES["corporate"], "corporate_number", corps)
            snapshot(TABLES["building"], "corporate_number", corps)
            snapshot(TABLES["linked"], "corp_number", corps)
        if TABLES["building"] not in rows or plan["suite"] == "KT1-4-01":
            sales = [row["cmn_user_performanceaccountabilityrep__c"] for row in customers
                     if row.get("cmn_user_performanceaccountabilityrep__c")]
            snapshot(TABLES["zip"], "sales_user_name", sales + [f"IT担当{plan['start_id']}"])
    return "\n".join(lines) + "\n"


def build_group_plan(group, **kwargs):
    """帳票No.0～7の確認に共通するデータを1組だけ準備する。"""
    if group not in REPORT_GROUPS:
        raise ValueError(f"不明なKT1-3-03のグループ: {group}")
    numbers = REPORT_GROUPS[group]
    # 個別指定のケース5/13と同じキー・作成者・出力先を使い、二重投入を防ぐ。
    plan = build_plan("KT1-3-03", numbers[0], **kwargs)
    plan.update(group=group, case_numbers=list(numbers),
                specifications=[row for row in load_catalog()["KT1-3-03"]["cases"] if row["number"] in numbers])
    plan["notes"].append(f"ケース{numbers[0]}～{numbers[-1]}の共通データ。準備後にcommandsのバッチを1回起動し、同じ帳票のNo.0～7を各ケースで確認する。データ・出力先は個別ケース{numbers[0]}と共用する。")
    return plan


def _zip_seed_rows(connection, table, rows, *, cleanup):
    """DB側で採番しないZIP管理表だけ、投入トランザクション内でIDを割り当てる。"""
    file_id = next((c for c in table.c if c.name.lower() == "file_id"), None)
    if file_id is None:
        raise ValueError(f"{table.name}にfile_id列がありません。接続先のテーブル定義を確認してください")
    # PostgreSQLの整数主キーはDEFAULTもIDENTITYもないと自動採番されない。
    if (file_id.server_default is not None or file_id.identity is not None
            or file_id.default is not None
            or (connection.dialect.name == "sqlite" and table.autoincrement_column is file_id)):
        return rows

    # PostgreSQLでは空表・主キーなしでもMAX取得からINSERTまで他の書込みと競合させない。
    if not cleanup and connection.dialect.name == "postgresql":
        qualified = connection.dialect.identifier_preparer.format_table(table)
        connection.exec_driver_sql(f"LOCK TABLE {qualified} IN SHARE ROW EXCLUSIVE MODE NOWAIT")
    explicit = [int(value) for row in rows for key, value in row.items()
                if key.lower() == "file_id" and value is not None]
    if not cleanup and len(set(explicit)) != len(explicit):
        raise ValueError("ZIP管理のfile_idが重複しています。seed_defaultsの固定file_idを外してください")
    last = max(0, int(connection.scalar(select(func.max(file_id))) or 0), *explicit)
    for row in rows:
        if not any(k.lower() == "file_id" for k in row):
            last += 1
            row[file_id.name] = last
    return rows


def apply_plan(connection, plan, settings, *, reset=False, cleanup=False):
    """呼出元のトランザクションで投入する。既存キーの他者データは変更しない。"""
    metadata = MetaData()
    if plan["suite"] == "KT1-3-03" and plan["case"] == 3 and not cleanup:
        report = Table(TABLES["report"], metadata, schema=settings.get("schema", "db_corp"),
                       autoload_with=connection)
        column = next((c for c in report.c if c.name.lower() == "company_id"), None)
        if column is None or not isinstance(column.type, String) or column.type.length != 14:
            raise ValueError("ケース3のエラー再現にはt_power_report_mng_info.company_idがVARCHAR(14)である必要があります")
    tables = {name: Table(name, metadata, schema=settings.get("schema", "db_corp"),
                          autoload_with=connection) for name, rows in plan["rows"].items() if rows}
    handovers = {r["corporate_number"]: r for r in plan["rows"].get(HANDOVER_TABLES["handover"], [])}
    prepared = []
    deletions = []
    for name, table in tables.items():
        defaults = settings.get("seed_defaults", {}).get(name, {})
        actual = {c.name.lower(): c.name for c in table.c}
        key_names = tuple(c.name for c in table.primary_key.columns)
        inputs = ({**defaults, **values} for values in plan["rows"][name])
        if name == TABLES["zip"]:
            # 再投入・削除では採番方式にかかわらず同一の業務キーで照合する。
            key_names = ZIP_KEYS
            inputs = _zip_seed_rows(connection, table, list(inputs), cleanup=cleanup)
        elif not key_names:
            key_names = FALLBACK_KEYS.get(name, ())
        if not key_names:
            raise ValueError(f"{name}の主キーを取得できず、代替の識別キーも未定義です")
        seen = set()
        for values in inputs:
            row = prepare_row(table, values)
            missing = [k for k in key_names if row.get(actual.get(k.lower())) in (None, "")]
            if missing:
                raise ValueError(f"{name}の識別キーが投入行にありません（{', '.join(missing)}）")
            identity = tuple(row[actual[k.lower()]] for k in key_names)
            if identity in seen:
                raise ValueError(f"{name}の投入予定行で識別キーが重複しています")
            seen.add(identity)
            prepared.append((table, row))
            key = dict(zip((k.lower() for k in key_names), identity))
            keys = [key]
            # 引継ぎ後は集計等の組織IDと担当者のユーザーIDが主キー内で変わる。
            target = handovers.get(key.get("corporate_number"))
            if target and name != HANDOVER_TABLES["F"] and key.get("org_id") == target["handover_from_org_id"]:
                moved = {**key, "org_id": target["handover_to_org_id"]}
                if name == HANDOVER_TABLES["staff"]:
                    moved["user_id"] = target["handover_to_user_id"]
                if moved != key:
                    keys.append(moved)
            for candidate in keys:
                condition = [table.c[actual[k]] == v for k, v in candidate.items()]
                owner = table.c[actual["created_by"]]
                old = connection.execute(select(owner).where(*condition).limit(2)).scalars().all()
                if len(old) > 1:
                    raise ValueError(f"{name}の識別キーが複数行に一致しました。処理を中止します")
                if old and not (reset or cleanup):
                    raise ValueError(f"{name}に既存キーがあります。必要なら--resetを指定してください")
                if old and old[0] != plan["marker"]:
                    raise ValueError(f"{name}に準備PG以外のデータがあります。削除を中止します")
                if old:
                    deletions.append(table.delete().where(*condition, owner == plan["marker"]))
    if reset or cleanup:
        for statement in reversed(deletions):
            connection.execute(statement)
    if not cleanup:
        for table, row in prepared:
            if table.name == TABLES["zip"]:
                file_id = next(c for c in table.c if c.name.lower() == "file_id")
                if file_id.name in row and connection.scalar(
                    select(func.count()).select_from(table).where(file_id == row[file_id.name])
                ):
                    raise ValueError("ZIP管理のfile_idが既に存在します。seed_defaultsの固定file_idを確認してください")
            connection.execute(table.insert(), row)
        if plan.get("execution_mode") == "link_only" or (plan["suite"] == "KT1-4-02" and plan["case"] in (1, 2, 9)):
            customer = tables[TABLES["customer"]]
            management = tables[TABLES["import"]]
            completed = select(management.c.supply_point_number).where(
                management.c.supply_point_number == customer.c.cmn_supplypointspecificnum__c,
                management.c.target_year_month == plan["target_month"].replace("-", ""),
                management.c.create_status == "3",
            ).exists()
            remaining = connection.execute(select(customer.c.cmn_supplypointspecificnum__c)
                                           .where(~completed).limit(10)).scalars().all()
            if remaining:
                raise ValueError("A前半のEP取込対象が残っています。既存ARVE地点の対象年月の取込完了管理を確認してください: "
                                 + ", ".join(remaining))
    return {name: len(rows) for name, rows in plan["rows"].items()}


def execute_plan(engine, plan, settings, *, reset=False, cleanup=False):
    """DB失敗時は今回作成・置換した入力ファイルも元に戻す。"""
    backups = {}
    try:
        with engine.begin() as connection:
            for item in plan["files"]:
                path = Path(item["path"])
                if path.resolve().parent != Path(plan["file_root"]).resolve():
                    raise ValueError("入力ファイルがケース用ディレクトリの外です")
                old = path.read_bytes() if path.exists() else None
                if old is not None:
                    if not (reset or cleanup):
                        raise ValueError(f"入力ファイルが既に存在します: {path}")
                    # 旧版のShift_JIS CSVも、内容が生成予定のCSVと完全一致する場合だけ移行できる。
                    legacy_csv = item["kind"] == "csv" and old == file_bytes(item).decode("utf-8").encode("cp932")
                    if hashlib.sha256(old).hexdigest() != item["sha256"] and not legacy_csv:
                        raise ValueError(f"入力ファイルが変更されているため停止します: {path}")
                backups[path] = old
            result = apply_plan(connection, plan, settings, reset=reset, cleanup=cleanup)
            for item in plan["files"]:
                path = Path(item["path"])
                if cleanup:
                    path.unlink(missing_ok=True)
                else:
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_bytes(file_bytes(item))
        return result
    except Exception:
        for path, content in backups.items():
            if content is None:
                path.unlink(missing_ok=True)
            else:
                path.write_bytes(content)
        raise


def main(suite=None, argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    if suite is None:
        parser.add_argument("--suite", choices=tuple(load_catalog()), required=True)
    parser.add_argument("--list", action="store_true", help="ケース一覧を表示")
    target = parser.add_mutually_exclusive_group()
    target.add_argument("--case", type=int, help="Excelのケース番号")
    target.add_argument("--group", choices=tuple(REPORT_GROUPS), help="KT1-3-03の共通データ: full=5～12、zero=13～20")
    parser.add_argument("--link-only", action="store_true", help="KT1-4-01/1・5：A前半は空振り、A後半は紐付けを実施。5はBも帳票1件を作成")
    parser.add_argument("--db-config", type=Path)
    parser.add_argument("--batch-date", type=datetime.fromisoformat, help="実行日時。既定2026-12-16T02:00:00、日付範囲外のケース1は12月10日、定期削除ケース5は12月15日")
    parser.add_argument("--output-dir", type=Path, default=Path("output/integration"))
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--apply", action="store_true", help="DB登録と入力ファイル作成を実行")
    mode.add_argument("--dry-run", action="store_true", help="計画JSONと確認・復旧用SQLを出力（既定、DB更新なし）")
    repeat = parser.add_mutually_exclusive_group()
    repeat.add_argument("--reset", action="store_true", help="準備PG自身の既存キーを再投入")
    repeat.add_argument("--cleanup", action="store_true", help="準備PG自身の既存キーと入力ファイルを削除")
    args = parser.parse_args(argv)
    suite = suite or args.suite
    if args.list:
        for item in load_catalog()[suite]["cases"]:
            print(f"{item['number']}: {item['category']} / {item['content']}")
        return 0
    if args.case is None and args.group is None:
        parser.error("--caseまたは--groupが必要です")
    if args.group and suite != "KT1-3-03":
        parser.error("--groupはKT1-3-03専用です")
    if (args.reset or args.cleanup) and not args.apply:
        parser.error("--reset/--cleanupには--applyが必要です")
    if args.apply and args.db_config is None:
        parser.error("--applyには--db-configが必要です")
    settings = json.loads(args.db_config.read_text(encoding="utf-8-sig")) if args.db_config else {}
    try:
        options = {"batch_at": args.batch_date, "settings": settings, "output_dir": args.output_dir,
                   "link_only": args.link_only}
        plan = build_group_plan(args.group, **options) if args.group else build_plan(suite, args.case, **options)
        folder = Path(plan["file_root"]).parent
        folder.mkdir(parents=True, exist_ok=True)
        # DB更新前に計画を保存し、後から何を投入したか確認できるようにする。
        path = folder / ("cleanup_plan.json" if args.cleanup else "plan.json")
        path.write_text(json.dumps(plan, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
        if not args.cleanup:
            (folder / "evidence.sql").write_text(evidence_sql(plan), encoding="utf-8")
        if plan.get("recovery_sql") and not args.cleanup:
            (folder / "recovery.sql").write_text("BEGIN;\n" + "\n".join(plan["recovery_sql"]) + "\nCOMMIT;\n", encoding="utf-8")
        if args.apply:
            url = settings.get("url") or os.getenv(settings.get("url_env", "DATABASE_URL"))
            if not url:
                raise ValueError("DB接続先は設定JSONのurl/url_envで指定してください")
            engine = create_engine(url)
            try:
                execute_plan(engine, plan, settings, reset=args.reset, cleanup=args.cleanup)
            finally:
                engine.dispose()
        print(f"{'削除完了' if args.cleanup else '投入完了' if args.apply else '計画作成（DB接続なし）'}: {path}")
        if plan.get("recovery_sql") and not args.cleanup:
            print(f"復旧用SQL（自動実行なし）: {folder / 'recovery.sql'}")
        print(json.dumps({name: len(rows) for name, rows in plan['rows'].items()}, ensure_ascii=False))
        for note in plan["manual_actions"] + plan["notes"]:
            print(note)
        return 0
    except (ValueError, TypeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    raise SystemExit(main())
