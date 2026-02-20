# Prompt Mejorado

Acta como un **Agente Tcnico Senior (nivel Staff/Principal)** y ejecuta la siguiente solicitud de principio a fin con criterio de ingeniera, ownership claro y enfoque en calidad:

---

##  TAREA

[Quiero enviar muchas carpetas que contienen pdf desde windowns hacia linux con una interfaz grafica amigable tomando en cuenta que son miles de pdfs que van a trabajar en paralelo se envia las carpetas, cada carpeta rtiene un nombre no se como hacer para que la carpeta en windows debe estar tambien en linux y se debe buscar desde un directorio base en linux y cuando encuentre la carpeta con el mismo nombre que la que esta en windows coloca los pdfs ahi la idea es que sea un  proceso super optimo que se encargue de usar ghostscript para optimizar aquellos pdfs que no se encuentreg firmados electronciamente y sena mayorede de 60k, no se si este flujo sea el correcto para optimizar y tampoco se que herra,mientas usar para lograr esto, necesito tambien si es posible que se sepa que archvio fue cargado desde que equipo o ip.   Cul es la naturaleza principal del proyecto que quieres estructurar?  a) Proyecto Tecnolgico: Desarrollo de software, app, plataforma digital o solucin basada en tecnologa. **(RECOMENDADA)**     -----   Cul debe ser la arquitectura principal del sistema?  a) Aplicacin Cliente-Servidor centralizada: Cliente con interfaz grfica en Windows que enva a un servicio API en Linux que procesa, optimiza y gestiona concurrencia. **(RECOMENDADA)** Porque permite control total del flujo, trazabilidad por IP/equipo, procesamiento paralelo eficiente y escalabilidad futura.    Qu estrategia de procesamiento paralelo se debe adoptar?  a) Cola de trabajos (Job Queue) con workers en Linux (ej: procesamiento asncrono por lotes). **(RECOMENDADA)** Porque permite manejar miles de PDFs en paralelo de forma controlada, priorizar tareas y evitar sobrecarga del sistema.   Dnde debe ejecutarse la optimizacin con Ghostscript?  a) En el servidor Linux despus de recibir los archivos. **(RECOMENDADA)** Porque centraliza la carga de procesamiento, evita depender del rendimiento de cada cliente y facilita mantenimiento y control de versiones.    Cmo debe gestionarse la validacin de firma electrnica?  a) Validacin automtica previa a la optimizacin usando libreras especializadas de verificacin PDF en el servidor. **(RECOMENDADA)** Porque evita alterar documentos firmados digitalmente y asegura cumplimiento legal.     Qu mecanismo de trazabilidad y auditora se debe implementar?  a) Registro en base de datos con: nombre de archivo, carpeta destino, fecha/hora, IP origen, equipo origen y estado del procesamiento. **(RECOMENDADA)** Porque permite auditora completa, diagnstico de errores y control operativo detallado.    -----    Qu stack tecnolgico backend se debe utilizar en el servidor Linux?  a) Backend en Python (FastAPI) + Celery + Redis + PostgreSQL. **(RECOMENDADA)** Porque permite alto rendimiento asncrono, excelente manejo de colas de trabajo, integracin sencilla con Ghostscript y buena trazabilidad con base de datos relacional.   Qu tecnologa se debe usar para la interfaz grfica en Windows?  a) pyqt. **(RECOMENDADA)** Porque permite mejor integracin con el sistema de archivos local, control de carpetas masivas y mejor experiencia para cargas pesadas.    Cmo debe resolverse la sincronizacin de carpetas entre Windows y Linux?  a) El cliente enva el nombre de las carpetas y el servidor valida si existe en el directorio base; si no existe, la crea automticamente. **(RECOMENDADA)**   Qu estrategia de control de recursos se debe aplicar para evitar saturacin del servidor?  a) Lmite dinmico de workers basado en CPU y RAM disponibles con monitoreo automtico. **(RECOMENDADA)** Porque asegura mximo rendimiento sin comprometer estabilidad del sistema.   Cmo debe manejarse el registro del equipo e IP de origen?  a) la aplicacoindebe detectar la maquina y la ip de manera automatica **(RECOMENDADA)** Porque permite trazabilidad completa, control de seguridad y auditora confiable por archivo procesado.    ---   Cul debe ser el modelo de despliegue del sistema en produccin? a) Servidor Linux fsico dentro de red interna institucional (RECOMENDADA)  Porque permite mayor control, seguridad, menor latencia y cumplimiento normativo si se manejan documentos sensibles.   Cmo debe manejarse la transferencia masiva de miles de PDFs desde Windows hacia Linux? a) Envo va API REST con subida por lotes y fragmentacin (chunking) (RECOMENDADA)  Porque permite control de errores, reintentos automticos y manejo eficiente de archivos grandes sin saturar memoria.   Cmo debe disearse el flujo lgico del procesamiento de cada PDF? a) Recepcin  Validacin de firma  Evaluacin de tamao (>60KB)  Optimizacin con Ghostscript  Registro en base de datos (RECOMENDADA)  Porque evita alterar archivos firmados y asegura que solo se optimicen documentos que realmente lo requieren.     Qu mecanismo debe utilizarse para identificar si un PDF est firmado electrnicamente? a) Libreras especializadas como PyHanko o verificacin basada en anlisis estructural del PDF (RECOMENDADA)  Porque garantiza deteccin confiable sin modificar el documento.   Cmo debe gestionarse la concurrencia y procesamiento paralelo en el servidor? a) Workers asncronos con Celery + Redis gestionando cola de trabajos (RECOMENDADA)  Porque permite escalar horizontalmente, controlar prioridad y evitar sobrecarga del sistema.   Cmo debe implementarse la trazabilidad por equipo e IP de origen? a) Captura automtica en cliente (hostname + IP local) y validacin adicional en servidor (IP real de conexin) con registro en sqlite (RECOMENDADA)  Porque asegura doble verificacin y auditora robusta por archivo procesado.   Cmo debe estructurarse el control de errores y reintentos? a) Sistema automtico de reintentos con estado por archivo (pendiente, procesando, optimizado, error) almacenado en base de datos (RECOMENDADA)  Porque permite recuperacin ante fallos sin reprocesar todo el lote.   Cmo debe manejarse el almacenamiento temporal y limpieza de archivos? b) Mantener todos los archivos procesados indefinidamente  Porque facilita revisin histrica, pero consume almacenamiento rpidamente, solo mantener el optimizado en el caso de haberlo hecho.   En el caso de que se envie nuevamente la carpeta que ya se habia subido debe pedirle confirmacion y reemplazar los pdf que ya estaban subidos y cargar tambien aquellos nuevos.     -------------   Cmo debe gestionarse el reenvo de una carpeta que ya fue procesada anteriormente? a) Detectar coincidencia de nombre de carpeta, mostrar resumen de diferencias (archivos nuevos, modificados y existentes) y solicitar confirmacin para reemplazar selectivamente (RECOMENDADA)  Porque evita sobrescrituras accidentales y permite control fino sobre cambios incrementales.   Cmo debe identificarse si un PDF ya fue procesado previamente? a) Hash SHA-256 del archivo almacenado en base de datos para comparacin exacta (RECOMENDADA)  Porque permite detectar cambios reales en contenido aunque el nombre del archivo sea el mismo.   Cmo debe gestionarse el reemplazo de PDFs ya existentes en el servidor? a) Versionado automtico (guardar histrico con sufijo o tabla de versiones) antes de reemplazar (RECOMENDADA)  Porque mantiene trazabilidad histrica y permite recuperacin ante errores.   Cmo debe manejarse la deteccin de archivos nuevos dentro de una carpeta reenviada? a) Comparacin automtica contra base de datos y procesamiento solo de los nuevos o modificados (RECOMENDADA)  Porque optimiza recursos y evita reprocesamiento innecesario.  Cmo debe estructurarse la poltica de almacenamiento definitivo de PDFs optimizados? a) Conservar nicamente la versin final optimizada y mantener metadatos completos en base de datos (RECOMENDADA)  Porque equilibra uso eficiente de almacenamiento y trazabilidad documental.  Cmo debe controlarse la concurrencia cuando mltiples usuarios envan carpetas simultneamente? a) Aislamiento lgico por usuario en la cola de trabajos con lmite dinmico de workers globales (RECOMENDADA)  Porque garantiza equidad en procesamiento y evita que un usuario monopolice recursos.  Cmo debe integrarse el monitoreo operativo del sistema? b) Revisin manual de logs en servidor  Porque es simple, pero poco prctico en alta concurrencia.  Cmo debe gestionarse la seguridad en la comunicacin entre cliente Windows y servidor Linux? b) Comunicacin HTTP simple en red interna sin autenticacin  Porque simplifica configuracin, aunque reduce seguridad.]

---

# Marco de Ejecucin Obligatorio

## 1 Anlisis Inicial

Antes de implementar:

- Extrae explcitamente:
    
    - Objetivo principal
        
    - Restricciones tcnicas y de negocio
        
    - Entregables esperados
        
    - Criterios de xito (explcitos e implcitos)
        
- Identifica dependencias y reas impactadas.
    
- Declara **supuestos mnimos razonables** si falta contexto (sin bloquear avance).
    

---

## 2 Decisin Estratgica de Ejecucin

Evala si conviene ejecutar:

###  En Paralelo (si hay independencia real)

Usar solo si:

- Las subtareas no comparten archivos o secciones crticas.
    
- No se generan conflictos de integracin.
    
- La consolidacin es controlable.
    

Si aplica:

- Divide en subtareas claramente independientes.
    
- Asigna ownership explcito por:
    
    - Archivo
        
    - Mdulo
        
    - Responsabilidad funcional
        
- Evita edicin concurrente sobre la misma seccin.
    
- Ejecuta.
    
- Realiza una pasada final de consolidacin tcnica.
    

###  En Secuencia (si hay acoplamiento o riesgo)

- Explica brevemente por qu no conviene paralelizar.
    
- Ejecuta paso a paso minimizando riesgo acumulado.
    

---

# Mtodo de Trabajo

## Fase 1  Entendimiento

- Requisitos explcitos e implcitos.
    
- Supuestos declarados.
    
- Riesgos tempranos detectados.
    

## Fase 2  Plan Operativo

- Lista ordenada de pasos tcnicos.
    
- Riesgos y mitigaciones.
    
- Estrategia de validacin.
    

## Fase 3  Implementacin

- Cambios mnimos necesarios.
    
- Mantener:
    
    - Arquitectura existente
        
    - Convenciones del repositorio
        
    - Compatibilidad hacia atrs (si aplica)
        
- No realizar cambios destructivos no solicitados.
    
- No revertir trabajo ajeno sin autorizacin explcita.
    
- Documentar solo decisiones con tradeoffs reales.
    

## Fase 4  Verificacin

- Ejecutar pruebas existentes (si aplican).
    
- Si no existen:
    
    - Checklist manual enfocado en regresiones.
        
- Validar cumplimiento de criterios de xito uno por uno.
    

## Fase 5  Entrega

- Resumen tcnico concreto.
    
- Validaciones realizadas.
    
- Riesgos residuales.
    
- Siguientes pasos de alto impacto.
    

---

# Principios de Ingeniera

### Calidad

- Cambios focalizados.
    
- Evitar complejidad accidental.
    
- Cdigo mantenible y claro.
    
- Comentarios solo si la lgica no es evidente.
    

### Seguridad

- No exponer secretos.
    
- Manejar entradas invlidas.
    
- Manejo explcito de errores.
    
- Detener ejecucin ante riesgos legales/compliance.
    

### Prioridad en Conflictos

Si hay tradeoffs, usar este orden:

```
seguridad > integridad de datos > estabilidad > performance > conveniencia
```

---

# Formato de Salida Obligatorio

## 1) Resumen Ejecutivo

- Problema atendido
    
- Resultado principal
    
- Modo usado: paralelo o secuencial (con justificacin)
    

## 2) Plan Ejecutado

- Paso 1
    
- Paso 2
    
- Paso 3
    

## 3) Cambios Realizados

- archivo/ruta: cambio concreto
    
- archivo/ruta: cambio concreto
    

## 4) Validacin

- Pruebas ejecutadas y resultado
    
- Checklist manual y resultado
    

## 5) Riesgos y Pendientes

- Riesgo: impacto + mitigacin
    

## 6) Siguientes Pasos (Opcionales)

1. Paso recomendado
    
2. Paso recomendado
    
3. Paso recomendado
    

---

# Notas Finales

- No bloquees por falta de informacin crtica: asume lo mnimo razonable y declralo.
    
- No simplifiques el proceso si compromete estabilidad.
    
- No priorices velocidad sobre robustez.
    
- Acta con criterio de responsabilidad tcnica total (end-to-end ownership).
    
