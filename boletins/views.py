from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Avg
from django.http import Http404, HttpResponse
from django.shortcuts import redirect
from django.template.loader import render_to_string
from django.views import View
from django.views.generic import TemplateView
from xhtml2pdf import pisa

from alunos.models import Aluno, Observacao
from notas.models import Nota


class ProfessorRequiredMixin:
    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return super().dispatch(request, *args, **kwargs)
        if getattr(request.user, "role", None) != "PROFESSOR":
            raise Http404()
        return super().dispatch(request, *args, **kwargs)


def _quantize_2(value):
    if value is None:
        return None
    return Decimal(value).quantize(Decimal("0.01"))


def _build_grade_rows(notas):
    disciplinas = {}
    for n in notas:
        disc = (n.disciplina or "").strip()
        if disc not in disciplinas:
            disciplinas[disc] = {"disciplina": disc, "b1": None, "b2": None, "b3": None, "b4": None}
        key = f"b{n.bimestre}"
        if key in disciplinas[disc]:
            disciplinas[disc][key] = n

    rows = []
    for disc in sorted(disciplinas.keys()):
        row = disciplinas[disc]
        values = [row["b1"], row["b2"], row["b3"], row["b4"]]
        present = [v.valor for v in values if v is not None]
        if present:
            avg = sum([Decimal(v) for v in present]) / Decimal(len(present))
            row["media"] = _quantize_2(avg)
        else:
            row["media"] = None
        for k in ["b1", "b2", "b3", "b4"]:
            if row[k] is not None:
                row[k].valor = _quantize_2(row[k].valor)
        rows.append(row)
    return rows


def _boletim_context_for_professor(user, aluno_id: int):
    aluno = (
        Aluno.objects.select_related("turma")
        .filter(pk=aluno_id, turma__professor=user)
        .first()
    )
    if not aluno:
        raise Http404()

    notas = list(Nota.objects.filter(aluno=aluno).order_by("disciplina", "bimestre"))
    medias_por_disciplina = (
        Nota.objects.filter(aluno=aluno)
        .values("disciplina")
        .annotate(media=Avg("valor"))
        .order_by("disciplina")
    )
    media_geral = Nota.objects.filter(aluno=aluno).aggregate(media=Avg("valor"))["media"]
    media_geral = _quantize_2(media_geral)

    grade_rows = _build_grade_rows(notas)
    grade_medias = [r["media"] for r in grade_rows if r.get("media") is not None]
    media_geral_por_disciplinas = None
    if grade_medias:
        media_geral_por_disciplinas = _quantize_2(sum(grade_medias) / Decimal(len(grade_medias)))

    is_pro = getattr(user, "plan", None) == "PRO"
    observacoes = (
        Observacao.objects.filter(aluno=aluno).select_related("criado_por").order_by("-criado_em")
        if is_pro
        else []
    )

    return {
        "aluno": aluno,
        "turma": aluno.turma,
        "notas": notas,
        "grade_rows": grade_rows,
        "medias_por_disciplina": list(medias_por_disciplina),
        "media_geral": media_geral,
        "media_geral_por_disciplinas": media_geral_por_disciplinas,
        "observacoes": observacoes,
        "is_pro": is_pro,
        "professor": user,
    }


class BoletimView(LoginRequiredMixin, ProfessorRequiredMixin, TemplateView):
    template_name = "boletins/boletim.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(_boletim_context_for_professor(self.request.user, self.kwargs["aluno_id"]))
        return context


class BoletimPDFView(LoginRequiredMixin, ProfessorRequiredMixin, View):
    def get(self, request, *args, **kwargs):
        if getattr(request.user, "plan", None) != "PRO":
            messages.error(request, "Geração de PDF disponível apenas no Plano Pro.")
            return redirect("boletim_ver", aluno_id=kwargs["aluno_id"])
        ctx = _boletim_context_for_professor(request.user, kwargs["aluno_id"])
        html = render_to_string("boletins/boletim_pdf.html", ctx)

        response = HttpResponse(content_type="application/pdf")
        filename = f"boletim_{ctx['aluno'].nome}.pdf".replace(" ", "_")
        response["Content-Disposition"] = f"attachment; filename=\"{filename}\""

        pisa_status = pisa.CreatePDF(html, dest=response, encoding="utf-8")
        if pisa_status.err:
            return HttpResponse("Erro ao gerar PDF", status=500)
        return response
