from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import Http404
from django.urls import reverse
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView

from .forms import TurmaForm
from .models import Turma


class ProfessorRequiredMixin:
    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return super().dispatch(request, *args, **kwargs)
        if getattr(request.user, "role", None) != "PROFESSOR":
            raise Http404()
        return super().dispatch(request, *args, **kwargs)


class TurmaListView(LoginRequiredMixin, ProfessorRequiredMixin, ListView):
    model = Turma
    template_name = "turmas/lista.html"
    context_object_name = "turmas"

    def get_queryset(self):
        return Turma.objects.filter(professor=self.request.user).order_by("nome")


class TurmaCreateView(LoginRequiredMixin, ProfessorRequiredMixin, CreateView):
    model = Turma
    form_class = TurmaForm
    template_name = "turmas/form.html"

    def form_valid(self, form):
        form.instance.professor = self.request.user
        return super().form_valid(form)

    def get_success_url(self):
        return reverse("turmas_listar")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["titulo"] = "Nova turma"
        return context


class TurmaDetailView(LoginRequiredMixin, ProfessorRequiredMixin, DetailView):
    model = Turma
    template_name = "turmas/detalhe.html"

    def get_queryset(self):
        return Turma.objects.filter(professor=self.request.user).prefetch_related("alunos")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["turma"] = self.object
        context["alunos"] = self.object.alunos.all().order_by("nome")
        return context


class TurmaUpdateView(LoginRequiredMixin, ProfessorRequiredMixin, UpdateView):
    model = Turma
    form_class = TurmaForm
    template_name = "turmas/form.html"

    def get_queryset(self):
        return Turma.objects.filter(professor=self.request.user)

    def get_success_url(self):
        return reverse("turmas_detalhe", kwargs={"pk": self.object.pk})

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["titulo"] = "Editar turma"
        return context


class TurmaDeleteView(LoginRequiredMixin, ProfessorRequiredMixin, DeleteView):
    model = Turma
    template_name = "turmas/confirm_delete.html"

    def get_queryset(self):
        return Turma.objects.filter(professor=self.request.user)

    def get_success_url(self):
        return reverse("turmas_listar")
