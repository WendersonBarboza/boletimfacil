from django.urls import path

from .views import BoletimPDFView, BoletimView

urlpatterns = [
    path("aluno/<int:aluno_id>/", BoletimView.as_view(), name="boletim_ver"),
    path("aluno/<int:aluno_id>/pdf/", BoletimPDFView.as_view(), name="boletim_pdf"),
]
