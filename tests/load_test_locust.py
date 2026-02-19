import json
import base64
import time
from locust import HttpUser, task, between, events
from websocket import create_connection

class HospitalCallAssistantUser(HttpUser):
    wait_time = between(1, 5)
    host = "http://localhost:8000"

    @task(3)
    def test_voice_webhook(self):
        """Simulate initial call webhook."""
        payload = {
            "CallSid": f"CA{time.time()}",
            "From": "+1234567890",
            "To": "+0987654321",
            "Direction": "inbound"
        }
        with self.client.post("/twilio/voice", data=payload, catch_responses=True) as response:
            if response.status_code == 200 and "<Stream" in response.text:
                response.success()
            else:
                response.failure(f"Invalid TwiML response: {response.status_code}")

    @task(1)
    def test_media_stream(self):
        """Simulate a WebSocket media stream session."""
        call_sid = f"CA_WS_{time.time()}"
        ws_url = f"ws://localhost:8000/twilio/stream"
        
        start_time = time.time()
        try:
            ws = create_connection(ws_url)
            
            # 1. Send start event
            ws.send(json.dumps({
                "event": "start",
                "start": {
                    "callSid": call_sid,
                    "streamSid": f"MX{call_sid}"
                }
            }))
            
            # 2. Simulate sending audio chunks for 10 seconds
            for _ in range(10):
                # Mock mulaw payload
                ws.send(json.dumps({
                    "event": "media",
                    "media": {
                        "payload": base64.b64encode(b"\x7f" * 160).decode()
                    }
                }))
                time.sleep(0.1) # 100ms chunks
                
            ws.close()
            events.request.fire(
                request_type="WebSocket",
                name="/twilio/stream",
                response_time=(time.time() - start_time) * 1000,
                response_length=0,
                exception=None,
            )
        except Exception as e:
            events.request.fire(
                request_type="WebSocket",
                name="/twilio/stream",
                response_time=(time.time() - start_time) * 1000,
                response_length=0,
                exception=e,
            )

    @task(1)
    def test_health_check(self):
        """Monitor health endpoint during load."""
        self.client.get("/health")

@events.init_command_line_stats.add_listener
def on_locust_init(web_ui_host, web_ui_port, **kwargs):
    print(f"Locust Load Test Initialized. Access UI at http://{web_ui_host}:{web_ui_port}")
