"""Independent decoder for FlightGear's FGNetFDM packet (protocol version 24).

JSBSim's ``type="FLIGHTGEAR"`` output sends one packet per output step in network
byte order. Layout follows FlightGear's ``net_fdm.hxx`` (FG_NET_FDM_VERSION 24,
FG_MAX_ENGINES 4, FG_MAX_WHEELS 3, FG_MAX_TANKS 4). This module is used to verify
the display stream (experiment E, L3); FlightGear itself is never read back.
"""

from __future__ import annotations

import socket
import struct
import threading
import time
from dataclasses import dataclass, field

FG_NET_FDM_VERSION = 24
_E, _W, _T = 4, 3, 4

# (name, struct code, count)
_LAYOUT = [
    ("version", "I", 1), ("padding", "I", 1),
    ("longitude", "d", 1), ("latitude", "d", 1), ("altitude", "d", 1),
    ("agl", "f", 1), ("phi", "f", 1), ("theta", "f", 1), ("psi", "f", 1),
    ("alpha", "f", 1), ("beta", "f", 1),
    ("phidot", "f", 1), ("thetadot", "f", 1), ("psidot", "f", 1),
    ("vcas", "f", 1), ("climb_rate", "f", 1),
    ("v_north", "f", 1), ("v_east", "f", 1), ("v_down", "f", 1),
    ("v_body_u", "f", 1), ("v_body_v", "f", 1), ("v_body_w", "f", 1),
    ("A_X_pilot", "f", 1), ("A_Y_pilot", "f", 1), ("A_Z_pilot", "f", 1),
    ("stall_warning", "f", 1), ("slip_deg", "f", 1),
    ("num_engines", "I", 1), ("eng_state", "I", _E),
    ("rpm", "f", _E), ("fuel_flow", "f", _E), ("fuel_px", "f", _E), ("egt", "f", _E),
    ("cht", "f", _E), ("mp_osi", "f", _E), ("tit", "f", _E), ("oil_temp", "f", _E),
    ("oil_px", "f", _E),
    ("num_tanks", "I", 1), ("fuel_quantity", "f", _T),
    ("num_wheels", "I", 1), ("wow", "I", _W), ("gear_pos", "f", _W),
    ("gear_steer", "f", _W), ("gear_compression", "f", _W),
    ("cur_time", "I", 1), ("warp", "i", 1), ("visibility", "f", 1),
    ("elevator", "f", 1), ("elevator_trim_tab", "f", 1), ("left_flap", "f", 1),
    ("right_flap", "f", 1), ("left_aileron", "f", 1), ("right_aileron", "f", 1),
    ("rudder", "f", 1), ("nose_wheel", "f", 1), ("speedbrake", "f", 1), ("spoilers", "f", 1),
]
_FMT = "!" + "".join(f"{n}{c}" if n > 1 else c for _, c, n in _LAYOUT)
PACKET_SIZE = struct.calcsize(_FMT)  # 408 bytes


def decode(data: bytes) -> dict:
    """Decode one packet. Angles are radians, altitude metres, as FlightGear expects."""
    if len(data) != PACKET_SIZE:
        raise ValueError(f"FGNetFDM packet must be {PACKET_SIZE} bytes, got {len(data)}")
    vals = struct.unpack(_FMT, data)
    out, i = {}, 0
    for name, _, n in _LAYOUT:
        out[name] = vals[i] if n == 1 else list(vals[i:i + n])
        i += n
    if out["version"] != FG_NET_FDM_VERSION:
        raise ValueError(f"unsupported FGNetFDM version {out['version']}")
    return out


@dataclass
class Receiver:
    """Background UDP listener that records decoded packets with arrival times."""
    host: str = "127.0.0.1"
    port: int = 0
    packets: list[tuple[float, dict]] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)

    def __post_init__(self):
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 8 << 20)  # survive bursts
        self.sock.bind((self.host, self.port))
        self.port = self.sock.getsockname()[1]
        self.sock.settimeout(0.2)
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)

    def _run(self):
        while not self._stop.is_set():
            try:
                data, _ = self.sock.recvfrom(4096)
            except socket.timeout:
                continue
            try:
                self.packets.append((time.perf_counter(), decode(data)))
            except ValueError as e:
                self.errors.append(str(e))

    def __enter__(self):
        self._thread.start()
        return self

    def __exit__(self, *exc):
        time.sleep(0.3)  # let the last datagrams arrive
        self._stop.set()
        self._thread.join()
        self.sock.close()


def output_directive_xml(host: str, port: int, rate_hz: float) -> str:
    """JSBSim output directive for the FGNetFDM UDP stream."""
    return ('<?xml version="1.0"?>\n'
            f'<output name="{host}" type="FLIGHTGEAR" port="{int(port)}" protocol="UDP" '
            f'rate="{rate_hz:g}"/>\n')
