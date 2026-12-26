from data_model.ods_reader import read_model_sections


def test_reads_sample_data_model_and_keeps_blank_cells():
    sections = read_model_sections("SampleDataModel.ods")
    assert {"Apartments", "Flats", "Expenses", "Maintenaces Charges"} <= set(sections)
    assert len(sections["Apartments"][1]) == 3
    assert len(sections["Flats"][1]) == 30
    assert len(sections["Expenses"][1]) == 18
    charges = sections["Maintenaces Charges"][1]
    assert len(charges) == 60
    assert charges[0]["Remarks"] == ""
    assert charges[0]["Dues"] == ""
    partial = next(row for row in charges if row["Payment Status"] == "Partial")
    assert partial["Payment Recieved"] == "860"
    assert partial["Remarks"] == "Owner issues"
    assert partial["Dues"] == "100"
