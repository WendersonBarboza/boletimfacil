from django.contrib import admin

from .models import Turma


@admin.register(Turma)
class TurmaAdmin(admin.ModelAdmin):
    list_display = ("nome", "professor", "criado_em")
    search_fields = ("nome", "professor__email")
