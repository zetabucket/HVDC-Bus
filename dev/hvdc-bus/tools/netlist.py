"""Parts, values, MPNs and LCSC numbers for HVDC-Bus. Positions live in layout.py."""
import layout as L

LIB = "HVDCBus"

# Per-channel duty (from the RX-7 HV plan) and suggested fuse ratings.
CHANNELS = {
    "A": ("OBC in", "Volt Gen2 OBC 3.6 kW, ~9.4 A DC max", "10EV020.ZXPISO"),
    "B": ("DC-DC out", "Volt Gen2 DC-DC ~2.4 kW, ~8 A", "10EV020.ZXPISO"),
    "C": ("Compressor", "Denso ES34C, ~5 kW max, ~17 A at 300 V", "10EV030.ZXPISO"),
    "D": ("PTC heater", "Coolant PTC 5-7 kW, ~23 A at 300 V", "10EV040.ZXPISO"),
}


def components():
    c = []
    c.append(dict(ref="J1", value="HV+ IN", footprint=f"{LIB}:SAMZO_9118535TD5_M5",
                  mpn="SAMZO 9118535TD5", lcsc="C47121895", pins={str(i): "HV_P" for i in range(1, 5)}))
    c.append(dict(ref="J2", value="HV- IN", footprint=f"{LIB}:SAMZO_9118535TD5_M5",
                  mpn="SAMZO 9118535TD5", lcsc="C47121895", pins={str(i): "HV_N" for i in range(1, 5)}))
    for i, ch in enumerate(L.CH_NAMES):
        out = f"OUT_{ch}"
        name, duty, fuse = CHANNELS[ch]
        c.append(dict(ref=f"XT{2*i+1}", value=f"{ch} bus", footprint=f"{LIB}:STEIPU_ST-303_M4",
                      mpn="STEIPU ST-303-43H2", lcsc="C48687438", pins={str(k): "HV_P" for k in range(1, 5)}))
        c.append(dict(ref=f"XT{2*i+2}", value=f"{ch} out", footprint=f"{LIB}:STEIPU_ST-303_M4",
                      mpn="STEIPU ST-303-43H2", lcsc="C48687438", pins={str(k): out for k in range(1, 5)}))
        c.append(dict(ref=f"F{i+1}", value=fuse, footprint=f"{LIB}:ISO_Fuse_53",
                      mpn=f"Littelfuse {fuse} (hand-fit, M4 screws)", lcsc="", pins={}, fitted=False))
        c.append(dict(ref=f"J{2*i+3}", value=f"{ch}+ {name}", footprint=f"{LIB}:SAMZO_9118535TD5_M5",
                      mpn="SAMZO 9118535TD5", lcsc="C47121895", pins={str(k): out for k in range(1, 5)}))
        c.append(dict(ref=f"J{2*i+4}", value=f"{ch}- return", footprint=f"{LIB}:STEIPU_ST-303_M4",
                      mpn="STEIPU ST-303-43H2", lcsc="C48687438", pins={str(k): "HV_N" for k in range(1, 5)}))
    for i in range(len(L.HOLES)):
        c.append(dict(ref=f"H{i+1}", value="M4", footprint=f"{LIB}:MountingHole_M4_HV",
                      mpn="-", lcsc="", pins={}, fitted=False))
    return c
