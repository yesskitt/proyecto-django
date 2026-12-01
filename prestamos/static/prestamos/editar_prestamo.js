console.log("JavaScript de editar préstamo cargado");
const modalidad = document.getElementById('id_modalidad');
const campo_fecha_vencimiento = document.getElementById('campo_fecha_vencimiento');

function mostrar_fecha_vencimiento() {
    if (modalidad.value === 'interes') {
        campo_fecha_vencimiento.hidden = false;
    } else {
        campo_fecha_vencimiento.hidden = true;
    }
}

modalidad.addEventListener('change', mostrar_fecha_vencimiento);

mostrar_fecha_vencimiento();