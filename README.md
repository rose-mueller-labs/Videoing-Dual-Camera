I want to record videos and run OpenCV on two cameras at the same time on my Linux Ubuntu machine.

I have two GoPro 10 Blacks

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