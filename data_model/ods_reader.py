from zipfile import ZipFile
import xml.etree.ElementTree as ET


TABLE_NS = "urn:oasis:names:tc:opendocument:xmlns:table:1.0"
TEXT_NS = "urn:oasis:names:tc:opendocument:xmlns:text:1.0"
NS = {"table": TABLE_NS, "text": TEXT_NS}


def read_model_sections(path: str) -> dict[str, tuple[list[str], list[list[str]]]]:
    """Read the simple header/data blocks from the ODS DataModel worksheet."""
    with ZipFile(path) as ods:
        document = ET.fromstring(ods.read("content.xml"))
    sheet = next(
        (
            item
            for item in document.findall(".//table:table", NS)
            if item.get(f"{{{TABLE_NS}}}name") == "DataModel"
        ),
        None,
    )
    if sheet is None:
        raise ValueError("Worksheet 'DataModel' was not found in the ODS file")

    rows = []
    for row in sheet.findall("table:table-row", NS):
        values = []
        for cell in row.findall("table:table-cell", NS):
            repeated = int(cell.get(f"{{{TABLE_NS}}}number-columns-repeated", "1"))
            value = " ".join(
                paragraph.text or ""
                for paragraph in cell.findall(".//text:p", NS)
            ).strip()
            values.extend([value] * min(repeated, 30))
        while values and not values[-1]:
            values.pop()
        if values:
            rows.append(values)

    sections = {}
    index = 0
    while index < len(rows):
        row = rows[index]
        if len(row) >= 2 and row[0] == "Table Name":
            section_name = row[1]
            if index + 1 >= len(rows):
                raise ValueError(f"Missing column headings for {section_name}")
            headers = rows[index + 1]
            records = []
            index += 2
            while index < len(rows) and rows[index][0] != "Table Name":
                values = rows[index][: len(headers)]
                values.extend([""] * (len(headers) - len(values)))
                if any(values):
                    records.append(dict(zip(headers, values)))
                index += 1
            sections[section_name] = (headers, records)
            continue
        index += 1
    return sections
