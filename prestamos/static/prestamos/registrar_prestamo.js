console.log("JavaScript de registrar préstamo cargado");

const tiene_fiador = document.getElementById('tiene_fiador');
const datos_fiador = document.getElementById('datos_fiador');

const modalidad = document.getElementById('id_modalidad');
const campo_fecha_vencimiento = document.getElementById('campo_fecha_vencimiento'); 


 tiene_fiador.addEventListener('change',function(){
    console.log(tiene_fiador.value)
    if (tiene_fiador.value === 'si'){datos_fiador.hidden = false;}
    else {datos_fiador.hidden = true;}
 })

 function mostrar_fecha_vencimiento(){
   if (modalidad.value === 'interes'){
      campo_fecha_vencimiento.hidden = false;
   } else {
      campo_fecha_vencimiento.hidden = true;
   }
 }

 modalidad.addEventListener('change', mostrar_fecha_vencimiento);
 mostrar_fecha_vencimiento()

