#!/usr/bin/env python3
"""Capture an X11 window (e.g. FlightGear) to PNG: capture_fg_window.py <window-id-hex> <w> <h> <out.png>.
Find the id with: xwininfo -root -tree | grep FlightGear"""
import ctypes, ctypes.util, sys
from PIL import Image
X = ctypes.cdll.LoadLibrary(ctypes.util.find_library("X11"))
X.XOpenDisplay.restype = ctypes.c_void_p
X.XGetImage.restype = ctypes.c_void_p
X.XGetImage.argtypes = [ctypes.c_void_p, ctypes.c_ulong, ctypes.c_int, ctypes.c_int, ctypes.c_uint, ctypes.c_uint, ctypes.c_ulong, ctypes.c_int]
class XImage(ctypes.Structure):
    _fields_ = [("width", ctypes.c_int), ("height", ctypes.c_int), ("xoffset", ctypes.c_int), ("format", ctypes.c_int),
                ("data", ctypes.POINTER(ctypes.c_ubyte)), ("byte_order", ctypes.c_int), ("bitmap_unit", ctypes.c_int),
                ("bitmap_bit_order", ctypes.c_int), ("bitmap_pad", ctypes.c_int), ("depth", ctypes.c_int),
                ("bytes_per_line", ctypes.c_int), ("bits_per_pixel", ctypes.c_int)]
d = X.XOpenDisplay(b":0")
win, w, h, out = int(sys.argv[1], 16), int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
p = X.XGetImage(d, win, 0, 0, w, h, 0xFFFFFFFF, 2)
if not p:
    sys.exit("XGetImage failed")
img = ctypes.cast(p, ctypes.POINTER(XImage)).contents
buf = ctypes.string_at(img.data, img.bytes_per_line * img.height)
Image.frombuffer("RGBX", (img.width, img.height), buf, "raw", "BGRX", img.bytes_per_line, 1).convert("RGB").save(out)
print("saved", out, img.width, img.height, img.bits_per_pixel)
