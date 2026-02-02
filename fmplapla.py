#!/usr/bin/env python3
import requests
import websocket
websocket.enableTrace(False)
import json, sys, traceback
import threading
import subprocess

USER_AGENT = "Mozilla/5.0 (Linux; Android 6.0; Nexus 5 Build/MRA58N) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0.0.0 Mobile Safari/537.36"
PLAYER = ["mplayer", "-cache", "512", "-"]

class FMplapla:

    def __init__(self):
        # player process
        self.pipe = None

        # token, url in stream
        self.params = {}

    def wsmessage(self, ws, data):
        if not data: return

        if not self.pipe:
            self.pipe = subprocess.Popen(PLAYER, stdin=subprocess.PIPE)
        self.pipe.stdin.write(data)

    def wsopen(self, ws):
        def run(*args):
            ws.send(self.params['token'])
        threading.Thread(target=run).start()

    def wsclose(self, ws,close_status_code, close_msg):
        self.pipe = None

    def wserror(self, ws, error):
        ws.close()

    def play(self, station="kawasakifm"):
        res = requests.post(
            f"https://fmplapla.com/api/select_stream?station={station}&burst=5",
            headers={"Origin": "https://fmplapla.com"},
            data={"station": station, "burst": 5}
        )
        if not res.status_code in (200, ):
            return

        self.params.update(json.loads(res.text))
        assert(self.params.get('token'))
        assert(self.params.get('location'))

        headers = []
        headers.append("Sec-WebSocket-Extensions: permessage-deflate; client_max_window_bits")
        headers.append(f"Referer: https://fmplapla.com/{station}")
        headers.append(f"User-Agent: {USER_AGENT}")
        headers.append("Origin: https://fmplapla.com")

        try:
            ws = websocket.WebSocketApp(
                self.params['location'],
                header=headers,
                subprotocols=["listener.fmplapla.com",],
                on_open=self.wsopen,
                on_message=self.wsmessage,
                on_close=self.wsclose,
                on_error=self.wserror
            )
            ws.run_forever()
        except:
            ws.close()
            traceback.print_exc()

if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit(1)
    FMplapla().play(sys.argv[1])

