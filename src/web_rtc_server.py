import argparse
import asyncio
import json
import os
from aiohttp import web
from aiortc import RTCPeerConnection, RTCSessionDescription
from aiortc.contrib.media import MediaPlayer

# --- CONFIGURATION ---
MY_IP = "192.168.29.148"
RTP_PORT = 8088 

# FIX 1: Bind SDP explicitly to your LAN IP
SDP_CONTENT = f"""v=0
o=- 0 0 IN IP4 {MY_IP}
s=Desktop
c=IN IP4 {MY_IP}
t=0 0
m=video {RTP_PORT} RTP/AVP 96
a=rtpmap:96 H264/90000
a=fmtp:96 packetization-mode=1
"""

SDP_FILENAME = "lan_stream.sdp"
with open(SDP_FILENAME, "w") as f:
    f.write(SDP_CONTENT)

async def offer(request):
    params = await request.json()
    offer = RTCSessionDescription(sdp=params["sdp"], type=params["type"])

    pc = RTCPeerConnection()
    
    # We increase probesize slightly to ensure it catches the stream over WiFi
    options = {
        "protocol_whitelist": "file,rtp,udp",
        "probesize": "200000", 
    }

    try:
        player = MediaPlayer(SDP_FILENAME, format="sdp", options=options)
        pc.addTrack(player.video)
    except Exception as e:
        print(f"ERROR: {e}")
        return web.Response(status=500, text=str(e))

    await pc.setRemoteDescription(offer)
    answer = await pc.createAnswer()
    await pc.setLocalDescription(answer)

    return web.Response(
        content_type="application/json",
        text=json.dumps({"sdp": pc.localDescription.sdp, "type": pc.localDescription.type}),
    )

async def index(request):
    html_content = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>LAN WebRTC Stream</title>
        <style>
            body {{ background: #1a1a1a; color: #fff; font-family: sans-serif; text-align: center; }}
            video {{ width: 90%; max-width: 1000px; border: 1px solid #444; margin-top: 20px; }}
            button {{ padding: 12px 24px; font-size: 16px; cursor: pointer; background: #28a745; color: white; border: none; }}
        </style>
    </head>
    <body>
        <h2>Stream on {MY_IP}</h2>
        <video id="video" autoplay playsinline controls></video>
        <br>
        <button onclick="start()">Connect</button>
        <script>
            async function start() {{
                const pc = new RTCPeerConnection();
                pc.addTransceiver('video', {{direction: 'recvonly'}});
                
                pc.ontrack = (evt) => {{
                    document.getElementById('video').srcObject = evt.streams[0];
                }};

                const offer = await pc.createOffer();
                await pc.setLocalDescription(offer);

                const response = await fetch('/offer', {{
                    method: 'POST',
                    headers: {{'Content-Type': 'application/json'}},
                    body: JSON.stringify({{
                        sdp: pc.localDescription.sdp,
                        type: pc.localDescription.type
                    }})
                }});

                const answer = await response.json();
                await pc.setRemoteDescription(answer);
            }}
        </script>
    </body>
    </html>
    """
    return web.Response(content_type="text/html", text=html_content)

if __name__ == "__main__":
    app = web.Application()
    app.router.add_get("/", index)
    app.router.add_post("/offer", offer)
    print(f"1. Start FFmpeg: ffmpeg ... rtp://{MY_IP}:{RTP_PORT}")
    print(f"2. Access on other devices: http://{MY_IP}:8000")
    
    # FIX 2: Listen on 0.0.0.0 to accept connections from outside localhost
    web.run_app(app, host='0.0.0.0', port=8000)