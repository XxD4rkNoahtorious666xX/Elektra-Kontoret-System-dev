import time
import queue
import threading
from concurrent.futures import Future
import websocket
from pythonosc.udp_client import SimpleUDPClient

def qlc_query(ws, command, ident=None):
    ws.send('|'.join(['QLC+API', command] + ([] if ident is None else [str(ident)])))
    deadline = time.monotonic() + 5
    while time.monotonic() < deadline:
        ws.settimeout(max(0.01, deadline-time.monotonic()))
        try:
            p = ws.recv().split('|')
        except websocket.WebSocketTimeoutException as exc:
            raise TimeoutError(f'Ingen respons på {command} (ID: {ident})') from exc
        if p[:2] == ['QLC+API', command]:
            if ident is None:
                return p[2:]
            if len(p) >= 4 and p[2] == str(ident):
                return p[3:]
    raise TimeoutError(command)

def qlc_pairs(values):
    if len(values)%2 and values[-1] == '': values = values[:-1]
    if len(values)%2: raise ValueError('Uventet liste fra QLC+')
    return dict(zip(values[::2], values[1::2]))

class QLCManager:
    def __init__(self, host, osc_port, web_port=9999, log=print):
        self.host, self.osc_port, self.web_port = host, osc_port, web_port
        self.log = log
        self.jobs = queue.Queue()
        self.ws = None
        self.widgets = None
        self.current = None
        self.saved = None
        self.latency_ms = None
        self.phase = "Starter"
        self.last_error = None
        self.thread = threading.Thread(target=self.run, name="QLC+ Manager", daemon=True)

    def start(self):
        self.thread.start()

    def submit(self, action, *args):
        future = Future()
        self.jobs.put((action, args, future))
        return future

    def disconnect(self):
        if self.ws is not None:
            try: self.ws.close()
            except Exception: pass
        self.ws = None
        self.widgets = None
        self.current = None
        self.latency_ms = None

    def connect(self):
        if self.ws is None:
            self.ws = websocket.create_connection(f"ws://{self.host}:{self.web_port}/qlcplusWS", timeout=3)
            self.log(f"QLC+: WebSocket tilkoblet {self.host}:{self.web_port}")
        return self.ws

    def capture(self, refresh=False):
        ws = self.connect()
        names = qlc_pairs(qlc_query(ws, 'getWidgetsList')) if refresh or self.widgets is None else None
        if names is not None:
            widgets = {}
            for ident, name in names.items():
                kind = qlc_query(ws, 'getWidgetType', ident)[0]
                if kind.lower() in ('button','slider','vcbutton','vcslider'):
                    widgets[ident] = dict(name=name, type=kind)
            self.widgets = widgets
        # Pipeline requests; responses contain widget IDs.
        started = time.monotonic()
        pending = set(self.widgets)
        values = {}
        for ident in pending:
            ws.send(f'QLC+API|getWidgetStatus|{ident}')
        deadline = time.monotonic() + 5
        while pending:
            remaining = deadline - time.monotonic()
            if remaining <= 0: raise TimeoutError('QLC+ status timeout')
            ws.settimeout(remaining)
            p = ws.recv().split('|')
            if len(p) >= 4 and p[:2] == ['QLC+API','getWidgetStatus'] and p[2] in pending:
                values[p[2]] = int(p[3]); pending.remove(p[2])
        self.latency_ms = (time.monotonic() - started) * 1000
        self.current = {i: dict(v, value=values[i]) for i,v in self.widgets.items()}
        return self.current

    def apply(self, target, current=None):
        current = self.capture() if current is None else current
        signature = lambda d: {i:(v['name'],v['type']) for i,v in d.items()}
        if signature(target) != signature(current): raise RuntimeError('QLC+ prosjekt endret')
        ws = self.connect()
        ordered = sorted(target, key=lambda i: 2 if 'slider' in target[i]['type'].lower() else int(target[i]['value'] != 0))
        for i in ordered:
            v = target[i]; desired = v['value']
            if 'button' in v['type'].lower():
                # Re-read because solo frames can change other buttons.
                actual = int(qlc_query(ws,'getWidgetStatus',i)[0])
                if actual == desired: continue
                if actual not in (0,255) or desired not in (0,255): continue
                ws.send(f'{i}|255'); time.sleep(.03)
                ws.send(f'{i}|0'); time.sleep(.04)
            elif current[i]['value'] != desired:
                ws.send(f'{i}|{desired}')
        time.sleep(.08)
        actual = self.capture()
        return [f"{v['name']}: ønsket {v['value']}, fikk {actual[i]['value']}" for i,v in target.items() if actual[i]['value'] != v['value']]

    def osc(self, name, value):
        if name:
            SimpleUDPClient(self.host,self.osc_port).send_message(name,value)
            self.log(f"QLC+: OSC sendt: {name} = {value}")

    def begin(self, scene):
        if self.saved is not None: raise RuntimeError('Tidligere snapshot er ikke gjenopprettet')
        self.phase = "Lagrer snapshot"
        self.saved = self.capture()
        self.log(f"QLC+: Snapshot lagret ({len(self.saved)} widgets)")
        self.phase = "Klargjør scene"
        zero = {i:dict(v,value=0) for i,v in self.saved.items()}
        try:
            errors = self.apply(zero,self.saved)
            if errors: raise RuntimeError('; '.join(errors))
            self.osc(scene,255)
            self.log(f'QLC+: Scene {scene} sendt')
        except Exception:
            self.disconnect()
            try: self.restore()
            except Exception as e: self.log(f'QLC+: rollback feilet: {e}')
            raise

    def restore(self):
        if self.saved is None: return
        self.phase = "Gjenoppretter"
        errors = self.apply(self.saved)
        if errors: raise RuntimeError('; '.join(errors))
        self.saved = None
        self.log('QLC+: Tilstand gjenopprettet')

    def run(self):
        next_poll = 0
        while True:
            try: action,args,future = self.jobs.get(timeout=max(0,min(.25,next_poll-time.monotonic())))
            except queue.Empty:
                if time.monotonic() >= next_poll:
                    try:
                        self.capture()
                        self.last_error = None
                        self.phase = "Scene aktiv" if self.saved is not None else "Overvåker"
                    except Exception as e:
                        msg = str(e)
                        if self.last_error != msg: self.log(f"QLC+: Tilkoblings-/statusfeil: {msg}")
                        self.last_error = msg
                        self.phase = "Kobler til igjen"
                        self.disconnect()
                    next_poll = time.monotonic()+.5 if self.ws else time.monotonic()+2
                continue
            if action == 'close':
                self.disconnect(); future.set_result(None); return
            try:
                self.phase = {"begin":"Klargjør scene", "restore":"Gjenoppretter", "osc":"Sender OSC"}.get(action, action)
                result = {'begin':self.begin,'restore':self.restore,'osc':self.osc}[action](*args)
                self.phase = "Scene aktiv" if self.saved is not None else "Overvåker"
                future.set_result(result)
            except Exception as e:
                self.phase = "Feil"
                self.last_error = str(e)
                self.log(f"QLC+: {action} feilet: {e}")
                self.disconnect(); future.set_exception(e)
            next_poll = time.monotonic()+.5
