#!/usr/bin/env python3
"""Gateway de laboratorio GPE S7 - Grupo 1 (L1, L2 y L3).
Entrada: broker.emqx.io, uide/te/+/raw/+
Salida: Mosquitto local, sitio/g1/<nodo>/telemetria
Solo pruebas con potencia simulada; no controla una lavadora real.
"""
import json
import time
from datetime import datetime, timezone
import paho.mqtt.client as mqtt

ENTRADA = 'broker.emqx.io'
INVENTARIO = {'L1': 'corellana', 'L2': 'jimenez', 'L3': 'fcampoverde'}
ultima_secuencia = {}

salida = mqtt.Client(client_id='gpe-s7-g1-salida')

def al_conectar(cliente, datos, flags, codigo):
    if codigo == 0:
        cliente.subscribe('uide/te/+/raw/+', qos=1)
        print('Gateway escuchando los tres nodos', flush=True)
    else:
        print('Error MQTT:', codigo, flush=True)

def al_recibir(cliente, datos, mensaje):
    try:
        partes = mensaje.topic.split('/')
        if len(partes) != 5 or partes[:2] != ['uide', 'te'] or partes[3] != 'raw':
            return
        usuario, nodo = partes[2], partes[4]
        if INVENTARIO.get(nodo) != usuario:
            print('RECHAZADO:', mensaje.topic, flush=True)
            return
        valores = mensaje.payload.decode().split(';')
        if len(valores) != 4 or valores[0] != nodo:
            print('Trama incorrecta:', mensaje.topic, flush=True)
            return
        secuencia = int(valores[1])
        potencia = float(valores[2])
        rssi = int(valores[3])
        if not (0 <= potencia <= 10000 and -120 <= rssi <= 0):
            raise ValueError('lecturas fuera de rango')
        if secuencia <= ultima_secuencia.get(nodo, -1):
            print('Aviso: secuencia reiniciada/repetida:', nodo, secuencia, flush=True)
        ultima_secuencia[nodo] = secuencia
        registro = {'nodo': nodo, 'usuario': usuario, 'seq': secuencia,
                    'potencia_w_simulada': potencia, 'rssi_dbm': rssi,
                    'fecha_utc': datetime.now(timezone.utc).isoformat()}
        tema_salida = 'sitio/g1/' + nodo + '/telemetria'
        payload = json.dumps(registro)
        salida.publish(tema_salida, payload, qos=1)
        print(tema_salida, payload, flush=True)
    except (ValueError, UnicodeError) as error:
        print('Dato rechazado:', error, flush=True)

def principal():
    print('GPE S7 - gateway de las lavadoras L1, L2, L3', flush=True)
    import getpass
    salida.username_pw_set("lavadoras", getpass.getpass("Clave MQTT: "))
    salida.connect('127.0.0.1', 1883, keepalive=60)
    salida.loop_start()
    entrada = mqtt.Client(client_id='gpe-s7-jimenez-gw-20261214')
    entrada.on_connect = al_conectar
    entrada.on_message = al_recibir
    entrada.connect(ENTRADA, 1883, keepalive=45)
    entrada.loop_forever()

if __name__ == '__main__':
    principal()
