"""Exercise only the pinned UniXNUDxeEntry body with fake, process-local services."""
import hashlib
from pathlib import Path
import subprocess
import sys
import tempfile

raw = Path(sys.argv[1]).read_bytes().rstrip()+b"\n"
if hashlib.sha256(raw).hexdigest() != "963f11e21e5cd467217d216b64c3097875e4464a8245fc46508bb6540f66923d":
    sys.exit("Unexpected UniXNUDxe.c")
src = raw.decode()
entry = src[src.index("EFI_STATUS\nEFIAPI\nUniXNUDxeEntry ("):]
with tempfile.TemporaryDirectory() as tmp:
    p=Path(tmp)
    (p/"entry.inc").write_text(entry)
    subprocess.run(["gcc","-std=c11","-Wall","-Werror","-I",tmp,
                    str(Path(__file__).with_name("registration_host.c")),"-o",str(p/"test")],check=True)
    subprocess.run([str(p/"test")],check=True,timeout=5)
