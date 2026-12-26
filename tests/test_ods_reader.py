from zipfile import ZipFile

from data_model.ods_reader import read_model_sections


def test_reads_sections_and_keeps_blank_cells(tmp_path):
    ods_path = tmp_path / "sample.ods"
    content = '''<?xml version="1.0" encoding="UTF-8"?>
    <office:document-content
        xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0"
        xmlns:table="urn:oasis:names:tc:opendocument:xmlns:table:1.0"
        xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0">
      <office:body><office:spreadsheet>
        <table:table table:name="DataModel">
          <table:table-row>
            <table:table-cell><text:p>Table Name</text:p></table:table-cell>
            <table:table-cell><text:p>Apartments</text:p></table:table-cell>
          </table:table-row>
          <table:table-row>
            <table:table-cell><text:p>Apartment ID</text:p></table:table-cell>
            <table:table-cell><text:p>Name</text:p></table:table-cell>
          </table:table-row>
          <table:table-row>
            <table:table-cell><text:p>apt-1</text:p></table:table-cell>
            <table:table-cell><text:p>Example Apartments</text:p></table:table-cell>
          </table:table-row>
          <table:table-row>
            <table:table-cell><text:p>Table Name</text:p></table:table-cell>
            <table:table-cell><text:p>Maintenaces Charges</text:p></table:table-cell>
          </table:table-row>
          <table:table-row>
            <table:table-cell><text:p>Flat</text:p></table:table-cell>
            <table:table-cell><text:p>Payment Recieved</text:p></table:table-cell>
            <table:table-cell><text:p>Payment Status</text:p></table:table-cell>
            <table:table-cell><text:p>Remarks</text:p></table:table-cell>
            <table:table-cell><text:p>Dues</text:p></table:table-cell>
          </table:table-row>
          <table:table-row>
            <table:table-cell><text:p>A-01</text:p></table:table-cell>
            <table:table-cell><text:p>860</text:p></table:table-cell>
            <table:table-cell><text:p>Partial</text:p></table:table-cell>
            <table:table-cell><text:p>Owner issues</text:p></table:table-cell>
            <table:table-cell><text:p>100</text:p></table:table-cell>
          </table:table-row>
          <table:table-row>
            <table:table-cell><text:p>A-02</text:p></table:table-cell>
            <table:table-cell><text:p>960</text:p></table:table-cell>
            <table:table-cell><text:p>Done</text:p></table:table-cell>
            <table:table-cell/>
            <table:table-cell/>
          </table:table-row>
        </table:table>
      </office:spreadsheet></office:body>
    </office:document-content>'''

    with ZipFile(ods_path, "w") as ods:
        ods.writestr("content.xml", content)

    sections = read_model_sections(str(ods_path))

    assert {"Apartments", "Maintenaces Charges"} <= set(sections)
    assert sections["Apartments"][1][0] == {
        "Apartment ID": "apt-1",
        "Name": "Example Apartments",
    }
    charges = sections["Maintenaces Charges"][1]
    assert charges[0]["Remarks"] == "Owner issues"
    assert charges[0]["Dues"] == "100"
    assert charges[1]["Remarks"] == ""
    assert charges[1]["Dues"] == ""
