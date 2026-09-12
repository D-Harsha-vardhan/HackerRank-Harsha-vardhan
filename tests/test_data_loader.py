import pytest

from src.data_loader import DatasetValidationError, load_requests


def test_load_requests_reports_file_row_and_field_for_malformed_row(tmp_path):
    path = tmp_path / "bad_requests.csv"
    path.write_text(
        "request_id,user_id,request_date,request_type,requested_amount,desired_completion_date,allows_partial_payment,request_text\n"
        "request_1,user_1,2026-01-01,not_a_type,100,2026-01-10,true,Test request\n",
        encoding="utf-8",
    )

    with pytest.raises(DatasetValidationError) as raised:
        load_requests(path)

    message = str(raised.value)
    assert str(path) in message
    assert "row 2" in message
    assert "request_type" in message
    assert "Request validation" in message
