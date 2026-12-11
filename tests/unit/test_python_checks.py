from rabu.verification.python_checks import verify_python_source


def test_python_verification_parses_without_execution() -> None:
    result = verify_python_source("result = 2 + 2\n")

    assert result.valid is True
    assert result.message == "Python syntax is valid"


def test_python_verification_reports_syntax_errors() -> None:
    result = verify_python_source("def broken(:\n    pass\n")

    assert result.valid is False
    assert result.line == 1
    assert "invalid syntax" in result.message or "expected" in result.message
