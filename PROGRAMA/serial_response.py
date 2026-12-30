"""Conservative serial query correlation; not numbered request IDs."""
import re, math
from serial_win import is_ack, is_failure

QUERY = frozenset(("M115","M105","M114","M119","M503","M211"))
NUM = r"[-+]?(?:\d+(?:\.\d*)?|\.\d+)"
XYZ = re.compile(r"^(?:ok\s+)?X:\s*"+NUM+r"\s+Y:\s*"+NUM+r"\s+Z:\s*"+NUM+r"(?:\s|$)",re.I)
TEMP = re.compile(r"^(?:ok\s+)?T(?:\d+)?:\s*"+NUM+r"\s*/\s*"+NUM+r"(?:\s|$)",re.I)
IDENTITY = re.compile(r"^(?:ok\s+)?(?:FIRMWARE_NAME|Firmware)\s*:\s*\S",re.I)
ENDSTOP = re.compile(r"^(?:[xyz]\d?_(?:min|max)|z_probe|filament)\s*:\s*(?:open|TRIGGERED)\s*$",re.I)
SETTINGS = re.compile(r"^(?:echo:\s*)?(?:G21|G20|M(?:92|200|201|203|204|205|206|301|304|420|851))(?=\s|$)",re.I)
SOFT_HEADER = re.compile(r"^(?:echo:\s*)?M211\s+S([01])(?:\s*;\s*(?:ON|OFF))?\s*$",re.I)
_BOX = r"Min:\s*X\s*:?\s*("+NUM+r")\s+Y\s*:?\s*("+NUM+r")\s+Z\s*:?\s*("+NUM+r")\s+Max:\s*X\s*:?\s*("+NUM+r")\s+Y\s*:?\s*("+NUM+r")\s+Z\s*:?\s*("+NUM+r")\s*$"
SOFT_ENDSTOP = re.compile(r"^(?:echo:\s*)?Soft endstops:\s*(On|Off)\s+"+_BOX,re.I)
SOFT_BOX = re.compile(r"^(?:echo:\s*)?"+_BOX,re.I)

def parse_soft_endstops(lines):
    """Both Marlin 2.0.9 split and legacy Robin combined; reject contradictory/incomplete."""
    flags=[];bounds=[]
    for line in lines:
        line=str(line).strip()
        full=SOFT_ENDSTOP.fullmatch(line)
        header=SOFT_HEADER.fullmatch(line)
        box=SOFT_BOX.fullmatch(line)
        if full:
            flags.append(full[1].lower()=="on")
            bounds.append(tuple(map(float,full.groups()[1:])))
        elif header:
            value=header[1]=="1"
            if ";" in line and (line.rsplit(";",1)[1].strip().lower()=="on")!=value:
                raise ValueError("M211 status contraditório.")
            flags.append(value)
        elif box:
            if not flags:raise ValueError('M211 limites antes do estado; possível resposta fora de ordem.')
            bounds.append(tuple(map(float,box.groups())))
    if not flags or not bounds:raise ValueError("M211 resposta incompleta.")
    if any(x!=flags[0] for x in flags) or any(x!=bounds[0] for x in bounds):
        raise ValueError("M211 respostas contraditórias.")
    b=bounds[0]
    if not all(math.isfinite(x) for x in b) or not all(b[i]<b[i+3] for i in range(3)):raise ValueError("M211 limites inválidos.")
    return {"enabled":flags[0],"min":list(b[:3]),"max":list(b[3:])}

PLAIN_ACK = re.compile(r"^ok(?:\s+(?:N\d+|P\d+|B\d+))*\s*$",re.I)

def thermal(line):
    return bool(TEMP.match(str(line).strip()))

def payload(command,line):
    if command=="M211":return any(p.match(str(line).strip()) for p in (SOFT_ENDSTOP,SOFT_HEADER,SOFT_BOX))
    return bool({"M115":IDENTITY,"M105":TEMP,"M114":XYZ,"M119":ENDSTOP,"M503":SETTINGS,"M211":SOFT_ENDSTOP}[command].match(str(line).strip()))

class Response:
    """Unsolicited temperatures never acknowledge other commands.
    A bare ACK before matching query payload is not proof. After timeout
    the caller must quarantine the stream: no unique request IDs exist.
    """
    def __init__(self,command):
        self.command=command.strip().upper()
        self.query=self.command in QUERY
        self.lines=[]
        self.seen=False
        self.done=False
        self.failed=False
        self.received=0
        self.early_acks=0
        self.thermal_ignored=0

    def diagnostic(self):
        return {"linhas_recebidas":self.received,"payload_correlato":self.seen,"ack_correlato":self.done and not self.failed,"acks_antes_payload":self.early_acks,"temperaturas_ignoradas":self.thermal_ignored}

    def feed(self,line):
        line=str(line).strip()
        if line:self.received+=1
        if is_failure(line):
            self.lines.append(line)
            self.failed=True
            self.done=True
            return
        if self.command!="M105" and thermal(line):
            self.thermal_ignored+=1
            return
        if not self.query:
            if is_ack(line) and not PLAIN_ACK.fullmatch(line):
                return
            self.lines.append(line)
            if PLAIN_ACK.fullmatch(line):
                self.done=True
            return
        if payload(self.command,line):
            self.lines.append(line)
            if self.command=="M211":
                try:
                    parse_soft_endstops(self.lines)
                    self.seen=True
                except ValueError:
                    self.seen=False
            else:self.seen=True
            if is_ack(line) and self.seen:
                self.done=True
            return
        if is_ack(line):
            if not self.seen:self.early_acks+=1
            if self.command != 'M105' and self.seen and PLAIN_ACK.fullmatch(line):
                self.lines.append(line)
                self.done=True
            return
        self.lines.append(line)
