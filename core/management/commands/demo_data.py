import random
from datetime import date, time, timedelta

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from accounts.models import User
from attendance.models import Attendance
from core.models import KindergartenInfo
from core.utils import add_months, log_activity, month_start, today
from groups.models import KindergartenGroup, Schedule
from meals.models import MealMenu
from messaging.models import Message
from notifications.models import Announcement, Notification
from parents.models import ParentProfile
from payments.models import Invoice, Payment
from payments.services import due_date_for
from reports.models import DailyReport
from teachers.models import TeacherProfile

FIRST_BOYS = ["Aziz", "Bekzod", "Jasur", "Sardor", "Doniyor", "Umar", "Ali", "Imron"]
FIRST_GIRLS = ["Madina", "Zilola", "Sevara", "Malika", "Asal", "Oysha", "Imona", "Soliha"]
LAST = ["Karimov", "Rahimov", "Toshmatov", "Yusupov", "Aliyev", "Nazarov", "Saidov", "Ergashev",
        "Mirzayev", "Qodirov", "Ismoilov", "Tursunov"]


class Command(BaseCommand):
    help = "Ixtiyoriy namuna ma'lumotlar (faqat bo'sh bazaga)."

    def add_arguments(self, parser):
        parser.add_argument("--password", default="Demo12345!", help="Demo foydalanuvchilar paroli")
        parser.add_argument("--force", action="store_true", help="DEBUG=False bo'lsa ham ishga tushirish")

    @transaction.atomic
    def handle(self, *args, **options):
        if not settings.DEBUG and not options["force"]:
            raise CommandError("Demo ma'lumot ishchi (production) serverga mo'ljallanmagan. --force bering.")
        if KindergartenGroup.objects.exists() or User.objects.filter(username="admin").exists():
            raise CommandError("Bazada ma'lumot bor. Demo faqat bo'sh bazaga yoziladi.")
        rnd = random.Random(7)
        password = options["password"]
        now = today()

        info = KindergartenInfo.load()
        info.address, info.phone, info.director = "Toshkent sh., Chilonzor 5", "+998 71 200 00 00", "Dilnoza Karimova"
        info.save()

        admin = User.objects.create_superuser("admin", "admin@example.com", password,
                                              first_name="Dilnoza", last_name="Karimova")

        def user(username, role, first, last, phone):
            return User.objects.create_user(username, password=password, role=role,
                                            first_name=first, last_name=last, phone=phone)

        teachers = []
        for i, (first, last) in enumerate([("Nodira", "Saidova"), ("Gulnora", "Aliyeva"), ("Feruza", "Nazarova")], 1):
            account = user(f"teacher{i}", "teacher", first, last, f"+998 90 100 00 0{i}")
            teachers.append(TeacherProfile.objects.create(user=account, hire_date=date(2024, 9, i)))

        groups = []
        specs = [("Quyoshcha", 3, 4, 1_200_000), ("Kamalak", 4, 5, 1_300_000), ("Yulduzcha", 5, 6, 1_400_000)]
        for (name, low, high, fee), teacher in zip(specs, teachers):
            group = KindergartenGroup.objects.create(
                name=name, age_min=low, age_max=high, capacity=15, room=f"{len(groups) + 1}-xona", monthly_fee=fee)
            group.teachers.add(teacher)
            groups.append(group)

        from children.models import Child

        children = []
        for i in range(1, 25):
            girl = i % 2 == 0
            group = groups[(i - 1) % 3]
            last = LAST[(i - 1) % len(LAST)]
            first, suffix = rnd.choice([("Akmal", ""), ("Shahnoza", "a"), ("Rustam", ""), ("Kamola", "a")])
            account = user(f"parent{i}", "parent", first, last + suffix, f"+998 91 200 {i:02d} {i:02d}")
            parent = ParentProfile.objects.create(user=account, address="Toshkent")
            child = Child.objects.create(
                full_name=f"{last}{'a' if girl else ''} {(FIRST_GIRLS if girl else FIRST_BOYS)[(i // 2) % 8]}",
                birth_date=date(now.year - group.age_min, rnd.randint(1, 12), rnd.randint(1, 28)) - timedelta(days=200),
                gender="f" if girl else "m", group=group, registration_date=add_months(month_start(now), -6),
                emergency_name=account.display_name, emergency_phone=account.phone,
                allergy_notes="Yong'oq" if i % 9 == 0 else "",
            )
            child.parents.add(parent)
            children.append(child)

        days = [now - timedelta(o) for o in range(30, -1, -1)]
        records = []
        for day in (d for d in days if d.weekday() < 5):
            for child in children:
                status = rnd.choices(["present", "absent", "late", "early"], [84, 8, 5, 3])[0]
                records.append(Attendance(
                    child=child, date=day, status=status,
                    arrival_time=None if status == "absent" else time(9, 20) if status == "late" else time(8, rnd.randint(0, 40)),
                    departure_time=time(15, 0) if status == "early" else None,
                    recorded_by=child.group.teachers.first().user,
                ))
        Attendance.objects.bulk_create(records)

        for offset in range(3, -1, -1):
            month = add_months(month_start(now), -offset)
            for index, child in enumerate(children):
                invoice = Invoice.objects.create(child=child, month=month, amount=child.fee, due_date=due_date_for(month))
                if offset == 0 and index % 3:
                    continue
                if offset == 1 and index % 8 == 0:
                    continue
                amount = child.fee if index % 7 else child.fee // 2
                Payment.objects.create(
                    invoice=invoice, amount=amount, method=rnd.choice(["cash", "card", "transfer"]),
                    paid_on=min(month + timedelta(rnd.randint(0, 8)), now), recorded_by=admin)

        for day in [d for d in days if d.weekday() < 5][-3:]:
            for child in children:
                DailyReport.objects.create(
                    child=child, date=day, mood=rnd.choice(["happy", "calm"]), breakfast="all",
                    lunch=rnd.choice(["all", "part"]), snack="all", sleep_start=time(13, 0), sleep_end=time(14, 40),
                    sleep_quality="good", activities="Rasm chizish va qurilish o'yinlari.",
                    learning="1 dan 10 gacha sanashni takrorladik.", parent_note="Ertaga sport kiyimi olib keling.",
                    author=child.group.teachers.first().user)

        menu = [("Suli bo'tqasi, choy", 320), ("Mastava, non, salat", 520), ("Meva va kefir", 180), ("Sabzavotli dimlama", 400)]
        monday = now - timedelta(now.weekday())
        for week in (-7, 0, 7):
            for offset in range(6):
                for kind, (title, calories) in zip(MealMenu.Type.values, menu):
                    MealMenu.objects.create(date=monday + timedelta(week + offset), meal_type=kind,
                                            title=title, calories=calories)

        lessons = [(time(9, 0), time(9, 45), "Nutq o'stirish"), (time(10, 0), time(10, 45), "Matematika asoslari"),
                   (time(16, 0), time(16, 45), "Musiqa va raqs")]
        for group, teacher in zip(groups, teachers):
            for weekday in range(5):
                for start, end, title in lessons:
                    Schedule.objects.create(group=group, teacher=teacher, weekday=weekday,
                                            start_time=start, end_time=end, title=title)

        Announcement.objects.create(title="Ota-onalar majlisi", body="Majlis vaqti haqida tarbiyachilar alohida xabar beradi.",
                                    author=admin)
        parent_user = children[0].parents.first().user
        Message.objects.create(sender=parent_user, recipient=teachers[0].user,
                               body="Assalomu alaykum, bugun bolam qanday yurdi?")
        Notification.objects.create(user=teachers[0].user, title="Yangi xabar", body="Ota-onadan xabar keldi.",
                                    url=f"/messages/{parent_user.pk}/")
        log_activity(admin, "Demo ma'lumotlar yaratildi")
        self.stdout.write(self.style.SUCCESS(
            f"Tayyor. Loginlar: admin, teacher1, parent1. Parol: {password}"))
