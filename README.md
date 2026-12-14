# NILEXT

Android como pantalla remota de un **segundo escritorio XFCE independiente** en Kali Linux, conectado por USB.

## Funcionamiento

NILEXT no modifica la resolucion ni el framebuffer del escritorio principal. Crea un servidor X virtual en `:1` con Xvfb y ejecuta una sesion XFCE separada.

- Escritorio principal: permanece en la sesion X11 actual.
- Escritorio Android: XFCE independiente, con fondo, paneles, ventanas y configuracion propios.
- Imagen: x11vnc transmite el display virtual por VNC.
- Transporte: ADB Reverse lleva el puerto VNC por el cable USB.
- Entrada: x2x permite cruzar el borde derecho del escritorio principal para enviar mouse y teclado al display virtual.

## Requisitos

- Kali Linux con XFCE en una sesion X11.
- Android con depuracion USB activada y ordenador autorizado.
- Cable USB de datos.
- AVNC instalado en Android.

## Instalacion

```bash
sudo apt update
sudo apt install -y adb xvfb x11vnc x2x xfce4 dbus-x11
sudo install -m755 nilext /usr/local/bin/nilext
```
  MOVIL:
  ir a https://f-droid.org/es/packages/com.gaurav.avnc/
  descargar APK version mas reciente, en este caso 3.3.1

## Uso

1. Conecta el Android por USB y autoriza la depuracion.
2. Ejecuta `nilext` desde una terminal del escritorio Kali.
3. En AVNC configura:
   - Host: `127.0.0.1`
   - Puerto: `5901`
   - Contraseña: vacía
4. Para pasar el mouse y teclado al escritorio Android, mueve el puntero por el borde derecho de la pantalla principal.
5. Para detener todos los procesos y retirar el tunel USB ejecuta `nilext stop`.

## Archivos de estado y registros

NILEXT guarda PID, estado y registros en `~/.local/state/nilext/`.

## Seguridad

x11vnc escucha únicamente en `127.0.0.1`; no expone el puerto VNC a la red local. La conexión desde Android utiliza ADB Reverse por USB.

## Nota

Este modo crea un escritorio XFCE separado. No es un monitor físico ni una extensión del mismo escritorio: las ventanas abiertas en el escritorio principal no se trasladan automáticamente al escritorio virtual.
