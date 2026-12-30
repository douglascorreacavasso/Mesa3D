"""Conservative serial query correlation; not numbered request IDs."""
import re
from serial_win import is_ack, is_failure

QUERY = frozenset(("M115","M105","M114","M119","M503","M211"))
NUM = r"[-+]?(?:\d+(?:\.\d*)?|\.\d+)"
XYZ = re.compile(r"^(?:ok\s+)?X:\s*"+NUM+r"\s+Y:\s*"+NUM+r"\s+Z:\s*"+NUM+r"(?:\s|$)",re.I)
TEMP = re.compile(r"^(?:ok\s+)?T(?:\d+)?:\s*"+NUM+r"\s*/\s*"+NUM+r"(?:\s|$)",re.I)
IDENTITY = re.compile(r"^(?:ok\s+)?(?:FIRMWARE_NAME|Firmware)\s*:\s*\S",re.I)
ENDSTOP = re.compile(r"^(?:[xyz]\d?_(?:min|max)|z_probe|filament)\s*:\s*(?:open|TRIGGERED)\s*$",re.I)
SETTINGS = re.compile(r"^(?:echo:\s*)?(?:G21|G20|M(?:92|200|201|203|204|205|206|301|304|420|851))(?=\s|$)",re.I)
SOFT_ENDSTOP = re.compile(r"^(?:echo:\s*)?Soft endstops:\s*(?:On|Off)\s+Min:.*\s+Max:",re.I)
PLAIN_ACK = re.compile(r"^ok(?:\s+(?:N\d+|P\d+|B\d+))*\s*$",re.I)

def thermal(line):
    return bool(TEMP.match(str(line).strip()))

def payload(command,line):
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

    def feed(self,line):
        line=str(line).strip()
        if is_failure(line):
            self.lines.append(line)
            self.failed=True
            self.done=True
            return
        if self.command!="M105" and thermal(line):
            return
        if not self.query:
            if is_ack(line) and not PLAIN_ACK.fullmatch(line):
                return
            self.lines.append(line)
            if PLAIN_ACK.fullmatch(line):
                self.done=True
            return
        if payload(self.command,line):
            self.seen=True
            self.lines.append(line)
            if is_ack(line):
                self.done=True
            return
        if is_ack(line):
            if self.command != 'M105' and self.seen and PLAIN_ACK.fullmatch(line):
                self.lines.append(line)
                self.done=True
            return
        self.lines.append(line)
