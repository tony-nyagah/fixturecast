from datetime import date

import pytest

from app.history import combine, parse

HEADER = b"Div,Date,HomeTeam,AwayTeam,FTHG,FTAG\n"


@pytest.mark.parametrize("year", ["18", "2018"])
def test_dates_and_clean_names(year):
    result = parse(HEADER + f"E0,01/02/{year}, A ,B,0,1".encode(), "E0")
    assert result.row(0) == ("ENG", date(2018, 2, 1), "A", "B", 0, 1)


@pytest.mark.parametrize("row", [
    b"E0,31/02/2025,A,B,1,0",
    b"E0,01/02/2025,A,B,,0",
    b"I1,01/02/2025,A,B,1,0",
    b"E0,01/02/2025,A,A,1,0",
])
def test_invalid_result(row):
    with pytest.raises(ValueError):
        parse(HEADER + row, "E0")


def test_duplicate_match():
    match = parse(HEADER + b"E0,01/02/2025,A,B,1,0", "E0")
    with pytest.raises(ValueError, match="Duplicate"):
        combine([match, match])
