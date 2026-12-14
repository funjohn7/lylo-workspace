"""Import the Ops roster and resolve a phone only on an unambiguous match."""
from datetime import date, datetime, time
from io import BytesIO
import json
import re
from zipfile import BadZipFile, ZipFile

from openpyxl import load_workbook
from openpyxl.utils.exceptions import InvalidFileException
from autoentry import morpheus

LIMIT = 10 * 1024 * 1024
IDS = {"driverid", "drivercode", "driverusername", "username", "edsno", "司机编号", "司机id"}
NAMES = {"drivername", "driver", "name", "fullname", "司机", "司机姓名", "姓名"}


def key(value):
    return " ".join(str(value or "").split()).casefold()


def header(value):
    return re.sub(r"[\W_]+", "", key(value))


def identifiers(fields):
    columns = [(header(item["column"]), key(item["value"])) for item in fields]
    ids = {value for label, value in columns if label in IDS and value}
    # The Ops daily roster calls this column ID, alongside Name, Carplate and Number.
    if not ids and {"id", "name", "carplate", "number"} <= {label for label, _ in columns}:
        ids = {value for label, value in columns if label == "id" and value}
    return sorted(ids)


def phone(value):
    raw = str(value or "").strip()
    if re.fullmatch(r"65[89]\d{7}", re.sub(r"[\s()-]", "", raw)):
        raw = "+" + raw
    return morpheus.mobile(raw)


def parse(contents):
    if len(contents) > LIMIT:
        raise ValueError("文件超过 10 MB / Workbook exceeds 10 MB")
    rows = []
    found = False
    try:
        with ZipFile(BytesIO(contents)) as archive:
            if sum(item.file_size for item in archive.infolist()) > 75 * 1024 * 1024:
                raise ValueError("Excel 解压后体积过大 / Expanded workbook is too large")
        book = load_workbook(BytesIO(contents), read_only=True, data_only=True, keep_links=False)
    except (BadZipFile, InvalidFileException, KeyError, OSError):
        raise ValueError("请上传有效的 .xlsx 文件 / Upload a valid .xlsx workbook") from None
    try:
        for sheet in book.worksheets:
            if (sheet.max_column or 0) > 250 or (sheet.max_row or 0) > 25000:
                raise ValueError("Excel 行列过多 / Workbook has too many rows or columns")
            columns = None
            for line, values in enumerate(sheet.values, 1):
                if columns is None:
                    headers = [header(v) for v in values]
                    if "number" not in headers or line > 25:
                        if line >= 25:
                            break
                        continue
                    if headers.count("number") != 1:
                        raise ValueError("同一工作表有多个 Number 列 / Multiple Number columns on one sheet")
                    labels = [str(value).strip() if value is not None else "" for value in values]
                    columns = headers
                    found = True
                    continue
                if not any(value is not None and value != "" for value in values):
                    continue
                fields = [
                    {"column": label or f"Column {i}", "value": value.isoformat() if isinstance(value, (date, datetime, time)) else value}
                    for i, (label, value) in enumerate(zip(labels, values), 1)
                ]
                number = phone(values[columns.index("number")])
                ids = identifiers(fields)
                names = sorted({key(value) for kind, value in zip(columns, values) if kind in NAMES and key(value)})
                rows.append((sheet.title, line, number, ids, names, fields))
                if len(rows) > 25000:
                    raise ValueError("Excel 记录过多 / Workbook has too many records")
    finally:
        book.close()
    if not found or not rows:
        raise ValueError("找不到含有数据的 Number 列 / No populated sheet with a Number column")
    return rows


def install(db):
    db.executescript("""
        CREATE TABLE IF NOT EXISTS contact_uploads (
            id INTEGER PRIMARY KEY, uploaded_at TEXT NOT NULL, filename TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS contact_rows (
            upload_id INTEGER NOT NULL, sheet TEXT NOT NULL, line INTEGER NOT NULL,
            phone TEXT NOT NULL, ids TEXT NOT NULL, names TEXT NOT NULL, fields TEXT NOT NULL,
            PRIMARY KEY(upload_id,sheet,line)
        );
    """)

    legacy = db.execute("SELECT upload_id,sheet,line,fields FROM contact_rows WHERE ids='[]' "
                        "AND upload_id=(SELECT MAX(id) FROM contact_uploads)").fetchall()
    with db:
        db.executemany("UPDATE contact_rows SET ids=? WHERE upload_id=? AND sheet=? AND line=?",
                       ((json.dumps(ids), upload, sheet, line) for upload, sheet, line, fields in legacy
                        for ids in [identifiers(json.loads(fields))] if ids))


def store(db, filename, rows):
    with db:
        upload = db.execute("INSERT INTO contact_uploads(uploaded_at,filename) VALUES(?,?)",
                            (morpheus.now().isoformat(), filename)).lastrowid
        db.executemany("INSERT INTO contact_rows VALUES(?,?,?,?,?,?,?)",
                       ((upload, sheet, line, number, json.dumps(ids), json.dumps(names),
                         json.dumps(fields, ensure_ascii=False))
                        for sheet, line, number, ids, names, fields in rows))


def active(db):
    upload = db.execute("SELECT id, filename, uploaded_at FROM contact_uploads ORDER BY id DESC LIMIT 1").fetchone()
    if not upload:
        return None, []
    entries = db.execute("""SELECT phone,ids,names,
        CASE WHEN phone <> '' THEN 1 ELSE EXISTS (
            SELECT 1 FROM json_each(contact_rows.fields) AS field
            WHERE lower(trim(json_extract(field.value,'$.column')))='number'
            AND trim(CAST(json_extract(field.value,'$.value') AS TEXT)) <> ''
        ) END
        FROM contact_rows WHERE upload_id=?""", (upload[0],))
    rows = [(number, json.loads(ids), json.loads(names), has_value)
            for number, ids, names, has_value in entries]
    info = {"filename": upload[1], "timestamp": upload[2], "rows": len(rows),
            "valid_numbers": sum(bool(row[0]) for row in rows),
            "without_identity": sum(not (row[1] or row[2]) for row in rows)}
    # Empty extra shift rows are not alternate contact numbers. Keep nonempty,
    # malformed values in the resolver so a genuine conflict still blocks sending.
    return info, [(number,ids,names) for number,ids,names,has_value in rows if has_value]


def enrich(roster, records):
    from collections import Counter, defaultdict
    by_id, by_name = defaultdict(list), defaultdict(list)
    roster_names = Counter(key(row["name"]) for row in roster)
    for number, ids, names in records:
        for ident in ids:
            by_id[ident].append(number)
        # Rows with explicit IDs can only be matched by ID, even if the name matches.
        if not ids:
            for name in names:
                by_name[name].append(number)
    result = []
    for row in roster:
        driver = dict(row)
        identity = row["id"].removeprefix("driver:") if row["id"].startswith("driver:") else ""
        name = key(row["name"])
        choices = by_id.get(key(identity), []) if identity else []
        if not choices and roster_names[name] == 1 and (not row.get("ambiguous") or row.get("unlisted")):
            choices = by_name.get(name, [])
        if choices:
            numbers = set(choices)
            if len(numbers) == 1 and "" not in numbers:
                driver.update(phone=choices[0], phone_source="excel")
            else:
                driver.update(phone="", phone_source="conflict", phone_candidates=sorted(numbers - {""}))
        result.append(driver)
    return result


async def download_workbook(url):
    """Fetch an explicit spreadsheet link without cookies or private-network access."""
    from urllib.parse import urljoin, urlsplit, urlunsplit, parse_qsl, urlencode
    import httpx

    def allowed(address):
        parsed = urlsplit(address)
        host = parsed.hostname or ""
        if (parsed.scheme != "https" or parsed.username or parsed.password or parsed.port not in (None,443)
                or not (host in {"docs.google.com", "drive.google.com", "onedrive.live.com", "1drv.ms"}
                        or host.endswith((".sharepoint.com", ".googleusercontent.com", ".1drv.com")))):
            raise ValueError("请使用 SharePoint、OneDrive 或 Google Sheets 的 HTTPS 链接 / Use a SharePoint, OneDrive or Google Sheets HTTPS link")
        return parsed

    parsed = allowed(url)
    sheet = re.match(r"/spreadsheets/d/([\w-]+)/", parsed.path)
    if parsed.hostname == "docs.google.com" and sheet:
        url = f"https://docs.google.com/spreadsheets/d/{sheet[1]}/export?format=xlsx"
    elif (parsed.hostname or "").endswith(".sharepoint.com"):
        query = dict(parse_qsl(parsed.query))
        query["download"] = "1"
        url = urlunsplit(parsed._replace(query=urlencode(query), fragment=""))
    try:
        async with httpx.AsyncClient(timeout=15, trust_env=False) as client:
            for _ in range(6):
                allowed(url)
                async with client.stream("GET", url) as response:
                    if response.is_redirect:
                        url = urljoin(url,response.headers["location"])
                        continue
                    if response.status_code != 200 or "text/html" in response.headers.get("content-type",""):
                        break
                    contents = bytearray()
                    async for chunk in response.aiter_bytes():
                        contents.extend(chunk)
                        if len(contents) > LIMIT:
                            raise ValueError("文件超过 10 MB / Workbook exceeds 10 MB")
                    return bytes(contents)
    except httpx.HTTPError:
        pass
    raise ValueError("链接无法直接下载 Excel，请核对下载权限或上传文件 / Link must allow workbook download. Check access or upload the file")


def edit(db, upload, sheet, line, driver_id, name, number):
    normalized = phone(number)
    if not normalized or not (key(driver_id) or key(name)):
        raise ValueError("请填写有效号码及司机 ID 或姓名 / Enter a valid number and driver ID or name")
    latest = db.execute("SELECT MAX(id) FROM contact_uploads").fetchone()[0]
    if upload is not None and upload != latest:
        raise ValueError("通讯录已更新，请重新打开 / Driver table changed. Reopen it")
    if latest is None:
        store(db, "Driver directory", [("Manual",1,normalized,[key(driver_id)] if key(driver_id) else [],
                                      [key(name)] if key(name) else [],[
            {"column":"Driver ID","value":driver_id},{"column":"Driver Name","value":name},{"column":"Number","value":number}
        ])])
        return
    existing = db.execute("SELECT fields FROM contact_rows WHERE upload_id=? AND sheet=? AND line=?",
                          (latest,sheet,line)).fetchone() if upload is not None else None
    if upload is not None and not existing:
        raise ValueError("司机记录不存在 / Driver record not found")
    fields = json.loads(existing[0]) if existing else []
    for labels, label, value in [(IDS,"Driver ID",driver_id),(NAMES,"Driver Name",name),({"number"},"Number",number)]:
        matches = [field for field in fields if header(field["column"]) in labels]
        if matches:
            for field in matches:
                field["value"] = value
        else:
            fields.append({"column":label,"value":value})
    if not existing:
        sheet = "Manual"
        line = db.execute("SELECT COALESCE(MAX(line),0)+1 FROM contact_rows WHERE upload_id=? AND sheet=?",
                          (latest,sheet)).fetchone()[0]
    with db:
        db.execute("INSERT OR REPLACE INTO contact_rows VALUES(?,?,?,?,?,?,?)",
                   (latest,sheet,line,normalized,json.dumps([key(driver_id)] if key(driver_id) else []),
                    json.dumps([key(name)] if key(name) else []),json.dumps(fields,ensure_ascii=False)))


def save_recipient(db, roster, driver, number):
    """Update the current directory rows without replacing their Excel fields."""
    driver_id = driver["id"].split(":", 1)[1] if driver["id"].startswith("driver:") else ""
    name = key(driver["name"])
    safe_name = (sum(key(row["name"]) == name for row in roster) == 1
                 and (not driver.get("ambiguous") or driver.get("unlisted")))
    if not driver_id and not safe_name:
        raise ValueError("司机身份有冲突，请在司机资料表核对 / Verify the driver identity in the driver directory")
    by_id, by_name = [], []
    current = db.execute("""SELECT upload_id,sheet,line,ids,names,fields FROM contact_rows
                            WHERE upload_id=(SELECT MAX(id) FROM contact_uploads)""")
    for upload, sheet, line, ids_json, names_json, fields_json in current:
        ids = json.loads(ids_json)
        record = (upload, sheet, line, fields_json)
        if driver_id and key(driver_id) in ids:
            by_id.append(record)
        elif safe_name and not ids and name in json.loads(names_json):
            by_name.append(record)
    matching = by_id or by_name
    if not matching:
        edit(db, None, None, None, driver_id, driver["name"], number)
        return
    with db:
        for upload, sheet, line, fields_json in matching:
            fields = json.loads(fields_json)
            number_fields = [field for field in fields if header(field["column"]) == "number"]
            for field in number_fields:
                field["value"] = number
            if not number_fields:
                fields.append({"column":"Number", "value":number})
            db.execute("""UPDATE contact_rows SET phone=?,fields=?
                          WHERE upload_id=? AND sheet=? AND line=?""",
                       (number,json.dumps(fields,ensure_ascii=False),upload,sheet,line))
