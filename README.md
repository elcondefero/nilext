# NILEXT v2.2

Android como monitor logico extendido de Linux mediante USB.

## Caracteristicas

- Extension del framebuffer X11.
- Monitor logico adicional mediante RandR.
- Cursor continuo entre regiones del escritorio.
- Transmision VNC de la region adicional.
- Conexion USB mediante ADB Reverse.
- Control remoto mediante AVNC.
- Clic, arrastre, scroll y teclado mediante VNC.
- Restauracion del escritorio al salir.

## Arquitectura

1. ADB detecta el dispositivo Android.
2. Se obtiene la resolucion del telefono.
3. X11 amplia su framebuffer.
4. RandR registra un segundo monitor logico.
5. x11vnc comparte exclusivamente la region adicional.
6. ADB Reverse transporta VNC por USB.
7. AVNC recibe la pantalla y envia las acciones.

## Instalacion en Kali Linux

    sudo apt update
    sudo apt install -y git adb x11vnc x11-xserver-utils
    sudo install -m755 nilext /usr/local/bin/nilext

## Requisitos

- Linux con sesion X11.
- Controlador X11 que permita ampliar el framebuffer.
- Android con depuracion USB.
- Cable USB con transferencia de datos.
- ADB autorizado.
- AVNC instalado en Android.

## Configuracion de AVNC

Host: 127.0.0.1
Puerto: 5900
Password: vacia

## Uso

1. Conectar Android por USB.
2. Activar depuracion USB.
3. Autorizar el ordenador.
4. Ejecutar nilext en Linux.
5. Conectar desde AVNC.

## Distribucion de pantallas

La pantalla adicional se coloca a la derecha de la principal.

La region adicional empieza en la coordenada X correspondiente
al ancho original del framebuffer.

## Seguridad

VNC se limita a localhost y el transporte se realiza por USB.
No se habilita acceso VNC directo desde la red.

## Limitaciones

NILEXT utiliza un monitor logico sobre el framebuffer X11.
No crea una salida HDMI fisica ni garantiza compatibilidad con
todos los controladores o gestores de ventanas.

El comportamiento de ventanas y cursor depende del entorno X11.
