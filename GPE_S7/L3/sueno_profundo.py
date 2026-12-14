
# GPE S7 - Grupo 1
# Prueba de sueño profundo - L3

import machine
import network
import time
import ubinascii
from umqtt.simple import MQTTClient

NODO = "L3"
USUARIO = "fcampoverde"
TEMA = "uide/te/fcampoverde/raw/L3"

rtc = machine.RTC()

# Recuperar la secuencia del sueño anterior
try:
    seq = int(rtc.memory().decode())
except:
    seq = 0

print("=== L3 SUEÑO PROFUNDO ===")
print("Secuencia recuperada:", seq)

# Conectar Wi-Fi
wifi = network.WLAN(network.STA_IF)
wifi.active(True)
wifi.connect("Wokwi-GUEST", "")

while not wifi.isconnected():
    time.sleep_ms(200)

print("Wi-Fi conectado")

# Identificador MQTT
uid = ubinascii.hexlify(
    machine.unique_id()
).decode()

client_id = (
    "g1-" + uid + "-L3-sueno"
).encode()

mqtt = MQTTClient(
    client_id,
    "broker.emqx.io",
    port=1883
)

mqtt.connect()
print("MQTT conectado")

# Nueva lectura
seq += 1
rtc.memory(str(seq).encode())

mensaje = "L3;{};12.5;{}".format(
    seq,
    wifi.status("rssi")
)

mqtt.publish(
    TEMA.encode(),
    mensaje.encode(),
    qos=1
)

print("Enviado:", mensaje)
print("Secuencia guardada:", seq)

mqtt.disconnect()

# Dormir durante 30 segundos
print("Entrando en sueño profundo...")
time.sleep_ms(500)
machine.deepsleep(30000)
