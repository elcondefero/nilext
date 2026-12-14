# nilext - tu Android como monitor extendido de tu PC

Ve cualquier ventana de tu PC Linux en el movil en tiempo real (MJPEG por
adb reverse, sin WiFi) y controla esa ventana tocando la pantalla del movil.

## Instalacion (Kali/Debian)

    sudo apt install -y adb xdotool wmctrl
    sudo pip3 install --break-system-packages -r requirements.txt
    sudo install -m755 nilext.py /usr/local/bin/nilext

## Uso

    nilext --list
    nilext "Firefox"

Activa Depuracion USB en el movil y acepta el permiso al conectarlo.
En el movil toca PANTALLA COMPLETA y rota a horizontal.

## Limitaciones v1.0

- Solo video y clics (teclado y scroll pendientes).
- Requiere X11 (no Wayland).
