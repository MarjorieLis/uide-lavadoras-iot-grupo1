
import network
import time
import machine
import ubinascii
import urandom

from machine import ADC, Pin
from umqtt.simple import MQTTClient

# IDENTIFICACION

USUARIO = "fcampoverde"
NODO = "L3"

uid = ubinascii.hexlify(machine.unique_id()).decode()
CLIENT_ID = ("g1-" + uid + "-" + NODO).encode()

# Se utiliza para la prueba de identidad duplicada
# Dejar en None durante el funcionamiento normal
ID_FORZADO = None

# CONEXIONES
WIFI_SSID = "Wokwi-GUEST"
BROKER = "broker.emqx.io"
PUERTO = 1883

TEMA = "uide/te/{}/raw/{}".format(USUARIO, NODO)

# COMPONENTES DE WOKWI
sensor = ADC(Pin(34))
sensor.atten(ADC.ATTN_11DB)

boton = Pin(4, Pin.IN, Pin.PULL_UP)
led = Pin(2, Pin.OUT)
led.off()

# VARIABLES
seq = 0
cliente = None


# Prueba de reconexion GPE S7
fallos_pendientes = 4
USAR_ALEATORIEDAD = True



def conectar_wifi():
    wifi = network.WLAN(network.STA_IF)
    wifi.active(True)

    if not wifi.isconnected():
        wifi.connect(WIFI_SSID, "")

    for _ in range(100):
        if wifi.isconnected():
            print("Wi-Fi conectado")
            print("IP:", wifi.ifconfig()[0])
            return wifi
        time.sleep_ms(200)

    raise OSError("No se pudo conectar al Wi-Fi")


def conectar_mqtt():
    identificador = CLIENT_ID

    if ID_FORZADO is not None:
        identificador = ID_FORZADO.encode()

    mqtt = MQTTClient(
        identificador,
        BROKER,
        port=PUERTO,
        keepalive=30
    )

    global fallos_pendientes

    print("Intento MQTT en", time.ticks_ms(), "ms")

    if fallos_pendientes > 0:
        fallos_pendientes -= 1
        print("Fallo simulado. Restantes:", fallos_pendientes)
        raise OSError("Fallo de conexion simulado")


    mqtt.connect()

    print("MQTT conectado")
    print("Usuario:", USUARIO)
    print("Nodo:", NODO)
    print("Client ID:", identificador)
    print("Tema:", TEMA)

    return mqtt


def obtener_rssi(wifi):
    try:
        return wifi.status("rssi")
    except Exception:
        return -99


def publicar_lectura(mqtt, wifi):
    global seq

    lectura = sensor.read()

    # Escala simulada de 0 a 30 W
    potencia = round(lectura * 30 / 4095, 2)
    rssi = obtener_rssi(wifi)

    siguiente_seq = seq + 1

    # Formato que espera el gateway de la S6
    trama = "{};{};{};{}".format(
        NODO,
        siguiente_seq,
        potencia,
        rssi
    )

    mqtt.publish(
        TEMA.encode(),
        trama.encode(),
        qos=1
    )

    seq = siguiente_seq

    print("Enviado:", trama)


def ejecutar():
    global cliente

    wifi = conectar_wifi()
    cliente = conectar_mqtt()

    ultima_lectura = time.ticks_ms() - 10000

    while True:
        ahora = time.ticks_ms()

        # LED de prueba con el pulsador
        led.value(0 if boton.value() else 1)

        if time.ticks_diff(ahora, ultima_lectura) >= 10000:
            publicar_lectura(cliente, wifi)
            ultima_lectura = ahora

        time.sleep_ms(100)


# Reconexiones con retroceso exponencial y jitter
intento = 0

print("GPE S7 - Lavadora L2 - Marjorie")

while True:
    try:
        ejecutar()

    except (OSError, ValueError) as error:
        print("Conexion interrumpida:", error)

        if cliente is not None:
            try:
                cliente.disconnect()
            except Exception:
                pass

        intento += 1

        # Tope de 32 segundos
        limite = min(2 ** min(intento - 1, 5), 32)

        # Espera aleatoria entre 0 y el limite

        if USAR_ALEATORIEDAD:
            espera_ms = urandom.getrandbits(16) % (
                limite * 1000 + 1
            )
        else:
            espera_ms = limite * 1000

        

        print("Intento:", intento)
        print("Reconexion en", espera_ms, "ms")

        time.sleep_ms(espera_ms)

        try:
            network.WLAN(network.STA_IF).disconnect()
        except Exception:
            pass
