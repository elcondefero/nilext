# nilext - tu Android como monitor extendido de tu PC

Conecta el movil por USB (adb) y usalo como pantalla extra de tu PC Linux:
ve cualquier ventana del PC en el movil en tiempo real (MJPEG por adb
reverse, sin WiFi) y controla esa ventana tocando la pantalla del movil.

## Instalacion (Kali/Debian)
    sudo apt install -y adb xdotool wmctrl
    sudo pip3 install --break-system-packages -r requirements.txt
    sudo install -m755 nilext.py /usr/local/bin/nilext

## Uso
    nilext --list          lista ventanas
    nilext "Firefox"       manda esa ventana al movil

Activa Depuracion USB en el movil y acepta el permiso al conectarlo.
En el movil: toca PANTALLA COMPLETA y rota a horizontal.

## Limitaciones v1.0
- Solo video + clics (teclado y scroll en camino).
- Requiere X11 (no Wayland).
