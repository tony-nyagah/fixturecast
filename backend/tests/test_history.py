from datetime import date

import pytest

from app.history import combine, parse

HEADER = b"Div,Date,HomeTeam,AwayTeam,FTHG,FTAG\n"


@pytest.mark.parametrize("year", ["18", "2018"])
def test_dates_and_clean_names(year):
    result = parse(HEADER + f"E0,01/02/{year}, A ,B,0,1".encode(), "E0")
    assert result.row(0) == ("ENG", date(2018, 2, 1), "A", "B", 0, 1)


@pytest.mark.parametrize(
    "row",
    [
        b"E0,31/02/2025,A,B,1,0",
        b"E0,01/02/2025,A,B,,0",
        b"I1,01/02/2025,A,B,1,0",
        b"E0,01/02/2025,A,A,1,0",
    ],
)
def test_invalid_result(row):
    with pytest.raises(ValueError):
        parse(HEADER + row, "E0")


def test_duplicate_match():
    match = parse(HEADER + b"E0,01/02/2025,A,B,1,0", "E0")
    with pytest.raises(ValueError, match="Duplicate"):
        combine([match, match])


def test_legacy_file_and_delayed_season():
    from app.history import audit, checked

    raw = HEADER + b"F1,01/08/20,St-\xc9tienne,B,2,1\r\n,,,,,\r\n"
    result = checked(raw, 2019, "F1")
    assert result["home"][0] == "St-Étienne"
    assert audit(result).select("season", "clubs", "gap").row(0) == (2019, 2, 1)
    with pytest.raises(ValueError, match="dates"):
        checked(raw, 2018, "F1")


def test_repeated_pairing_on_different_days():
    from app.history import checked

    raw = HEADER + b"E0,01/08/2020,A,B,1,0\nE0,08/08/2020,A,B,1,0"
    with pytest.raises(ValueError, match="pairing"):
        checked(raw, 2020, "E0")


def test_double_booking():
    from app.history import checked

    raw = HEADER + b"E0,01/08/2020,A,B,1,0\nE0,01/08/2020,C,A,1,0"
    with pytest.raises(ValueError, match="twice"):
        checked(raw, 2020, "E0")
