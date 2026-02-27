import os
import time
from datetime import datetime
import paho.mqtt.client as mqtt
from dotenv import load_dotenv
from sense_hat import SenseHat

# Load environment variables from the .env file -------------------------------------
load_dotenv()

# Environmental configuration -------------------------------------------------------
LOCAL_MQTT_HOST = os.getenv("LOCAL_MQTT_HOST")
LOCAL_MQTT_PORT = int(os.getenv("LOCAL_MQTT_PORT"))

SONOFF_TOPIC_TEMP = os.getenv("SONOFF_TOPIC_TEMP")
SONOFF_TOPIC_HUMIDITY = os.getenv("SONOFF_TOPIC_HUMIDITY")
SONOFF_TOPIC_PRESSURE = os.getenv("SONOFF_TOPIC_PRESSURE")

TEMP_THRESHOLD = float(os.getenv("TEMP_THRESHOLD", 30.0))
HUMIDITY_THRESHOLD = float(os.getenv("HUMIDITY_THRESHOLD", 60.0))
PRESSURE_THRESHOLD = float(os.getenv("PRESSURE_THRESHOLD", 1020.0))

# Setup MQTT Client -----------------------------------------------------------------
mqtt_client = mqtt.Client(client_id="PiLocalControlNode")

# Setup Sense HAT --------------------------------------------------------------------
sense = SenseHat()

def main():
    # Connect to the local broker (e.g., Mosquitto running on the Pi)
    mqtt_client.connect(LOCAL_MQTT_HOST, LOCAL_MQTT_PORT) 
    mqtt_client.loop_start() # Start the background thread for MQTT network traffic
    
    print("Local control node started. Monitoring sensors...")
    
    try:
        while True:
            # 1. Read Sensors (Sense HAT)
            # Temperature can vary depending on which sensor is used; average the two readings.
            temp_from_humidity = sense.get_temperature_from_humidity()
            temp_from_pressure = sense.get_temperature_from_pressure()
            current_temp = (temp_from_humidity + temp_from_pressure) / 2.0

            current_press = sense.get_pressure()
            current_hum = sense.get_humidity()
            now = datetime.now().strftime("%H:%M:%S")
            
            print(f"[{now}] Readings - T: {current_temp}C, H: {current_hum}%, P: {current_press}hPa")

            # 2. Local Sonoff Threshold Logic
            # Temperature Control
            if current_temp > TEMP_THRESHOLD:
                mqtt_client.publish(SONOFF_TOPIC_TEMP, "1")
                print(f"  -> Temp > {TEMP_THRESHOLD}. Sonoff 1 ON.")
            else:
                mqtt_client.publish(SONOFF_TOPIC_TEMP, "0")
                
            # Humidity Control
            if current_hum > HUMIDITY_THRESHOLD:
                mqtt_client.publish(SONOFF_TOPIC_HUMIDITY, "1")
                print(f"  -> Humidity > {HUMIDITY_THRESHOLD}. Sonoff 2 ON.")
            else:
                mqtt_client.publish(SONOFF_TOPIC_HUMIDITY, "0")
                
            # Pressure Control
            if current_press > PRESSURE_THRESHOLD:
                mqtt_client.publish(SONOFF_TOPIC_PRESSURE, "1")
                print(f"  -> Pressure > {PRESSURE_THRESHOLD}. Sonoff 3 ON.")
            else:
                mqtt_client.publish(SONOFF_TOPIC_PRESSURE, "0")
                
            print("-" * 40)
            
            # Wait 10 seconds before the next read
            time.sleep(10)
            
    except KeyboardInterrupt:
        print("\nShutting down local control node...")
        mqtt_client.loop_stop()
        mqtt_client.disconnect()

if __name__ == "__main__":
    main()