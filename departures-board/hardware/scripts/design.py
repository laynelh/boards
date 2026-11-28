"""Main-board design: every part, its footprint, placement and pin-to-net map.

This is the single source for both the schematic (gen_schematic.py) and the PCB (gen_pcb.py), so the two
cannot drift. Fixed positions (LEDs, buttons, U5, J1, U1, J2) come from out/board.json; passives are placed
next to the part they serve. Coordinates: mm, origin top-left of the board, +y down (KiCad).

Pins are mapped by symbol pin *number*, or by pin *name* when the key is prefixed with '@'.
"""
import json, os

HERE = os.path.dirname(os.path.abspath(__file__))
BOARD = json.load(open(os.path.join(HERE, "..", "..", "out", "board.json")))
FIX = {p["ref"]: p for p in BOARD["main"]["parts_front"]}
BACK = {p["ref"]: p for p in BOARD["main"]["back_side"]}
LOCAL = "departures"            # project-local symbol + footprint library nickname

# ------------------------------------------------------------------ part catalogue
# key -> (symbol lib_id, footprint, value, manufacturer, MPN, LCSC, description)
CAT = {
    "ESP32":  ("RF_Module:ESP32-S3-WROOM-1", "RF_Module:ESP32-S3-WROOM-1", "ESP32-S3-WROOM-1-N8R2", "Espressif", "ESP32-S3-WROOM-1-N8R2", "C2913204", "Wi-Fi/BLE module 8MB flash 2MB PSRAM"),
    "LDO":    ("Regulator_Linear:AMS1117-3.3", "Package_TO_SOT_SMD:SOT-223-3_TabPin2", "AMS1117-3.3", "AMS", "AMS1117-3.3", "C6186", "3.3V 1A LDO"),
    "AMP":    ("Audio:MAX98357A", "Package_DFN_QFN:TQFN-16-1EP_3x3mm_P0.5mm_EP1.23x1.23mm", "MAX98357AETE+T", "Analog Devices", "MAX98357AETE+T", "C910544", "I2S class-D amp"),
    "ESD":    ("Power_Protection:USBLC6-2SC6", "Package_TO_SOT_SMD:SOT-23-6", "USBLC6-2SC6", "ST", "USBLC6-2SC6", "C7519", "USB ESD"),
    "ALS":    ("Device:Q_Photo_NPN", f"{LOCAL}:Everlight_ALS-PT19", "ALS-PT19-315C/L177/TR8", "Everlight", "ALS-PT19-315C/L177/TR8", "C146233", "ambient light sensor"),
    "USBC":   ("Connector:USB_C_Receptacle_USB2.0_16P", "Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12", "TYPE-C-31-M-12", "Korean Hroparts", "TYPE-C-31-M-12", "C165948", "USB-C receptacle 16P"),
    "FPC":    ("Connector_Generic_MountingPin:Conn_01x24_MountingPin", "Connector_FFC-FPC:Hirose_FH12-24S-0.5SH_1x24-1MP_P0.50mm_Horizontal", "FPC-05F-24PH20", "XUNPU", "FPC-05F-24PH20", "C2856805", "24P 0.5mm FPC, flip lock, bottom contact"),
    "NMOS":   ("Device:Q_NMOS_GSD", "Package_TO_SOT_SMD:SOT-323_SC-70", "SI1308EDL", "Vishay", "SI1308EDL-T1-GE3", "C469327", "boost MOSFET"),
    "SCHOT":  ("Device:D_Schottky", "Diode_SMD:D_SOD-123", "MBR0530", "LRC", "LMBR0530T1G", "C18863", "30V 0.5A Schottky"),
    "IND":    ("Device:L", "Inductor_SMD:L_Taiyo-Yuden_NR-40xx", "10uH", "Taiyo Yuden", "NR4018T100M", "C83464", "boost inductor 10uH 4x4x1.8 (CONFIRM vs datasheet p.40)"),
    "LED":    ("LED:WS2812B-2020", "LED_SMD:LED_WS2812B-2020_PLCC4_2.0x2.0mm", "XL-2020RGBC-WS2812B", "XINGLIGHT", "XL-2020RGBC-WS2812B", "C5349955", "addressable RGB 2x2mm"),
    "SW":     ("Switch:SW_Push", f"{LOCAL}:SW_Tactile_12x12mm_SMD", "TS-1103S-B-H", "XKB", "TS-1103S-B-H", "C561254", "12x12 tactile, round cap"),
    "SPK":    ("Device:Speaker", f"{LOCAL}:SpeakerPads_Back", "8R 1W 20mm", "INGHAi", "GSPK2004PN-8R1W-L100", "C530544", "speaker, hand-soldered on back"),
    "TP":     ("Connector_Generic:Conn_01x02", f"{LOCAL}:TestPads_2x_Back", "TP", "", "", "", "bare pads on back"),
    "R_SENSE":("Device:R", "Resistor_SMD:R_0603_1608Metric", "0.47R 1%", "Yageo", "RL0603FR-070R47L", "C164990", "boost current sense"),
    "R5K1":   ("Device:R", "Resistor_SMD:R_0402_1005Metric", "5.1k", "UNI-ROYAL", "0402WGF5101TCE", "C25905", ""),
    "R10K":   ("Device:R", "Resistor_SMD:R_0402_1005Metric", "10k", "UNI-ROYAL", "0402WGF1002TCE", "C25744", ""),
    "R1K":    ("Device:R", "Resistor_SMD:R_0402_1005Metric", "1k", "UNI-ROYAL", "0402WGF1001TCE", "C11702", ""),
    "R33":    ("Device:R", "Resistor_SMD:R_0402_1005Metric", "33R", "UNI-ROYAL", "0402WGF330JTCE", "C25105", ""),
    "C22U":   ("Device:C", "Capacitor_SMD:C_0805_2012Metric", "22uF 10V", "Samsung", "CL21A226MPQNNNE", "C45783", ""),
    "C10U":   ("Device:C", "Capacitor_SMD:C_0603_1608Metric", "10uF 10V", "Samsung", "CL10A106MP8NNNC", "C19702", ""),
    "C100N":  ("Device:C", "Capacitor_SMD:C_0402_1005Metric", "100nF", "Samsung", "CL05B104KO5NNNC", "C1525", ""),
    "C1U50":  ("Device:C", "Capacitor_SMD:C_0603_1608Metric", "1uF 50V", "Samsung", "CL10A105KB8NNNC", "C15849", ""),
    "C1U":    ("Device:C", "Capacitor_SMD:C_0402_1005Metric", "1uF", "Samsung", "CL05A105KA5NQNC", "C52923", ""),
    "CPUMP":  ("Device:C", "Capacitor_SMD:C_0805_2012Metric", "4.7uF 50V", "Murata", "GRM21BR61H475KE51L", "C77102", "charge pump (CONFIRM vs datasheet p.40)"),
}

PARTS = []          # dict(ref, cat, x, y, rot, side, pins{pin:net}, block)
_count = {}
_block = ["Power"]


def block(name):
    _block[0] = name


def part(ref, cat, x, y, rot=0, pins=None, side="F", dnp=False, in_bom=True, in_pos=True):
    PARTS.append(dict(ref=ref, cat=cat, x=x, y=y, rot=rot, side=side, pins=pins or {},
                      dnp=dnp, in_bom=in_bom, in_pos=in_pos, block=_block[0]))
    return ref


def nextref(prefix):
    _count[prefix] = _count.get(prefix, 0) + 1
    return f"{prefix}{_count[prefix]}"


def R(cat, a, b, x, y, rot=0):
    return part(nextref("R"), cat, x, y, rot, {"1": a, "2": b})


def C(cat, a, b, x, y, rot=0):
    return part(nextref("C"), cat, x, y, rot, {"1": a, "2": b})


def D(k, a, x, y, rot=0, ref=None):
    return part(ref or nextref("D"), "SCHOT", x, y, rot, {"1": k, "2": a})


def fx(ref):
    return FIX[ref]["x"], FIX[ref]["y"]


# ------------------------------------------------------------------ power
block("Power")
GND, V5, V3, VLED = "GND", "+5V", "+3V3", "VLED"

jx, jy = fx("J1")
part("J1", "USBC", jx, jy, 0, {"@VBUS": V5, "@CC1": "CC1", "@CC2": "CC2", "@D+": "USB_DP", "@D-": "USB_DN",
                                "@SBU1": None, "@SBU2": None, "@GND": GND, "@SHIELD": GND})
R("R5K1", "CC1", GND, 57.5, 145.6, 90)
R("R5K1", "CC2", GND, 66.5, 145.6, 90)
part("U4", "ESD", *fx("U4"), 0, {"@I/O1": "USB_DP", "@I/O2": "USB_DN", "@VBUS": V5, "@GND": GND})
C("C22U", V5, GND, 69.0, 139.5, 90)          # bulk
C("C22U", V5, GND, 72.0, 139.5, 90)          # bulk
part("U2", "LDO", *fx("U2"), 0, {"@VI": V5, "@VO": V3, "@GND": GND})
C("C22U", V5, GND, 76.0, 145.4, 0)           # LDO in
C("C22U", V3, GND, 80.5, 145.4, 0)           # LDO out

# ------------------------------------------------------------------ ESP32-S3
block("ESP32-S3")
ux, uy = fx("U1")
esp = {"@3V3": V3, "@GND": GND, "@EN": "EN", "@IO0": "BOOT",
       "@IO12": "EPD_SCK", "@IO11": "EPD_MOSI", "@IO10": "EPD_CS", "@IO9": "EPD_DC", "@IO14": "EPD_RST", "@IO13": "EPD_BUSY",
       "@IO4": "I2S_BCLK", "@IO5": "I2S_LRCLK", "@IO6": "I2S_DIN", "@IO7": "AMP_SD_IO",
       "@IO38": "LED_DATA_IO", "@IO15": "BTN_A", "@IO16": "BTN_B", "@IO1": "LIGHT",
       "@USB_D-": "USB_DN", "@USB_D+": "USB_DP"}
part("U1", "ESP32", ux, uy, -90, esp)
C("C10U", V3, GND, 155.0, 143.0, 90)          # module bulk
C("C100N", V3, GND, 157.5, 143.0, 90)          # module decoupling
R("R10K", V3, "EN", 155.0, 131.0, 90)
C("C1U", "EN", GND, 157.5, 131.0, 90)
R("R10K", V3, "BOOT", 155.0, 135.5, 90)
part("TP1", "TP", BACK["TP_BOOT"]["x"], BACK["TP_BOOT"]["y"], 0, {"1": "BOOT", "2": GND}, side="B", in_bom=False, in_pos=False)
part("TP2", "TP", BACK["TP_EN"]["x"], BACK["TP_EN"]["y"], 0, {"1": "EN", "2": GND}, side="B", in_bom=False, in_pos=False)

# ------------------------------------------------------------------ e-paper connector + boost
block("E-paper")
fpc = {"1": None, "2": "EPD_GDR", "3": "EPD_RESE", "4": None, "5": "EPD_VSHR", "6": None, "7": None,
       "8": GND, "9": "EPD_BUSY", "10": "EPD_RST", "11": "EPD_DC", "12": "EPD_CS", "13": "EPD_SCK",
       "14": "EPD_MOSI", "15": V3, "16": V3, "17": GND, "18": "EPD_VDD", "19": "EPD_VPP", "20": "EPD_VSH1",
       "21": "PREVGH", "22": "EPD_VSL", "23": "PREVGL", "24": "EPD_VCOM", "MP": GND}
part("J2", "FPC", *fx("J2"), 0, fpc)
# row of 1uF/50V caps under J2, one per rail, in pin order
cx = 88.0
for net in ["EPD_VSHR", "EPD_VDD", "EPD_VPP", "EPD_VSH1", "PREVGH", "EPD_VSL", "PREVGL", "EPD_VCOM", V3]:
    C("C1U50", net, GND, cx, 137.0, 90)
    cx += 2.1
C("C100N", V3, GND, cx + 0.4, 137.0, 90)          # VCI/VDDIO 100nF
part("Q1", "NMOS", 108.5, 141.0, 0, {"1": "EPD_GDR", "2": "EPD_RESE", "3": "EPD_SW"})
R("R10K", "EPD_GDR", GND, 108.5, 144.6, 0)        # gate pull-down
R("R_SENSE", "EPD_RESE", GND, 112.0, 141.0, 90)  # RESE sense resistor (0.47R per Waveshare; confirm p.40)
part("L1", "IND", 102.0, 142.0, 0, {"1": V3, "2": "EPD_SW"})
D("PREVGH", "EPD_SW", 95.0, 141.0, 180, ref="D3")  # D3: SW (anode) -> PREVGH (cathode)
D("EPD_X", GND, 89.0, 141.0, 180, ref="D1")        # D1: GND (anode) -> X (cathode)
D("EPD_X", "PREVGL", 89.0, 144.2, 180, ref="D2")   # D2: PREVGL (anode) -> X (cathode)
C("CPUMP", "EPD_SW", "EPD_X", 95.0, 144.6, 0)      # pump cap SW -> X
_count["D"] = 3

# ------------------------------------------------------------------ audio
block("Audio")
ax, ay = fx("U3")
part("U3", "AMP", ax, ay, 0, {"@DIN": "I2S_DIN", "@BCLK": "I2S_BCLK", "@LRCLK": "I2S_LRCLK", "@~{SD_MODE}": "AMP_SD",
                             "@GAIN_SLOT": None, "@VDD": V5, "@GND": GND, "@PAD": GND, "@OUTP": "SPK_P", "@OUTN": "SPK_N", "@NC": None})
C("C10U", V5, GND, ax - 4.0, ay - 3.0, 90)
C("C100N", V5, GND, ax - 2.0, ay + 3.4, 0)
R("R1K", "AMP_SD_IO", "AMP_SD", ax - 4.0, ay + 2.0, 90)
part("LS1", "SPK", BOARD["main"]["back_side"][0]["x"], BOARD["main"]["back_side"][0]["y"], 0,
     {"1": "SPK_P", "2": "SPK_N"}, side="B", in_bom=False, in_pos=False)

# ------------------------------------------------------------------ inputs
block("Buttons + light sensor")
sx, sy = fx("U5")
part("U5", "ALS", sx, sy, 0, {"@C": V3, "@E": "LIGHT"})
R("R10K", "LIGHT", GND, sx, sy + 3.5, 0)
for i, (ref, net) in enumerate([("SW1", "BTN_A"), ("SW2", "BTN_B")]):
    x, y = fx(ref)
    part(ref, "SW", x, y, 0, {"1": net, "2": GND})
    C("C100N", net, GND, x, 128.6, 0)

# ------------------------------------------------------------------ row LEDs
block("Row LEDs")
D(V5, "VMID", 24.5, 127.0, 180, ref="D4")    # +5V (anode) -> VMID
D("VMID", VLED, 24.5, 129.6, 180, ref="D5")  # VMID (anode) -> VLED (cathode)
R("R33", "LED_DATA_IO", "LED_D1", 150.0, 133.0, 90)
for r in range(7):
    ref = f"LED{r+1}"
    x, y = fx(ref)
    dout = f"LED_D{r+2}" if r < 6 else None
    part(ref, "LED", x, y, 0, {"@DIN": f"LED_D{r+1}", "@DOUT": dout, "@VDD": VLED, "@VSS": GND})
    C("C100N", VLED, GND, x, y + 2.05, 0)

# nets that carry current or high voltage
NETCLASSES = {
    "Power": dict(track=0.5, clearance=0.2, via_d=0.8, via_drill=0.4, nets=[GND, V5, V3, VLED, "VMID"]),
    "Boost": dict(track=0.4, clearance=0.2, via_d=0.8, via_drill=0.4, nets=["EPD_SW", "EPD_X", "PREVGH", "PREVGL", "EPD_RESE"]),
    "Audio": dict(track=0.4, clearance=0.2, via_d=0.8, via_drill=0.4, nets=["SPK_P", "SPK_N"]),
}


def catalogue(ref_or_part):
    p = ref_or_part if isinstance(ref_or_part, dict) else next(x for x in PARTS if x["ref"] == ref_or_part)
    sym, fp, val, mfr, mpn, lcsc, desc = CAT[p["cat"]]
    return dict(symbol=sym, footprint=fp, value=val, mfr=mfr, mpn=mpn, lcsc=lcsc, desc=desc)
