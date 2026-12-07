from django.shortcuts import render, get_object_or_404,redirect
from .models import Prestamo, Deudor,Fiador,Abono,PeriodoInteres,Recibo
from decimal import Decimal,InvalidOperation
from django.utils import timezone
from django.contrib import messages
from django.contrib.auth.decorators import login_required, permission_required
from .forms import PrestamoForm,DeudorForm,FiadorForm,RegistroForm
from django.contrib.auth.models import User
from dateutil.relativedelta import relativedelta
from django.db import transaction
from django.urls import reverse



@login_required
@permission_required('prestamos.add_prestamo')
def registrar_prestamo(request):

    if request.method == 'POST':

        form= PrestamoForm(request.POST)
        deudor_form= DeudorForm(request.POST)
        fiador_form= FiadorForm(request.POST)

        tiene_fiador= request.POST.get('tiene_fiador','')

        if form.is_valid() and deudor_form.is_valid():
            
            if tiene_fiador == 'si':
                if not fiador_form.is_valid():
                   return render(request, 'prestamos/registrar_prestamo.html',{
                       'form': form,
                       'deudor_form': deudor_form,
                       'fiador_form': fiador_form,
                       'tiene_fiador': tiene_fiador
                   }) 

                nombre_fiador = fiador_form.cleaned_data['nombre_fiador']
                cedula_fiador = fiador_form.cleaned_data['cedula_fiador']
                telefono_fiador = fiador_form.cleaned_data['telefono_fiador']
                direccion_fiador = fiador_form.cleaned_data['direccion_fiador']


            monto = form.cleaned_data["monto"]
            porcentaje = form.cleaned_data["porcentaje"]
            fecha_prestamo = form.cleaned_data["fecha_prestamo"]
            fecha_vencimiento = form.cleaned_data["fecha_vencimiento"]
            observaciones = form.cleaned_data["observaciones"]

            nombre_deudor= deudor_form.cleaned_data['nombre_deudor']
            cedula= deudor_form.cleaned_data['cedula']
            telefono= deudor_form.cleaned_data['telefono']
            direccion= deudor_form.cleaned_data['direccion']


            deudor = Deudor.objects.filter(cedula= cedula).first()
            if deudor is None:
                deudor = Deudor.objects.create(
                    nombre_deudor=nombre_deudor,
                    cedula=cedula, 
                    telefono=telefono,
                    direccion=direccion
                )

            prestamos = Prestamo.objects.filter(deudor=deudor)
            for i in prestamos:
                if i.estado() in ['pendiente', 'vencido']:
                    messages.error(request, 'Ya existe un prestamo activo con esta cedula')
                    return render(request, 'prestamos/registrar_prestamo.html',{
                        'form': form,
                        'deudor_form': deudor_form,
                        'fiador_form': fiador_form,
                        'tiene_fiador':tiene_fiador
                    })

            fiador= None
            if tiene_fiador == 'si': 
                fiador = Fiador.objects.create(
                    nombre_fiador = nombre_fiador,
                    cedula_fiador = cedula_fiador,
                    telefono_fiador = telefono_fiador,
                    direccion_fiador = direccion_fiador
                )

            prestamo = Prestamo.objects.create(
                monto = monto,
                porcentaje = porcentaje,
                fecha_prestamo=fecha_prestamo,
                fecha_vencimiento=fecha_vencimiento,
                modalidad= form.cleaned_data['modalidad'],
                observaciones=observaciones,
                deudor=deudor,
                fiador_opcional=fiador,
                usuario=request.user
            )

            crear_periodo_inicial(prestamo)

            messages.success(request,'El prestamo se guardo correctamente')
            return redirect('registrar_prestamo')

    else:
        form = PrestamoForm()
        deudor_form = DeudorForm()
        fiador_form = FiadorForm()
        tiene_fiador = ''
    
    return render(request, 'prestamos/registrar_prestamo.html',{
        'form': form,
        'deudor_form': deudor_form,
        'fiador_form': fiador_form,
        'tiene_fiador':tiene_fiador
    })

@login_required
@transaction.atomic
def registrar_abono(request, id):
    prestamo = get_object_or_404(
        Prestamo,
        id=id,
        usuario=request.user
    )

    crear_periodo_posterior(prestamo)

    if request.method == 'POST':

        # 1. Convertir el valor ingresado
        try:
            valor = Decimal(request.POST.get('valor', '0'))
        except (InvalidOperation, TypeError, ValueError):
            messages.error(request, "Valor inválido")
            return redirect('registrar_abono', id=prestamo.id)

        # 2. Validar que el valor sea positivo
        if valor <= 0:
            messages.error(request, "El valor del abono debe ser mayor a 0")
            return redirect('registrar_abono', id=prestamo.id)

        # 3. Preparar el abono
        abono = Abono(
            prestamo=prestamo,
            valor=valor,
            fecha=timezone.now().date(),
            observacion=request.POST.get('observacion', '')
        )

        # 4. Distribuir el dinero entre intereses y capital
        resultado = abono.distribuir_abono()

        if isinstance(resultado, str):
            messages.error(request, resultado)
            return redirect('registrar_abono', id=prestamo.id)

        interes_abonado, capital_abonado = resultado

        if capital_abonado > prestamo.saldo_restante():
            messages.error(request, 'El abono supera el capital pendiente')
            return redirect('registrar_abono', id=prestamo.id)

        # 5. Comprobar si se necesita crear el período de cancelación
        datos_periodo = getattr(
            abono,
            'periodo_cancelacion_pendiente',
            None
        )

        if datos_periodo is not None:
            (
                fecha_inicio,
                fecha_fin,
                capital_inicial,
                interes_generado
            ) = datos_periodo

            prestamo.periodointeres_set.create(
                fecha_inicio=fecha_inicio,
                fecha_fin=fecha_fin,
                capital_inicial=capital_inicial,
                interes_generado=interes_generado
            )

        # 6. Guardar el abono
        abono.save()

        # 7. Comprobar si el préstamo quedó cancelado
        prestamo_cancelado=False

        if (
            prestamo.saldo_restante() <= 0
            and prestamo.interes_pendiente() <= 0
        ):
            prestamo.fecha_cancelacion = abono.fecha
            prestamo.save(update_fields=['fecha_cancelacion'])
            
            prestamo_cancelado= True

        # 8. Crear el recibo con los saldos posteriores al pago
        recibo = Recibo.objects.create(
            abono=abono,
            capital_pendiente=prestamo.saldo_restante(),
            interes_pendiente=prestamo.interes_pendiente(),
            deuda_total_pendiente=prestamo.deuda_total_pendiente()
        )

        # 9. Redirigir al recibo
        if prestamo_cancelado == True:
            messages.success(request, "¡El préstamo ha sido cancelado totalmente!")
        else:
            messages.success(request, "Abono registrado correctamente")
            
        return redirect('ver_recibo', id=recibo.id)

    return render(request, 'prestamos/abono.html', {
        'prestamo': prestamo,
        'observacion': request.POST.get('observacion', '')
    })



@login_required
@permission_required('prestamos.view_prestamo')
def buscar_prestamo_por_cedula(request):
    cedula = request.GET.get('cedula', '').strip()
    estado_filtro = request.GET.get('estado', '').strip()

    if not cedula and not estado_filtro:
        prestamos = Prestamo.objects.none()
        messages.info(request, 'Ingresar una opcion para buscar')
    else:
        prestamos = Prestamo.objects.filter(usuario=request.user)

        if cedula:
            prestamos = prestamos.filter(deudor__cedula=cedula)

        if estado_filtro:
            prestamos = [
                p for p in prestamos
                if p.estado() == estado_filtro
            ]

    
    pendientes = sum(1 for p in prestamos if p.estado() == 'pendiente')
    pagados = sum(1 for p in prestamos if p.estado() == 'pagado')
    vencidos = sum(1 for p in prestamos if p.estado() == 'vencido')

    # Totales de capital
    total_prestado = sum(p.monto for p in prestamos)
    saldo_restante = sum(p.saldo_restante() for p in prestamos)

    # Totales de intereses
    total_interes_generado = sum(
        p.interes_acumulado() for p in prestamos
    )
    total_interes_abonado = sum(
        p.intereses_abonados() for p in prestamos
    )
    total_interes_pendiente = sum(
        p.interes_pendiente() for p in prestamos
    )

    # Total recuperado: capital + intereses recibidos
    total_recuperado = sum(
        abono.capital_abonado + abono.interes_abonado
        for p in prestamos
        for abono in p.abono_set.all()
    )

    # Deuda total pendiente
    total_deuda_pendiente = sum(
        p.deuda_total_pendiente() for p in prestamos
    )

    total_prestamos = len(prestamos)

    if not prestamos and (cedula or estado_filtro):
        messages.error(
            request,
            'No existe un prestamo con esa informacion'
        )
    for p in prestamos:
        p.total_recuperado = sum(
            abono.capital_abonado + abono.interes_abonado
            for abono in p.abono_set.all()
        )

    return render(request, 'prestamos/buscar_cedula.html', {
        'prestamos': prestamos,
        'total_prestamos': total_prestamos,
        'pendientes': pendientes,
        'pagados': pagados,
        'vencidos': vencidos,
        'total_prestado': total_prestado,
        'total_saldo_restante': saldo_restante,
        'total_interes_generado': total_interes_generado,
        'total_interes_abonado': total_interes_abonado,
        'total_interes_pendiente': total_interes_pendiente,
        'total_recuperado': total_recuperado,
        'total_deuda_pendiente': total_deuda_pendiente,
        'cedula': cedula,
        'estado_seleccionado': estado_filtro,
    })



def registrar_usuario(request):
    if request.method == "POST":

        registro_form= RegistroForm(request.POST)

        if registro_form.is_valid():

            nombre_usuario= registro_form.cleaned_data['username']
            password= registro_form.cleaned_data['password']
            email= registro_form.cleaned_data['email']
            nombre= registro_form.cleaned_data['first_name']
            apellido= registro_form.cleaned_data['last_name']

            usuario= User(username=nombre_usuario)
            usuario.set_password(password)
            usuario.email= email
            usuario.first_name= nombre
            usuario.last_name= apellido
            usuario.save()

            messages.success(request, 'El usuario se creo exitosamente')
            return redirect('login')

    else:
        registro_form= RegistroForm()

    return render(request, 'prestamos/registro_usuario.html',{
        'registro_form': registro_form,
    } )

def crear_periodo_inicial(prestamo):
    capital_inicial = prestamo.saldo_restante()

    interes_generado = prestamo.interes_periodo(capital_inicial)

    fecha_inicio = prestamo.fecha_prestamo

    fecha_fin = fecha_inicio + relativedelta(months=1)

    if PeriodoInteres.objects.filter(
        prestamo = prestamo,
        fecha_inicio = fecha_inicio,
        fecha_fin = fecha_fin
        ).exists():
        return
    
    PeriodoInteres.objects.create(
        capital_inicial = capital_inicial,
        interes_generado = interes_generado,
        fecha_inicio = fecha_inicio,
        fecha_fin = fecha_fin,
        prestamo = prestamo
        )

def crear_periodo_posterior(prestamo):
    ultimo_periodo = prestamo.periodointeres_set.order_by('-fecha_fin').first()

    if ultimo_periodo is None:
        return

    hoy= timezone.now().date()

    while True:
        fecha_inicio = ultimo_periodo.fecha_fin
        fecha_fin = fecha_inicio + relativedelta(months=1)

        if hoy <= fecha_inicio or hoy < fecha_fin:
            return
        
        capital_inicial = prestamo.monto

        abonos_periodo= prestamo.abono_set.filter(fecha__lt=fecha_fin)

        for abono in abonos_periodo:
            capital_inicial -= abono.capital_abonado

        if capital_inicial <= 0:
            return
        
        periodo_existente= PeriodoInteres.objects.filter(
            prestamo=prestamo,
            fecha_inicio=fecha_inicio,
            fecha_fin=fecha_fin).first()

        if periodo_existente:
            ultimo_periodo = periodo_existente
            continue

        interes_generado= prestamo.interes_periodo(capital_inicial)
        
        ultimo_periodo=PeriodoInteres.objects.create(
            capital_inicial=capital_inicial,
            interes_generado=interes_generado,
            fecha_inicio=fecha_inicio,
            fecha_fin=fecha_fin,
            prestamo=prestamo
            
            )

@login_required
def historial_abonos(request, id):
    prestamo = get_object_or_404(
        Prestamo,
        id=id,
        usuario=request.user
    )

    abonos = prestamo.abono_set.all().order_by('-fecha')

    return render(request, 'prestamos/historial_abonos.html', {
        'prestamo': prestamo,
        'abonos': abonos
    })


@login_required
def ver_recibo(request, id):
    recibo = get_object_or_404(
        Recibo,
        id=id,
        abono__prestamo__usuario=request.user
    )

    prestamo = recibo.abono.prestamo

    proximo_interes_estimado = (
        recibo.capital_pendiente
        * prestamo.porcentaje
        / Decimal('100')
    )

    total_estimado_proximo_periodo = (
        recibo.capital_pendiente + proximo_interes_estimado
    )

    return render(request, 'prestamos/recibo.html', {
        'recibo': recibo,
        'proximo_interes_estimado': proximo_interes_estimado,
        'total_estimado_proximo_periodo': total_estimado_proximo_periodo,
    })

@login_required
@permission_required('prestamos.change_prestamo')
@transaction.atomic
def editar_prestamo(request, id):

    prestamo = get_object_or_404(
        Prestamo,
        id=id,
        usuario=request.user
    )

    periodos = prestamo.periodointeres_set.all()

    if prestamo.abono_set.exists() or periodos.count() > 1:
        messages.error(
            request,
            "Este préstamo ya tiene movimientos y no puede editarse."
        )
        return redirect('buscar_prestamo')

    if request.method == 'POST':
        form = PrestamoForm(request.POST, instance=prestamo)

        if form.is_valid():
            prestamo = form.save()

            periodos.delete()

            crear_periodo_inicial(prestamo)

            messages.success(
                request,
                "Préstamo actualizado correctamente."
            )

            return redirect('buscar_prestamo')

    else:
        form = PrestamoForm(instance=prestamo)

    return render(
        request,
        'prestamos/editar_prestamo.html',
        {
            'form': form,
            'prestamo': prestamo
        }
    )
@login_required
@permission_required('prestamos.change_deudor')####
def editar_deudor(request,id):

    prestamo= get_object_or_404(
        Prestamo,
        id=id,
        usuario=request.user
    )

    deudor= prestamo.deudor
    cedula = request.GET.get('cedula', '')
    estado_seleccionado = request.GET.get('estado', '')

    if request.method == "POST":

        form= DeudorForm(request.POST,instance= deudor )

        if form.is_valid():

            form.save()

            messages.success(request, 'Información del deudor actualizada correctamente.') ###
            
            url = reverse('buscar_prestamo')
            parametros = request.GET.urlencode()
            
            return redirect(f'{url}?{parametros}')

    else:

        form= DeudorForm(instance=deudor)

    return render (request, 'prestamos/editar_deudor.html',{
        'form': form,
        'deudor': deudor,
        'prestamo': prestamo,
        'cedula' : cedula,
        'estado_seleccionado' : estado_seleccionado
    })


@login_required
@permission_required('prestamos.change_fiador')
def editar_fiador(request, id):

    prestamo = get_object_or_404(
        Prestamo,
        id=id,
        usuario=request.user
    )

    fiador = prestamo.fiador_opcional

    if fiador is None:
        messages.error(request, 'Este préstamo no tiene fiador registrado.')
        return redirect('buscar_prestamo')

    cedula = request.GET.get('cedula', '')
    estado_seleccionado = request.GET.get('estado', '')

    if request.method == 'POST':

        form = FiadorForm(request.POST, instance=fiador)

        if form.is_valid():

            form.save()

            messages.success(
                request,
                'Información del fiador actualizada correctamente.'
            )

            url = reverse('buscar_prestamo')
            parametros = request.GET.urlencode()

            return redirect(f'{url}?{parametros}')

    else:

        form = FiadorForm(instance=fiador)

    return render(request, 'prestamos/editar_fiador.html', {
        'form': form,
        'fiador': fiador,
        'prestamo': prestamo,
        'cedula': cedula,
        'estado_seleccionado': estado_seleccionado
    })



    

        





















