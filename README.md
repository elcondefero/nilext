# nilext - tu Android como segundo monitor real (por cable USB)

Conecta el movil por USB y se convierte en un monitor extendido de tu PC
Linux, igual que si enchufaras una pantalla HDMI: mueves el raton al borde
derecho y el cursor entra en el movil. Ventanas arrastrables, clic, drag,
scroll y teclado, todo con las apps del propio escritorio.

## Como funciona
1. nilext crea un monitor virtual X11 con la resolucion exacta del movil
   (cvt + xrandr), situado a la derecha de tu pantalla principal.
2. x11vnc comparte SOLO esa region del escritorio.
3. adb reverse abre un tunel USB, sin WiFi.
4. En el movil, AVNC (cliente VNC nativo) lo muestra a pantalla completa.

## Instalacion (PC)
    sudo apt install -y x11vnc adb x11-xserver-utils
    sudo install -m755 nilext /usr/local/bin/nilext

## App del movil (una vez)
    AVNC (F-Droid o github.com/gujjwal41/AVNC)
    Perfil: Host 127.0.0.1 | Puerto 5900 | sin password

## Uso
    1. Cable USB + Depuracion USB activa y autorizada.
    2. PC:  nilext
    3. Movil: conecta el perfil AVNC, pantalla completa y rota horizontal.

## Controles
- Mover raton al borde derecho de tu pantalla: pasa al movil (como HDMI).
- 1 dedo: mover raton. Tap: click. Tap largo / arrastre: drag.
- 2 dedos: scroll. Teclado de AVNC: escribir.

## Requisitos
- Sesion X11 (no Wayland). GPU con al menos una salida 'disconnected'
  (casi todas las laptops y desktops la tienen).
- Ctrl+C en el PC restaura el escritorio y cierra el tunel.
