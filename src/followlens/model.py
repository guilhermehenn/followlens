"""Tipos e regras de comparação usados pela leitura, pelo terminal e pelo relatório."""

from dataclasses import dataclass, field
from datetime import date
from typing import NamedTuple

# "recent_follow_requests" e os pedidos recebidos ficam de fora: não são pedidos enviados em aberto.
PENDING = "pending_follow_requests"
KINDS = {
    "followers": "Seguidores",
    "following": "Seguindo",
    "close_friends": "Melhores Amigos",
    PENDING: "Pedidos pendentes",
}


class ReportError(Exception):
    """Falha que o usuário consegue resolver: o que houve e o que fazer, sem dados pessoais."""

    def __init__(self, cause: str, action: str = ""):
        super().__init__(cause)
        self.cause = cause
        self.action = action


class Profile(NamedTuple):
    stamp: int = 0
    name: str = ""


Accounts = dict[str, Profile]


def date_br(day: date) -> str:
    return f"{day.day:02d}/{day.month:02d}/{day.year:04d}"


def br(number: int | None, partial: bool = False) -> str:
    if number is None:
        return "—"
    return f"{number:,}".replace(",", ".") + ("*" if partial else "")


@dataclass(slots=True)
class Results:
    """None marca uma lista indisponível; um dicionário vazio, uma lista sem perfis."""

    lists: dict[str, Accounts | None]
    warnings: list[str] = field(default_factory=list)
    unavailable: dict[str, str] = field(default_factory=dict)
    partial: set[str] = field(default_factory=set)

    @property
    def partial_comparison(self) -> bool:
        return not self.partial.isdisjoint(("followers", "following"))

    def totals(self, mutual: int | None) -> tuple[str, str, str]:
        def count(kind: str) -> str:
            people = self.lists[kind]
            return br(None if people is None else len(people), kind in self.partial)

        return count("followers"), count("following"), br(mutual, self.partial_comparison)


@dataclass(frozen=True, slots=True)
class Category:
    """Uma das quatro listas do relatório, já em ordem."""

    key: str
    title: str
    description: str
    column: str
    people: list[str] | None
    source: Accounts
    empty_text: str
    partial: bool = False

    @property
    def count(self) -> str:
        return br(None if self.people is None else len(self.people), self.partial)


def alphabetical(user: str) -> tuple[str, str]:
    return user.replace(".", "").replace("_", ""), user


def recent(accounts: Accounts, exclude: Accounts | None = None) -> list[str]:
    users = accounts if not exclude else (user for user in accounts if user not in exclude)
    return sorted(users, key=lambda user: (-accounts[user].stamp, *alphabetical(user)))


def categories(report: Results) -> tuple[list[Category], int | None]:
    """Devolve as quatro listas e quantas pessoas se seguem dos dois lados."""
    followers = report.lists["followers"]
    following = report.lists["following"]
    close = report.lists["close_friends"]
    pending = report.lists[PENDING]
    only_followers = only_following = mutual = None
    if followers is not None and following is not None:
        only_followers = recent(followers, following)
        only_following = recent(following, followers)
        mutual = len(followers) - len(only_followers)

    no_comparison = "Para comparar, a exportação precisa ter as listas de seguidores e de quem você segue."
    complete = bool(followers and following) and not report.partial_comparison
    nobody = "Nenhum perfil nesta lista."
    return [
        Category(
            "seguem", "Me seguem, mas não sigo", "Seguem você, e você não segue de volta", "Segue você desde",
            only_followers, followers or {},
            no_comparison if only_followers is None else
            "Você segue de volta todos os seus seguidores." if complete else nobody,
            report.partial_comparison,
        ),
        Category(
            "sigo", "Sigo, mas não me seguem", "Você segue, e não seguem você de volta", "Você segue desde",
            only_following, following or {},
            no_comparison if only_following is None else
            "Todo mundo que você segue também segue você." if complete else nobody,
            report.partial_comparison,
        ),
        Category(
            "amigos", "Melhores Amigos", "Sua lista de Melhores Amigos", "Nome",
            None if close is None else sorted(close, key=alphabetical), close or {},
            report.unavailable.get("close_friends", "Sua lista de Melhores Amigos está vazia."),
            "close_friends" in report.partial,
        ),
        Category(
            "pendentes", "Pedidos pendentes", "Pedidos para seguir que você enviou e ainda não tiveram resposta",
            "Enviado em", None if pending is None else recent(pending), pending or {},
            report.unavailable.get(PENDING, "Você não tinha pedidos pendentes no dia da exportação."),
            PENDING in report.partial,
        ),
    ], mutual
