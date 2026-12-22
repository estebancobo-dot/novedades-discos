"""N9.526: la web hace lo mismo con un robot que con una persona; si no, las pruebas miden otra web."""
from scraper.config import codigo_web


def test_la_web_no_mira_si_la_maneja_un_robot():
    js = codigo_web()
    assert "webdriver" not in js and "__VT" not in js and "__ESQUELETO" not in js
