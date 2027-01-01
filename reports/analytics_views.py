from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.http import Http404
from django.shortcuts import render

from core.access import groups_for, role_required
from core.utils import month_start, parse_date, parse_int, parse_month, today

from .builders import REPORTS, allowed_reports
from .exports import to_excel, to_pdf


@role_required("admin", "teacher")
def index(request):
    return render(request, "analytics/index.html", {"reports": allowed_reports(request.user)})


@role_required("admin", "teacher")
def show(request, code):
    if code not in REPORTS:
        raise Http404
    if code not in allowed_reports(request.user):
        raise PermissionDenied
    _, builder, _, parameter, _ = REPORTS[code]
    groups = groups_for(request.user)
    group_id = parse_int(request.GET.get("group"))
    params = {
        "user": request.user,
        "group": group_id,
        "date": parse_date(request.GET.get("date"), today()),
        "month": parse_month(request.GET.get("month"), month_start(today())),
    }
    report = builder(params)
    export = request.GET.get("export")
    filename = f"{code}-{today():%Y%m%d}"
    if export == "xlsx":
        return to_excel(report, filename)
    if export == "pdf":
        return to_pdf(report, filename)
    query = request.GET.copy()
    query.pop("export", None)
    query.pop("page", None)
    return render(request, "analytics/show.html", {
        "report": report, "page_obj": Paginator(report.rows, 30).get_page(request.GET.get("page")),
        "parameter": parameter, "params": params, "groups": groups, "group_id": group_id,
        "querystring": query.urlencode(), "show_group": code != "teachers",
    })
