from pathlib import Path

from django.conf import settings
from django.http import HttpResponse
from django.http import Http404
from django.views.generic import TemplateView


def _static_pwa_path(filename: str) -> Path:
    return Path(settings.BASE_DIR) / "static" / "pwa" / filename


def manifest_view(request):
    content = _static_pwa_path("manifest.webmanifest").read_text(encoding="utf-8")
    return HttpResponse(content, content_type="application/manifest+json")


def service_worker_view(request):
    content = _static_pwa_path("sw.js").read_text(encoding="utf-8")
    return HttpResponse(content, content_type="application/javascript")


def ping_view(request):
    return HttpResponse("", status=204)


class OfflineView(TemplateView):
    template_name = "pwa/offline.html"


class PendenciasView(TemplateView):
    template_name = "pwa/pendencias.html"

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            raise Http404()
        if getattr(request.user, "plan", None) != "PRO":
            raise Http404()
        return super().dispatch(request, *args, **kwargs)
