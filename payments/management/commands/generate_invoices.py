from django.core.management.base import BaseCommand, CommandError

from core.utils import parse_month, today
from payments.services import generate_invoices


class Command(BaseCommand):
    help = "Oylik to'lov hisoblarini yaratadi (cron uchun)."

    def add_arguments(self, parser):
        parser.add_argument("--month", help="YYYY-MM (standart: joriy oy)")

    def handle(self, *args, **options):
        month = parse_month(options["month"]) if options["month"] else today()
        if not month:
            raise CommandError("Oy formati: YYYY-MM")
        self.stdout.write(self.style.SUCCESS(f"{generate_invoices(month)} ta hisob yaratildi."))
