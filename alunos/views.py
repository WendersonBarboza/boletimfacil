from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db import IntegrityError
from django.db.models import Avg
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.views.generic import CreateView, DeleteView, DetailView, UpdateView

from notas.forms import NotaForm
from notas.models import Nota
from turmas.models import Turma

from .forms import AlunoForm, ObservacaoForm
from .models import Aluno, Observacao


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
        for k in ["b1", "b2", "b3", "b4"]:
            if row[k] is not None:
                row[k].valor = _quantize_2(row[k].valor)
        rows.append(row)
    return rows


class ProfessorRequiredMixin:
    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return super().dispatch(request, *args, **kwargs)
        if getattr(request.user, "role", None) != "PROFESSOR":
            raise Http404()
        return super().dispatch(request, *args, **kwargs)


class AlunoCreateView(LoginRequiredMixin, ProfessorRequiredMixin, CreateView):
    model = Aluno
    form_class = AlunoForm
    template_name = "alunos/form.html"

    def dispatch(self, request, *args, **kwargs):
        self.turma = get_object_or_404(Turma, pk=kwargs["turma_id"], professor=request.user)
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        form.instance.turma = self.turma
        return super().form_valid(form)

    def get_success_url(self):
        return reverse("turmas_detalhe", kwargs={"pk": self.turma.pk})

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["turma"] = self.turma
        context["titulo"] = "Novo aluno"
        return context


class NotaUpdateView(LoginRequiredMixin, ProfessorRequiredMixin, UpdateView):
    model = Nota
    form_class = NotaForm
    template_name = "notas/form.html"

    def get_queryset(self):
        return Nota.objects.filter(aluno__turma__professor=self.request.user)

    def form_valid(self, form):
        try:
            self.object = form.save()
        except IntegrityError:
            form.add_error(None, "Bimestre já selecionado para essa disciplina.")
            return self.form_invalid(form)
        return redirect(self.get_success_url())

    def get_success_url(self):
        return reverse("alunos_detalhe", kwargs={"pk": self.object.aluno_id})

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["aluno"] = self.object.aluno
        context["titulo"] = "Editar nota"
        return context


class NotaDeleteView(LoginRequiredMixin, ProfessorRequiredMixin, DeleteView):
    model = Nota
    template_name = "notas/confirm_delete.html"

    def get_queryset(self):
        return Nota.objects.filter(aluno__turma__professor=self.request.user)

    def get_success_url(self):
        return reverse("alunos_detalhe", kwargs={"pk": self.object.aluno_id})


class AlunoUpdateView(LoginRequiredMixin, ProfessorRequiredMixin, UpdateView):
    model = Aluno
    form_class = AlunoForm
    template_name = "alunos/form.html"

    def get_queryset(self):
        return Aluno.objects.filter(turma__professor=self.request.user)

    def get_success_url(self):
        return reverse("turmas_detalhe", kwargs={"pk": self.object.turma_id})

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["turma"] = self.object.turma
        context["titulo"] = "Editar aluno"
        return context


class AlunoDeleteView(LoginRequiredMixin, ProfessorRequiredMixin, DeleteView):
    model = Aluno
    template_name = "alunos/confirm_delete.html"

    def get_queryset(self):
        return Aluno.objects.filter(turma__professor=self.request.user)

    def get_success_url(self):
        return reverse("turmas_detalhe", kwargs={"pk": self.object.turma_id})


class AlunoDetailView(LoginRequiredMixin, ProfessorRequiredMixin, DetailView):
    model = Aluno
    template_name = "alunos/detalhe.html"

    def get_queryset(self):
        return Aluno.objects.select_related("turma").filter(turma__professor=self.request.user)

    def post(self, request, *args, **kwargs):
        self.object = self.get_object()

        action = request.POST.get("action")
        if action == "salvar_nota":
            return self._handle_salvar_nota(request)
        if action == "salvar_observacao":
            return self._handle_salvar_observacao(request)
        return redirect("alunos_detalhe", pk=self.object.pk)

    def _handle_salvar_nota(self, request):
        form = NotaForm(request.POST, instance=Nota(aluno=self.object))
        if not form.is_valid():
            context = self.get_context_data(object=self.object)
            context["nota_form"] = form
            context["observacao_form"] = ObservacaoForm()
            return self.render_to_response(context)

        disciplina = form.cleaned_data["disciplina"]
        bimestre = form.cleaned_data["bimestre"]
        valor = form.cleaned_data["valor"]
        Nota.objects.update_or_create(
            aluno=self.object,
            disciplina=disciplina,
            bimestre=bimestre,
            defaults={"valor": valor},
        )
        messages.success(request, "Nota salva.")
        return redirect("alunos_detalhe", pk=self.object.pk)

    def _handle_salvar_observacao(self, request):
        if getattr(request.user, "plan", None) != "PRO":
            messages.error(request, "Recurso disponível apenas no Plano Pro.")
            return redirect("alunos_detalhe", pk=self.object.pk)
        form = ObservacaoForm(request.POST)
        if not form.is_valid():
            context = self.get_context_data(object=self.object)
            context["nota_form"] = NotaForm()
            context["observacao_form"] = form
            return self.render_to_response(context)

        Observacao.objects.create(aluno=self.object, texto=form.cleaned_data["texto"], criado_por=request.user)
        messages.success(request, "Observação salva.")
        return redirect("alunos_detalhe", pk=self.object.pk)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        aluno = self.object

        is_pro = getattr(self.request.user, "plan", None) == "PRO"

        notas = list(Nota.objects.filter(aluno=aluno).order_by("disciplina", "bimestre"))
        grade_rows = _build_grade_rows(notas)
        medias_por_disciplina = (
            Nota.objects.filter(aluno=aluno)
            .values("disciplina")
            .annotate(media=Avg("valor"))
            .order_by("disciplina")
        )
        media_geral = Nota.objects.filter(aluno=aluno).aggregate(media=Avg("valor"))["media"]
        if media_geral is not None:
            media_geral = Decimal(media_geral).quantize(Decimal("0.01"))

        context["notas"] = notas
        context["grade_rows"] = grade_rows
        context["medias_por_disciplina"] = list(medias_por_disciplina)
        context["media_geral"] = media_geral
        context["nota_form"] = NotaForm()
        context["observacao_form"] = ObservacaoForm()
        context["is_pro"] = is_pro
        context["observacoes"] = (
            Observacao.objects.filter(aluno=aluno).select_related("criado_por").order_by("-criado_em")
            if is_pro
            else []
        )
        return context


class ObservacaoUpdateView(LoginRequiredMixin, ProfessorRequiredMixin, UpdateView):
    model = Observacao
    form_class = ObservacaoForm
    template_name = "alunos/observacao_form.html"

    def get_queryset(self):
        if getattr(self.request.user, "plan", None) != "PRO":
            return Observacao.objects.none()
        return Observacao.objects.filter(aluno__turma__professor=self.request.user)

    def get_success_url(self):
        return reverse("alunos_detalhe", kwargs={"pk": self.object.aluno_id})

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["aluno"] = self.object.aluno
        context["titulo"] = "Editar observação"
        return context
