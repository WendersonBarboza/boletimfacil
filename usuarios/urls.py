from django.urls import path

from .views import EmailLoginView, PlanoView, SignupView, ativar_basico_view, ativar_pro_view, logout_view

urlpatterns = [
    path("", EmailLoginView.as_view(), name="login"),
    path("criar-conta/", SignupView.as_view(), name="signup"),
    path("plano/", PlanoView.as_view(), name="plano"),
    path("plano/ativar-pro/", ativar_pro_view, name="plano_ativar_pro"),
    path("plano/ativar-basico/", ativar_basico_view, name="plano_ativar_basico"),
    path("sair/", logout_view, name="logout"),
]
