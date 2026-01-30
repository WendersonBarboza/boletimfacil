from django.contrib import admin

from .models import Aluno, Observacao


@admin.register(Aluno)
class AlunoAdmin(admin.ModelAdmin):
    list_display = ("nome", "turma", "email", "criado_em")
    search_fields = ("nome", "email", "turma__nome")


@admin.register(Observacao)
class ObservacaoAdmin(admin.ModelAdmin):
    list_display = ("aluno", "criado_em", "criado_por")
    search_fields = ("aluno__nome", "texto")
