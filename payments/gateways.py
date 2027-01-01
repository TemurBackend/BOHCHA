"""Kelajakdagi to'lov tizimlari (Payme, Click va h.k.) uchun kengaytirish nuqtasi.

Hozircha hech qanday provayder ulanmagan va hech bir to'lov sun'iy ravishda
"muvaffaqiyatli" qilinmaydi. Yangi provayder qo'shish uchun PaymentGateway'dan
meros oling, register() qiling va uning callback view'ida imzo tekshirilgandan
keyin payments.services.confirm_external_payment() ni chaqiring.
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True)
class VerifiedCallback:
    external_id: str
    invoice_id: int
    amount: Decimal


class PaymentGateway(ABC):
    code: str

    @abstractmethod
    def checkout_url(self, invoice) -> str:
        """Foydalanuvchi yo'naltiriladigan to'lov sahifasi manzili."""

    @abstractmethod
    def verify_callback(self, request) -> VerifiedCallback:
        """Imzoni tekshiradi; noto'g'ri bo'lsa PermissionDenied ko'taradi."""


_registry: dict[str, PaymentGateway] = {}


def register(gateway: PaymentGateway):
    _registry[gateway.code] = gateway


def available_gateways():
    return dict(_registry)
