# oit
sudo docker-compose up -d --build
tail -f ~/projetiot/zigbee/logs.zigbee 
mosquitto_sub -h 127.0.0.1 -p 1883 -t "zigbee/#" -v
