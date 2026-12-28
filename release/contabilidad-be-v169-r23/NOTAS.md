# Contabilidad Be v169 R23 para Windows x64

Actualización estable para usuarios de Contabilidad Be. La demo conserva su vigencia de 30 días desde el primer uso. Antes de actualizar, genera un respaldo en la aplicación y finaliza las descargas del SAT.

## Cambios

- **Aspel COI**. El libro de pólizas conserva el vínculo entre un recibo de pago y varias facturas. Los vínculos incompletos pasan a revisión.
- **CONTPAQi**. La exportación NG conserva los abonos cuando el cargo llega como texto en cero. Se comprueban importes en centavos, referencias, fecha de aplicación y longitudes de registro.
- **Excel**. Se concilian las parcialidades de facturas de meses anteriores y los saldos PPD. Los libros corregidos pasaron la validación de Microsoft Open XML SDK.
- **Control contable**. Revisión de cuentas ambiguas, saldos y comprobantes cancelados. Alertas de cierre 2026 y referencias parciales para 2027. Se conserva el motor SAT v107.
- **Instalación**. Icono de Contabilidad Be, avance, tiempo transcurrido y apertura automática. Se mantiene el historial de la demo al actualizar desde R22.

## Alcance de la prueba

[Instalación y exportaciones en Windows Server 2022](https://github.com/zoniksr/behost-apks/actions/runs/52356539593). Se comprobaron en una empresa ficticia tres pólizas, ocho partidas, cinco UUID y $2,471.23 MXN tanto en cargos como en abonos. Se validaron cuatro libros y un TXT. Queda pendiente comprobar la importación en las aplicaciones comerciales Aspel COI, CONTPAQi y Excel de escritorio. Usa primero una empresa de pruebas con el catálogo y la versión correspondientes. No se usaron credenciales del SAT.

Descarga el instalador **Contabilidad_Be_v169_R23_Windows_x64.exe**. En R22 también puedes abrir Licencia y comprobar las actualizaciones. El ejecutable no lleva firma Authenticode. Para verificar su integridad, compara el SHA-256 con el archivo adjunto SHA256SUMS.txt.

SHA-256 del instalador  
`38a4f1cc4b061b5de4a67967e2abad1443a3d6b30dc8b9d18162d75c22e37a4c`
