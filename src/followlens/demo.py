"""Perfis fictícios do exemplo. Sempre os mesmos, e nunca lidos de um arquivo."""

from datetime import date

from .model import PENDING, Accounts, Profile, Results

DEMO_ACCOUNT = "perfil.demo"
DEMO_DAY = date(2026, 5, 16)
_NEWEST = 1778940000  # 16/05/2026, 11h em Brasília

_HANDLES = ("luna.norte", "mar.cobalto", "iris.lunar", "caio.aurora", "brisa.pinhal",
            "leo.orbita", "lia.cedro", "rafa.onda", "noa.vale", "teo.nevoa")
_FIRST = ("Luna", "Mar", "Íris", "Caio", "Brisa", "Leo", "Lia", "Rafa", "Noa", "Teo")
_LAST = ("Oliveira", "Nunes", "Silva", "Rocha", "Souza", "Lima", "Costa", "Rosa")


def _people(series: int, total: int, step: int) -> Accounts:
    """series numera os perfis; step é o intervalo, em segundos, entre um e outro."""
    people = {}
    for index in range(total):
        cycle, position = divmod(index, len(_HANDLES))
        name = f"{_FIRST[position]} {_LAST[(index + cycle) % len(_LAST)]}"
        people[f"{_HANDLES[position]}_{series + cycle:02}"] = Profile(_NEWEST - (index + 1) * step, name)
    return people


def sample() -> Results:
    mutual = _people(1, 218, 301_492)
    return Results({
        "followers": {**mutual, **_people(30, 166, 275_040)},
        "following": {**mutual, **_people(60, 42, 702_260)},
        "close_friends": dict(list(mutual.items())[:36]),
        PENDING: _people(80, 5, 157_650),
    })
