
from django.contrib import admin
from .models import Prestamo,Abono,Deudor,Fiador,PeriodoInteres

@admin.register(Deudor)
class DeudorAdmin(admin.ModelAdmin):
    list_display = ('nombre_deudor', 'cedula', 'telefono','direccion')

    search_fields = ('nombre_deudor', 'cedula')

@admin.register(Fiador)
class FiadorAdmin(admin.ModelAdmin):
    list_display = ('nombre_fiador', 'cedula_fiador', 'telefono_fiador', 'direccion_fiador')

@admin.register(Prestamo)
class PrestamoAdmin(admin.ModelAdmin):
    list_display = ('deudor','monto', 'fecha_vencimiento','saldo_restante', 'estado')

@admin.register(Abono)
class AbonoAdmin(admin.ModelAdmin):
    list_display = ('valor','interes_abonado','capital_abonado','prestamo','fecha', 'observacion')

@admin.register(PeriodoInteres)
class PeriodoInteresAdmin(admin.ModelAdmin):
    list_display = ('prestamo','capital_inicial','interes_generado','fecha_inicio','fecha_fin')

