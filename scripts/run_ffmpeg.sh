# run the code in same path as web_rtc_server as the SDP file needs to be generated in the location wer_rtcserver is running

ffmpeg -f gdigrab -i desktop -vcodec libx264 -preset veryfast -tune zerolatency -f rtp -pkt_size 1200 rtp://192.168.29.148:8088