from django.contrib import admin
from django.urls import include, path

from usuarios.views import DashboardView
from .pwa_views import OfflineView, PendenciasView, manifest_view, ping_view, service_worker_view

urlpatterns = [
    path("admin/", admin.site.urls),
    path("login/", include("usuarios.urls")),
    path("", DashboardView.as_view(), name="dashboard"),
    path("turmas/", include("turmas.urls")),
    path("alunos/", include("alunos.urls")),
    path("boletins/", include("boletins.urls")),
    path("manifest.webmanifest", manifest_view, name="pwa_manifest"),
    path("__ping__/", ping_view, name="pwa_ping"),
    path("sw.js", service_worker_view, name="pwa_service_worker"),
    path("offline/", OfflineView.as_view(), name="pwa_offline"),
    path("offline/pendencias/", PendenciasView.as_view(), name="pwa_pendencias"),
]
