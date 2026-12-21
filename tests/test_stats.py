from veille.stats import compter

LIGNES = [
    '100.64.0.2 - - [21/Dec/2026:07:12:03 +0100] "GET /lucas/ HTTP/1.1" 200 9000 "-" "Safari"',
    '100.64.0.2 - - [21/Dec/2026:08:00:00 +0100] "GET /lucas/index.html HTTP/1.1" 200 9000 "-" "Safari"',
    '100.64.0.2 - - [22/Dec/2026:07:00:00 +0100] "GET /lucas/ HTTP/1.1" 200 9000 "-" "Safari"',
    '100.64.0.3 - - [22/Dec/2026:07:00:00 +0100] "GET /alexis/ HTTP/1.1" 200 9000 "-" "Safari"',
    '100.64.0.2 - - [22/Dec/2026:07:00:01 +0100] "GET /lucas/2026-12-21.html HTTP/1.1" 200 9000 "-" "Safari"',
    '100.64.0.2 - - [23/Dec/2026:07:00:00 +0100] "GET /lucas/ HTTP/1.1" 404 0 "-" "Safari"',
    '127.0.0.1 - - [23/Dec/2026:07:00:00 +0100] "GET /health HTTP/1.1" 200 2 "-" "wget"',
]


def test_un_jour_compte_une_fois_par_semaine():
    res = compter(LIGNES)
    assert len(res["lucas"]["2026-S52"]) == 2
    assert len(res["alexis"]["2026-S52"]) == 1
    assert "health" not in res
