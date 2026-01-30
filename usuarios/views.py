from django.contrib.auth import logout
from django.contrib.auth import login
from django.contrib import messages
from django.contrib.auth.views import LoginView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import redirect
from django.urls import reverse
from django.views.generic import TemplateView
from django.views.generic.edit import FormView
from django.views.decorators.http import require_POST
from django.db.models import Avg, Count, Sum

from alunos.models import Observacao
from notas.models import Nota
from turmas.models import Turma

from .forms import SignupForm


class EmailLoginView(LoginView):
    template_name = "auth/login.html"
    redirect_authenticated_user = True


class SignupView(FormView):
    template_name = "auth/signup.html"
    form_class = SignupForm

    def get_success_url(self):
        return reverse("dashboard")

    def form_valid(self, form):
        user = form.save()
        login(self.request, user)
        return super().form_valid(form)


def logout_view(request):
    logout(request)
    messages.info(request, "Você saiu da sua conta.")
    return redirect("login")


class DashboardView(LoginRequiredMixin, TemplateView):
    template_name = "dashboard.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        if getattr(self.request.user, "role", None) == "PROFESSOR":
            turmas_qs = (
                Turma.objects.filter(professor=self.request.user)
                .annotate(alunos_count=Count("alunos"))
                .order_by("nome")
            )
            context["turmas"] = turmas_qs
            context["turmas_count"] = turmas_qs.count()
            context["alunos_count"] = turmas_qs.aggregate(total=Sum("alunos_count"))["total"] or 0

            notas_media = (
                Nota.objects.filter(aluno__turma__professor=self.request.user).aggregate(media=Avg("valor"))[
                    "media"
                ]
            )
            context["media_geral"] = notas_media

            context["observacoes_recentes"] = (
                Observacao.objects.filter(aluno__turma__professor=self.request.user)
                .select_related("aluno")
                .order_by("-criado_em")[:5]
            )
            context["observacoes_recentes_count"] = len(context["observacoes_recentes"])
        else:
            context["turmas"] = []
            context["turmas_count"] = 0
            context["alunos_count"] = 0
            context["media_geral"] = None
            context["observacoes_recentes"] = []
            context["observacoes_recentes_count"] = 0
        return context


class PlanoView(LoginRequiredMixin, TemplateView):
    template_name = "usuarios/plano.html"


@require_POST
def ativar_pro_view(request):
    if not request.user.is_authenticated:
        return redirect("login")
    if getattr(request.user, "role", None) != "PROFESSOR":
        return redirect("dashboard")
    request.user.plan = "PRO"
    request.user.save(update_fields=["plan"])
    messages.success(request, "Plano Pro ativado.")
    return redirect("plano")


@require_POST
def ativar_basico_view(request):
    if not request.user.is_authenticated:
        return redirect("login")
    if getattr(request.user, "role", None) != "PROFESSOR":
        return redirect("dashboard")
    request.user.plan = "BASICO"
    request.user.save(update_fields=["plan"])
    messages.success(request, "Plano Básico ativado.")
    return redirect("plano")
