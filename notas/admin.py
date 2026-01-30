from django.contrib import admin

from .models import Nota


@admin.register(Nota)
class NotaAdmin(admin.ModelAdmin):
    list_display = ("aluno", "disciplina", "bimestre", "valor", "atualizado_em")
    list_filter = ("disciplina", "bimestre")
    search_fields = ("aluno__nome", "disciplina")
