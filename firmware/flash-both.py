#!/usr/bin/env python3
"""Build, back up stock panels, and flash the two physical matrix ports serially."""
import argparse
import hashlib
import os
import re
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parent.parent
BACKUPS = Path.home() / "firmware-backups/framework16"
PREFIX = "/dev/serial/by-path/pci-0000:c5:00.3-usb-0:"
ROM = ("2e8a", "0003")
STOCK = ("32ac", "0020")
USB = Path("/sys/bus/usb/devices")


def run(*args):
    subprocess.run(args, cwd=ROOT, check=True)


def control(*args):
    run("sudo", "env", f"PYTHONPATH={ROOT / 'src'}", sys.executable,
        "-m", "mel_framework_anims.firmware_control", *args)


def pico(*args):
    run(str(ROOT / "firmware/picotool.sh"), *args)


def identity(node):
    try:
        return ((node / "idVendor").read_text().strip(),
                (node / "idProduct").read_text().strip(),
                (node / "product").read_text().strip())
    except OSError:
        return ("", "", "")


def usb_node(path):
    if not Path(path).exists():
        # CDC disappears in BOOTSEL; resolve the same physical USB port
        # using its PCI controller and USB hub chain, not a transient bus ID.
        match = re.fullmatch(r"pci-([0-9a-fA-F:.]+)-usb(?:v2)?-0:([0-9.]+):[0-9.]+",
                             Path(path).name)
        if not match:
            raise RuntimeError(f"Cannot resolve missing serial path {path}")
        pci, chain = match.groups()
        candidates = []
        for node in USB.iterdir():
            if not re.fullmatch(r"[0-9]+-" + re.escape(chain), node.name):
                continue
            root = node.resolve().parent
            while root != root.parent and not re.fullmatch(r"usb[0-9]+", root.name):
                root = root.parent
            if root.parent.name == pci and identity(node)[:2] == ROM:
                candidates.append(node)
        if len(candidates) != 1:
            raise RuntimeError(f"Expected one BOOTSEL device at {path}, found {candidates}")
        return candidates[0]
    tty = Path(path).resolve(strict=True).name
    device = (Path("/sys/class/tty") / tty / "device").resolve(strict=True)
    for parent in (device, *device.parents):
        if (parent / "idVendor").is_file():
            return USB / parent.name
    raise RuntimeError(f"No USB parent for {path}")


def rom_nodes():
    return {p.name for p in USB.iterdir() if identity(p)[:2] == ROM}


def wait_for(predicate, description):
    deadline = time.monotonic() + 20
    while time.monotonic() < deadline:
        if predicate():
            return
        time.sleep(.2)
    raise RuntimeError(f"Timed out waiting for {description}")


def require_rom(node):
    if rom_nodes() != {node.name}:
        raise RuntimeError(f"Expected exactly one ROM device at {node.name}; found {rom_nodes()}")


def stock_reset(path):
    # Official Framework command, sent once to the selected tty.
    run("sudo", sys.executable, "-c",
        "import os,sys,tty,termios; f=os.open(sys.argv[1],os.O_RDWR|os.O_NOCTTY); "
        "tty.setraw(f); a=termios.tcgetattr(f); a[4]=a[5]=termios.B115200; "
        "termios.tcsetattr(f,termios.TCSANOW,a); "
        "assert os.write(f,bytes.fromhex('32 ac 02 00'))==4; os.close(f)", path)


def backup_stock(node, port):
    require_rom(node)
    final = BACKUPS / f"matrix-port-{port}-stock.uf2"
    if final.exists():
        # Existing backups must match the currently installed stock firmware.
        pico("verify", f"/backups/{final.name}")
        return
    temp = final.with_name(final.stem + ".partial.uf2")
    if temp.is_symlink() or final.is_symlink():
        raise RuntimeError("Refusing symlink backup")
    if not temp.exists():
        pico("save", "-a", f"/backups/{temp.name}")
    # Resume an interrupted backup only after verifying it against this device.
    pico("verify", f"/backups/{temp.name}")
    if temp.stat().st_size != 2097152:
        raise RuntimeError(f"Unexpected full-flash UF2 size: {temp.stat().st_size}")
    # Hard-link publication refuses to overwrite an existing factory image.
    run("sudo", "chown", "--no-dereference", f"{os.getuid()}:{os.getgid()}", str(temp))
    os.link(temp, final)
    temp.unlink()
    digest = hashlib.sha256(final.read_bytes()).hexdigest()
    final.with_suffix(".sha256").write_text(f"{digest}  {final.name}\n")
    run("sudo", "chmod", "a-w", str(final))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--left", default=PREFIX + "3.2:1.0")
    parser.add_argument("--right", default=PREFIX + "3.3:1.0")
    selection = parser.add_mutually_exclusive_group()
    selection.add_argument("--scene", help="Play a single scene instead of the default showcase")
    selection.add_argument("--program", type=Path, help="Alternative JSON program")
    parser.add_argument("--fps", type=int, choices=range(1, 241), default=120,
                        metavar="1..240")
    parser.add_argument("--disarmed", action="store_true", help="Leave both displays dark")
    args = parser.parse_args()
    if os.geteuid() == 0:
        parser.error("Run as your normal Docker user, not sudo")
    paths = (args.left, args.right)
    nodes = [usb_node(p) for p in paths]
    existing_rom = rom_nodes()
    if nodes[0] == nodes[1] or len(existing_rom) > 1 or not existing_rom <= {n.name for n in nodes}:
        raise RuntimeError("Need two distinct target modules and at most one target in BOOTSEL")
    for path, node in zip(paths, nodes):
        ident = identity(node)
        if ident[:2] not in (STOCK, ROM) and not (ident[0] == "2e8a" and ident[2] == "Mel Matrix"):
            raise RuntimeError(f"Unexpected USB device at {path}: {ident}")
    run("systemctl", "--user", "stop", "framework-matrix.service")
    run(str(ROOT / "firmware/build.sh"))
    BACKUPS.mkdir(parents=True, exist_ok=True)
    # Complete an interrupted stock backup before resetting another panel.
    order = sorted(zip(paths, nodes), key=lambda pair: pair[1].name not in existing_rom)
    for path, node in order:
        ident = identity(node)
        in_rom = ident[:2] == ROM
        stock = ident[:2] == STOCK
        if not stock and not in_rom and not (ident[0] == "2e8a" and ident[2] == "Mel Matrix"):
            raise RuntimeError(f"Device changed at {path}")
        port = node.name.split("-", 1)[1]
        if in_rom:
            # A ROM device alone does not tell us which firmware it contains.
            # Resume only if a previously captured stock backup can be verified.
            final = BACKUPS / f"matrix-port-{port}-stock.uf2"
            partial = final.with_name(final.stem + ".partial.uf2")
            if not final.is_file() and not partial.is_file():
                raise RuntimeError(f"Cannot infer prior firmware at {port}; no backup to verify")
            backup_stock(node, port)
        elif not stock and not (BACKUPS / f"matrix-port-{port}-stock.uf2").is_file():
            raise RuntimeError(f"Missing factory backup for {port}")
        if not in_rom and rom_nodes():
            raise RuntimeError("Unexpected ROM device before reset")
        print(f"Updating {path} ({ident[2]})", flush=True)
        if stock:
            stock_reset(path)
        elif not in_rom:
            control("--device", path, "--bootloader")
        wait_for(lambda: rom_nodes() == {node.name}, f"ROM at {node.name}")
        if stock:
            backup_stock(node, port)
        require_rom(node)
        image = "docker-pico-left" if path == paths[0] else "docker-pico"
        pico("load", "-v", "-x", f"/workspace/build/{image}/mel_matrix.uf2")
        wait_for(lambda: Path(path).exists() and identity(node)[2] == "Mel Matrix",
                 f"custom firmware at {node.name}")
        control("--device", path, "--disarm", "--list-scenes", "--stats")
    # Observed hardware convention: physical left takes viewport 1.
    for path, side in zip(paths, (1, 0)):
        control("--device", path, "--side", str(side), "--fps", str(args.fps))
    if not args.disarmed:
        selection_args = ("--switch", args.scene) if args.scene else (
            "--program", str(args.program.resolve() if args.program else ROOT / "firmware/programs/showcase.json"))
        control("--device", paths[0], "--device", paths[1], *selection_args)
        control("--device", paths[0], "--device", paths[1], "--arm")
    print("Both modules verified and configured.", flush=True)


if __name__ == "__main__":
    try:
        main()
    except (OSError, RuntimeError, subprocess.CalledProcessError) as exc:
        sys.exit(f"Flash stopped: {exc}. Inspect USB state before retrying; no automatic rollback.")
