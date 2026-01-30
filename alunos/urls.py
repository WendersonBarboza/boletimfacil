from django.urls import path

from .views import (
    AlunoCreateView,
    AlunoDeleteView,
    AlunoDetailView,
    AlunoUpdateView,
    NotaDeleteView,
    NotaUpdateView,
    ObservacaoUpdateView,
)

urlpatterns = [
    path("turma/<int:turma_id>/novo/", AlunoCreateView.as_view(), name="alunos_novo"),
    path("<int:pk>/", AlunoDetailView.as_view(), name="alunos_detalhe"),
    path("<int:pk>/editar/", AlunoUpdateView.as_view(), name="alunos_editar"),
    path("<int:pk>/excluir/", AlunoDeleteView.as_view(), name="alunos_excluir"),
    path("notas/<int:pk>/editar/", NotaUpdateView.as_view(), name="notas_editar"),
    path("notas/<int:pk>/excluir/", NotaDeleteView.as_view(), name="notas_excluir"),
    path("observacoes/<int:pk>/editar/", ObservacaoUpdateView.as_view(), name="observacoes_editar"),
]
