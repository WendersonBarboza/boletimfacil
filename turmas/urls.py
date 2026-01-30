from django.urls import path

from .views import (
    TurmaCreateView,
    TurmaDeleteView,
    TurmaDetailView,
    TurmaListView,
    TurmaUpdateView,
)

urlpatterns = [
    path("", TurmaListView.as_view(), name="turmas_listar"),
    path("nova/", TurmaCreateView.as_view(), name="turmas_nova"),
    path("<int:pk>/", TurmaDetailView.as_view(), name="turmas_detalhe"),
    path("<int:pk>/editar/", TurmaUpdateView.as_view(), name="turmas_editar"),
    path("<int:pk>/excluir/", TurmaDeleteView.as_view(), name="turmas_excluir"),
]
