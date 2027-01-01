from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from accounts.models import User
from core.access import role_required
from notifications.services import notify

from .forms import MessageForm
from .models import Message
from .services import contacts_for


@role_required("admin", "teacher", "parent")
def inbox(request, user_id=None):
    me = request.user
    mine = Message.objects.filter(Q(sender=me) | Q(recipient=me))
    latest, unread = {}, {}
    for message in mine.order_by("-created_at", "-pk"):
        other = message.recipient_id if message.sender_id == me.pk else message.sender_id
        latest.setdefault(other, message)
        if message.recipient_id == me.pk and not message.read_at:
            unread[other] = unread.get(other, 0) + 1
    allowed = contacts_for(me)
    query = request.GET.get("q", "").strip()[:100]

    partner, thread, form, can_send = None, [], None, False
    if user_id:
        # Tarix saqlanadi: yozishma bo'lgan bo'lsa o'qish mumkin, lekin yozish faqat ruxsat bo'lsa.
        partner = get_object_or_404(User.objects.exclude(pk=me.pk), pk=user_id)
        can_send = allowed.filter(pk=partner.pk).exists()
        if not can_send and partner.pk not in latest:
            get_object_or_404(allowed, pk=user_id)
        form = MessageForm(request.POST or None) if can_send else None
        if request.method == "POST":
            if not can_send:
                get_object_or_404(allowed, pk=user_id)
            if form.is_valid():
                message = form.save(commit=False)
                message.sender, message.recipient = me, partner
                message.save()
                notify([partner], "Yangi xabar", f"{me.display_name}: {message.body[:100]}", f"/messages/{me.pk}/")
                return redirect("messaging:thread", user_id=partner.pk)
        mine.filter(sender=partner, recipient=me, read_at__isnull=True).update(read_at=timezone.now())
        unread.pop(partner.pk, None)
        thread = list(mine.filter(Q(sender=partner) | Q(recipient=partner)).order_by("-created_at", "-pk")[:200])[::-1]

    people = User.objects.filter(Q(pk__in=allowed) | Q(pk__in=list(latest)))
    if query:
        people = people.filter(Q(first_name__icontains=query) | Q(last_name__icontains=query))
    contacts = [(u, latest.get(u.pk), unread.get(u.pk, 0)) for u in people]
    contacts.sort(key=lambda c: (-(c[1].created_at.timestamp() if c[1] else 0), c[0].display_name))
    return render(request, "messaging/inbox.html", {
        "contacts": contacts[:100], "partner": partner, "thread": thread, "form": form, "query": query,
    })
