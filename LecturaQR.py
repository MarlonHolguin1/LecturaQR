# Importamos librerías para lecturas, solicitudes HTTP y descifrado AES
import cv2
from pyzbar.pyzbar import decode
import numpy as np
import requests
import time
from time import sleep
from Crypto.Cipher import AES
from Crypto.Util.Padding import unpad
import base64
import RPi.GPIO as GPIO
import lcdlibreria as LCD        

# Clave secreta para descifrar el contenido del QR
SECRET_KEY = b"7MGs2yRiEf^#nB6!"  # Clave de 16 caracteres (128 bits)

# Funcion para descifrar los datos del QR
def decrypt_qr_data(encrypted_data, secret_key):
    try:
        # Decodificar los datos de Base64
        encrypted_data_bytes = base64.b64decode(encrypted_data)

        # Configurar el descifrador AES
        cipher = AES.new(secret_key, AES.MODE_ECB)

        # Descifrar y eliminar relleno (padding)
        decrypted_data = unpad(cipher.decrypt(encrypted_data_bytes), AES.block_size)
        return decrypted_data.decode('utf-8')
    except Exception as e:
        print("Error al descifrar los datos:", e)
        return None

# Creamos la videocaptura
cap = cv2.VideoCapture(0)

# Variable para evitar solicitudes repetidas
last_scanned_qr = None

#Eliminación de advertencias
GPIO.setwarnings(False)

#Definición del GPIO de los LEDS
# Pines físicos 37 y 35
LEDV = 19
LEDR = 26

# Configurar pines como salida
GPIO.setmode(GPIO.BCM)
GPIO.setup(LEDV, GPIO.OUT)
GPIO.setup(LEDR, GPIO.OUT)


#Inicialización de la LCD
LCD.lcd_init()

# Mensaje inicial para confirmar funcionamiento
LCD.lcd_texto(" INICIANDO... ", LCD.LINE_1)
LCD.lcd_texto(" ESCANEE QR ", LCD.LINE_2)
time.sleep(2)
LCD.lcd_texto(" " * 16, LCD.LINE_1)
LCD.lcd_texto(" " * 16, LCD.LINE_2)

#Definicion del GPIO del MOTOR
in1 = 23
in2 = 24
en = 18

GPIO.setwarnings(False)
GPIO.setup(in1,GPIO.OUT)
GPIO.setup(in2,GPIO.OUT)
GPIO.setup(en,GPIO.OUT)
p=GPIO.PWM(en,1000)
p.start(0)


# Empezamos
while True:
    # Leemos los frames
    ret, frame = cap.read()
    if not ret or frame is None:
        LCD.lcd_texto(f"  NO SE PUEDE  ", LCD.LINE_1)
        LCD.lcd_texto(f" CAPTURAR EL QR ", LCD.LINE_2)
        print("⚠️ No se pudo capturar el fotograma.")
        time.sleep(2)
        LCD.lcd_texto(" " * 16, LCD.LINE_1)
        LCD.lcd_texto(" " * 16, LCD.LINE_2)
        continue

    # Leemos los códigos QR
    for codes in decode(frame):
        # Extraemos y decodificamos el contenido del QR
        encrypted_qr_data = codes.data.decode('utf-8')

        # Verificamos si ya se ha escaneado este QR
        if encrypted_qr_data != last_scanned_qr:
            last_scanned_qr = encrypted_qr_data  # Guardamos el QR escaneado para no procesarlo repetidamente

            # Intentamos descifrar el contenido del QR
            decrypted_qr_data = decrypt_qr_data(encrypted_qr_data, SECRET_KEY)

            if decrypted_qr_data:
                print(f"QR descifrado con exito: {decrypted_qr_data}")

                try:
                    # Realizamos la solicitud al endpoint para verificar el acceso
                    response = requests.get(decrypted_qr_data)

                    if response.status_code == 200:
                        # Si la respuesta es 200, mostramos los datos de la persona
                        person_data = response.json()
                        print(f"Bienvenido, {person_data['name']}")
                        LCD.lcd_texto(" " * 16, LCD.LINE_1)
                        LCD.lcd_texto(" " * 16, LCD.LINE_2)
                        LCD.lcd_init()
                        LCD.lcd_texto("   BIENVENIDO  ", LCD.LINE_1)
                        time.sleep(0.1)
                        LCD.lcd_texto(f"  {person_data['name']} ", LCD.LINE_2)
                        GPIO.output(LEDV, GPIO.HIGH)
                    
                        # Movimiento del motor: derecha 2s -> espera 5s -> izquierda 1s
                        p.ChangeDutyCycle(85)  # Velocidad alta

                        #Mover Hacia Arriba
                        GPIO.output(in1, GPIO.LOW)
                        GPIO.output(in2, GPIO.HIGH)
                        sleep(2)

                        #Espera de 5 segundos
                        GPIO.output(in1, GPIO.LOW)
                        GPIO.output(in2, GPIO.LOW)
                        time.sleep(5)

                        #Mover Hacia Abajo
                        GPIO.output(in1, GPIO.HIGH)
                        GPIO.output(in2, GPIO.LOW)
                        sleep(1)

                        # Detener el motor
                        GPIO.output(in1, GPIO.LOW)
                        GPIO.output(in2, GPIO.LOW)

                        # Limpiar pantalla después de mostrar
                        GPIO.output(LEDV, GPIO.LOW)
                        LCD.lcd_texto(" " * 16, LCD.LINE_1)
                        LCD.lcd_texto(" " * 16, LCD.LINE_2)
                        # Puedes mostrar más detalles de person_data si es necesario
                    elif response.status_code == 403:
                        LCD.lcd_texto(f"  ACCESO  ", LCD.LINE_1)
                        LCD.lcd_texto(f"  DENEGADO  ", LCD.LINE_2)
                        print("Acceso denegado. No tienes permiso para acceder.")
                        GPIO.output(LEDR, GPIO.HIGH)
                        time.sleep(2)
                        GPIO.output(LEDR, GPIO.LOW)
                        LCD.lcd_texto(" " * 16, LCD.LINE_1)
                        LCD.lcd_texto(" " * 16, LCD.LINE_2)
                    else:
                        print(f"Respuesta inesperada: {response.status_code}")
                        LCD.lcd_texto(f"  ACCESO  ", LCD.LINE_1)
                        LCD.lcd_texto(f"  DENEGADO  ", LCD.LINE_2)
                        GPIO.output(LEDR, GPIO.HIGH)
                        time.sleep(2)
                        GPIO.output(LEDR, GPIO.LOW)
                        LCD.lcd_texto(" " * 16, LCD.LINE_1)
                        LCD.lcd_texto(" " * 16, LCD.LINE_2)

                except requests.exceptions.RequestException as e:
                    print("Error al realizar la solicitud:", e)
                    LCD.lcd_texto(f"  ACCESO  ", LCD.LINE_1)
                    LCD.lcd_texto(f"  DENEGADO  ", LCD.LINE_2)
                    GPIO.output(LEDR, GPIO.HIGH)
                    time.sleep(2) 
                    GPIO.output(LEDR, GPIO.LOW)
                    LCD.lcd_texto(" " * 16, LCD.LINE_1)
                    LCD.lcd_texto(" " * 16, LCD.LINE_2)

            else:
                print("El QR no es válido o no se pudo descifrar.")
                LCD.lcd_texto(f"  ACCESO  ", LCD.LINE_1)
                LCD.lcd_texto(f"  DENEGADO  ", LCD.LINE_2)
                GPIO.output(LEDR, GPIO.HIGH)
                time.sleep(2) 
                GPIO.output(LEDR, GPIO.LOW)
                LCD.lcd_texto(" " * 16, LCD.LINE_1)
                LCD.lcd_texto(" " * 16, LCD.LINE_2)

            # Pausamos brevemente para evitar múltiples solicitudes en poco tiempo
            time.sleep(2)  # Pausa de 2 segundos (ajustable)


        # Extraemos coordenadas para dibujar el polígono del QR
        pts = np.array([codes.polygon], np.int32)
        pts = pts.reshape((-1, 1, 2))

        # Dibujamos el polígono en la pantalla
        cv2.polylines(frame, [pts], True, (255, 255, 0), 5)

    # Mostramos el frame en la ventana de OpenCV
    cv2.imshow("LECTOR DE QR", frame)

    # Leemos el teclado para salir
    t = cv2.waitKey(5)
    if t == 27:  # Tecla ESC para salir
        break

# Liberamos recursos
cv2.destroyAllWindows()
cap.release()
LCD.GPIO.cleanup()