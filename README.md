# Dual Camera Recording Software

## PLEASE READ BELOW!!!!! AND THEN READ THE DIRECTIONS

We have two working GoPros and two working cables. Do NOT leave the GoPros plugged in because then they will DIE. Make sure that you get them unplugged before reaching 80% battery.

Second, record.py works perfectly and Shreya needs to just add in OpenCV now.

Third, the red cable is BROKEN, don't try using it. LOOK AT THE IMAGES IN `Labels` to know who's GOOD and who's BAD. AND PLEASE SETUP ACCORDING TO `SETUP.jpeg`!!!!! BLUE CABLE GOES TO CAM:B AND BLACK CABLE GOES TO CAM:A. AFTER U R DONE, CHARGE THEM TO LIKE 20 ISH PERCENT. BLACK CABLE IS THE ONLY ONE THE CAMERAS CAN CHARGE FROM.

Fourth, this is an extremely power-expensive thing, the cameras went to 1% battery after I did this. They were originally at like 23%.

FINALLY, to stop recording, click **q** on the keyboard or the x button. DO NOT DO CTRL+C!!!!!

## Directions

IP Addresses:
```
$ ip -br addr
lo               UNKNOWN        127.0.0.1/8 ::1/128 
enp0s31f6        UP             128.200.157.187/26 fe80::c247:eff:fe04:3e39/64 
docker0          DOWN           172.17.0.1/16 
enx2474f7566545  UP             172.26.137.52/24 fe80::8598:a16d:1706:415d/64 
enx04574770f9af  UP             172.27.119.52/24 fe80::ef27:3df8:c67a:fc68/64 
```

Check if they respond with:
```
$ curl http://172.26.137.51:8080/gopro/camera/info
$ curl http://172.27.119.51:8080/gopro/camera/info
```

Run the script:
```
python3 record.py
```

While that runs, run this in another terminal:
```
ls -lh camA.mp4 camB.mp4
```
The sizes should grow if it's actually running!

If the windows never appear, do this:
```
curl "http://172.26.137.51:8080/gopro/webcam/start?res=12&fov=0&port=8554&protocol=TS"
ffplay udp://172.26.137.52:8554
```
If `ffplay` shows video, the camera side is fine and the problem is in the OpenCV capture. If not, check the firewall (`$ sudo ufw status`) and the camera's USB Connection setting (GoPro Connect). Also remember to press q in a preview window to stop cleanly. Ctrl+C can leave the cameras stuck in webcam mode, in which case run the stop and exit curls or power-cycle them.

Remember that after you're done using the cameras, run the commands in `reset_cams.sh` to put them back to normal.