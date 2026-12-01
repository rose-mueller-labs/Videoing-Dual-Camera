#!/bin/bash

curl "http://172.27.119.51:8080/gopro/webcam/stop"
curl "http://172.27.119.51:8080/gopro/webcam/exit"
curl "http://172.26.137.51:8080/gopro/webcam/stop"
curl "http://172.26.137.51:8080/gopro/webcam/exit"