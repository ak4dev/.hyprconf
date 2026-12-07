"""modules/vm: `hyprconf-vm` on PATH — a development VM, Omarchy or Windows, under QEMU as the user. Root acts
only on what sysfs says — the spare GPU's own IOMMU group, bound to vfio-pci at boot through
Omarchy's boot tools and handed back by gpu-release — never on a value vm.conf carries; SSH and
Moonlight reach the LAN only once the guest takes keys alone, and then only the one subnet;
Sunshine's admin page never leaves the host; QEMU runs under its seccomp sandbox; the installer
boots only once its pinned sha256 and Omarchy's signature both hold; AWS goes in as session
credentials, never the host's long-lived key."""

from __future__ import annotations

import hashlib
import os
import re
from pathlib import Path

import pytest

from conftest import Box

MODULE = Path(__file__).parent
INSTALL = MODULE / "install"
SCRIPT = MODULE / "bin" / "hyprconf-vm"
PASSTHROUGH, HOST_GPU = "0000:04:00.0", "0000:0a:00.0"
# QEMU's pidfile holds the script's own pid, so `running` holds for the rest of the run.
SETSID = """for ((i = 1; i <= $#; i++)); do
  [[ ${!i} == -pidfile ]] && { j=$((i + 1)); echo "$PPID" > "${!j}"; }
done
exit 0
"""
IP = """case "$*" in
  "-4 route show default") echo "default via 192.168.13.1 dev lan0 proto dhcp" ;;
  *"scope link dev lan0") echo "192.168.13.0/24 proto kernel scope link src 192.168.13.5" ;;
esac
"""
SECRET = "the-hosts-long-lived-key"
PW = "Sekr1t-pw"
PACKAGES = [
    "qemu-system-x86",
    "qemu-img",
    "qemu-hw-display-virtio-vga",
    "qemu-hw-display-virtio-gpu",
    "qemu-ui-gtk",
    "edk2-ovmf",
    "swtpm",
    "mtools",
    "moonlight-qt",
]


def pci(sysfs: Path, addr: str, cls: str, ids: str, driver: str, group: int) -> None:
    dev = sysfs / "bus/pci/devices" / addr
    dev.mkdir(parents=True)
    vendor, device = ids.split(":")
    for name, value in (("class", cls), ("vendor", f"0x{vendor}"), ("device", f"0x{device}")):
        (dev / name).write_text(value + "\n")
    (sysfs / "bus/pci/drivers" / driver).mkdir(parents=True, exist_ok=True)
    (dev / "driver").symlink_to(sysfs / "bus/pci/drivers" / driver)
    members = sysfs / f"kernel/iommu_groups/{group}/devices"
    members.mkdir(parents=True, exist_ok=True)
    (members / addr).symlink_to(dev)
    (dev / "iommu_group").symlink_to(members.parent)


@pytest.fixture
def vm(box: Box) -> Box:
    """This host in miniature: a 32-thread, 64 GiB box whose 5090 lights the one connected
    monitor and whose 3070 (VGA + audio, IOMMU group 22) drives nothing."""
    sysfs, ovmf = box.tmp / "sys", box.tmp / "ovmf"
    pci(sysfs, HOST_GPU, "0x030000", "10de:2b85", "nvidia", 30)
    pci(sysfs, PASSTHROUGH, "0x030000", "10de:2484", "nvidia", 22)
    pci(sysfs, "0000:04:00.1", "0x040300", "10de:228b", "snd_hda_intel", 22)
    for card, addr, status in (
        ("card1", HOST_GPU, "connected"),
        ("card0", PASSTHROUGH, "disconnected"),
    ):
        (sysfs / "class/drm" / card).mkdir(parents=True)
        (sysfs / "class/drm" / card / "device").symlink_to(sysfs / "bus/pci/devices" / addr)
        (sysfs / "class/drm" / f"{card}-DP-1").mkdir()
        (sysfs / "class/drm" / f"{card}-DP-1/status").write_text(status + "\n")
    ovmf.mkdir()
    (ovmf / "OVMF_VARS.4m.fd").write_text("vars")
    (box.tmp / "meminfo").write_text("MemTotal:       67108864 kB\n")
    (box.home / ".ssh").mkdir()
    (box.home / ".ssh/id_ed25519.pub").write_text("ssh-ed25519 AAAAC3Nza testuser@box\n")
    (box.home / ".ssh/id_ed25519").write_text("private\n")
    (box.home / ".aws").mkdir()
    (box.home / ".aws/credentials").write_text(f"[default]\nkey = {SECRET}\n")
    for name, body in (
        ("setsid", SETSID),
        ("ip", IP),
        ("nproc", "echo 32\n"),
        ("qemu-system-x86_64", "echo gtk\n"),
        ("timedatectl", "echo UTC\n"),
    ):
        box.stub(name, body)
    for name in (
        "qemu-img",
        "swtpm",
        "ssh",
        "ssh-keyscan",
        "ssh-agent",
        "ssh-add",
        "socat",
        "lspci",
        "mkfs.vfat",
        "mcopy",
        "gpg",
        "gpgv",
        "openssl",
        "ufw",
        "aws",
    ):
        box.stub(name)
    box.env.update(
        {
            "_HYPRCONF_SYSFS": str(sysfs),
            "_HYPRCONF_OVMF": str(ovmf),
            "_HYPRCONF_MEMINFO": str(box.tmp / "meminfo"),
            "_HYPRCONF_DEV": str(box.tmp / "dev"),
            "_HYPRCONF_KEYRING": str(box.tmp / "omarchy.gpg"),
            "_HYPRCONF_MKINITCPIO_D": str(box.etc / "mkinitcpio.conf.d"),
            "USER": "testuser",
        }
    )
    return box


def bind(vm: Box) -> None:
    """After the reboot: both functions of the 3070 on vfio-pci."""
    sysfs = Path(vm.env["_HYPRCONF_SYSFS"])
    (sysfs / "bus/pci/drivers/vfio-pci").mkdir()
    for addr in (PASSTHROUGH, "0000:04:00.1"):
        link = sysfs / "bus/pci/devices" / addr / "driver"
        link.unlink()
        link.symlink_to(sysfs / "bus/pci/drivers/vfio-pci")


def made(vm: Box, name: str = "dev", **conf: str) -> Path:
    """An installed VM, as create leaves one."""
    d = vm.home / ".local/share/hyprconf-vm" / name
    d.mkdir(parents=True)
    values = {
        "os": "omarchy",
        "cores": "16",
        "mem": "32768",
        "gpu": "",
        "port": "2222",
        "user": "testuser",
        "lan": "",
        "agent_keys": "",
        "hardened": "1",
        "installed": "1",
    }
    (d / "vm.conf").write_text("".join(f"{k}={v}\n" for k, v in {**values, **conf}.items()))
    (d / "known_hosts").write_text("")
    return d


def qemu(vm: Box) -> list[str]:
    ((_, fork, binary, *args),) = vm.calls_of("setsid")
    assert (fork, binary) == ("-f", "qemu-system-x86_64")
    return args


def answers(*lines: str) -> str:
    return "".join(f"{ln}\n" for ln in lines)


def test_create_defaults_to_half_the_cores_and_ram_and_installs_omarchy_with_hyprconf(
    vm: Box,
) -> None:
    """Every default taken: 16 of 32 threads, 32 of 64 GiB; one GPU question, answered no; the
    key logs in, its private half is never lent; the seed's folder is gone once it is packed."""
    iso = vm.home / ".cache/hyprconf-vm/omarchy-4.6.0-x86.iso"
    iso.parent.mkdir(parents=True)
    iso.write_text("iso")
    stdin = answers("", "", "", "", "", "n", "", PW, PW, "", "", "", "")
    result = vm.run(SCRIPT, "create", tty=True, stdin=stdin)
    assert result.returncode == 0, result.stderr
    d = vm.home / ".local/share/hyprconf-vm/omarchy"
    conf = dict(ln.split("=", 1) for ln in (d / "vm.conf").read_text().splitlines())
    assert (conf["cores"], conf["mem"], conf["gpu"], conf["lan"]) == ("16", "32768", "", "")
    assert (conf["hardened"], conf["installed"], conf["agent_keys"]) == ("1", "1", "")
    assert (d / "authorized_keys").read_text() == "ssh-ed25519 AAAAC3Nza testuser@box\n"
    assert oct(d.stat().st_mode & 0o777) == "0o700" and not (d / "seed").exists()
    assert not (d / "seed.img").exists(), "the answers, password included, go with the install"
    args = qemu(vm)
    assert args[args.index("-smp") + 1] == "16" and args[args.index("-m") + 1] == "32768M"
    assert PW not in vm.calls_file.read_text(), "the password is never on a command line"
    (provision,) = [c for c in vm.calls_of("ssh") if "-t" in c]
    script = provision[-1]
    for step in (
        "omarchy-setup-security-passwordless-login always",
        "omarchy-setup-security-sshd --key=",
        "omarchy-install-service-sunshine",
        "git clone -b stable https://github.com/",
        "$HOME/.hyprconf/install.sh",
    ):
        assert step in script
    assert vm.calls_of("curl") == [] and vm.calls_of("aws") == []
    assert vm.calls_of("omarchy-pkg-add") == [["omarchy-pkg-add", *PACKAGES]]


def test_the_gpu_driving_a_monitor_is_never_offered_and_one_gpu_is_never_asked_about(
    vm: Box,
) -> None:
    """Each GPU offered is named through lspci: the 3070 alone, then, with it gone, none."""
    stdin = answers("", "", "", "", "", "n")
    vm.run(SCRIPT, "create", tty=True, stdin=stdin)
    assert vm.calls_of("lspci") == [["lspci", "-s", PASSTHROUGH.removeprefix("0000:")]]
    (Path(vm.env["_HYPRCONF_SYSFS"]) / "bus/pci/devices" / PASSTHROUGH / "class").write_text(
        "0x020000\n"
    )
    vm.reset()
    vm.run(SCRIPT, "create", tty=True, stdin=stdin)
    assert vm.calls_of("lspci") == []


def test_a_chosen_gpu_goes_to_vfio_pci_at_boot_through_omarchys_boot_tools_and_back(
    vm: Box,
) -> None:
    iso = vm.home / ".cache/hyprconf-vm/omarchy-4.6.0-x86.iso"
    iso.parent.mkdir(parents=True)
    iso.write_text("iso")
    stdin = answers("", "", "", "", "", "y", "", PW, PW, "", "", "")
    result = vm.run(SCRIPT, "create", tty=True, stdin=stdin)
    assert result.returncode == 0, result.stderr
    assert (
        "Reboot, then: hyprconf-vm start omarchy" in result.stdout and vm.calls_of("setsid") == []
    )
    root = [c[1:] for c in vm.calls_of("sudo")]
    assert root == [
        [
            "--",
            "omarchy-boot-cmdline",
            "set",
            "zz-hyprconf-vfio",
            "vfio-pci.ids=10de:2484,10de:228b",
        ],
        ["--", "tee", "--", str(vm.etc / "mkinitcpio.conf.d/zz-hyprconf-vfio.conf")],
        ["--", "omarchy-boot-rebuild"],
    ]
    vm.reset()
    (vm.etc / "mkinitcpio.conf.d").mkdir()
    (vm.etc / "mkinitcpio.conf.d/zz-hyprconf-vfio.conf").write_text("x")
    assert vm.run(SCRIPT, "gpu-release").returncode == 0
    assert [c[1:] for c in vm.calls_of("sudo")] == [
        ["--", "omarchy-boot-cmdline", "unset", "zz-hyprconf-vfio"],
        ["--", "rm", "-f", "--", str(vm.etc / "mkinitcpio.conf.d/zz-hyprconf-vfio.conf")],
        ["--", "omarchy-boot-rebuild"],
    ]


def test_a_gpu_sharing_its_iommu_group_is_refused_before_anything_is_written(vm: Box) -> None:
    sysfs = Path(vm.env["_HYPRCONF_SYSFS"])
    (sysfs / "kernel/iommu_groups/22/devices/0000:00:14.0").symlink_to(sysfs)
    result = vm.run(SCRIPT, "create", tty=True, stdin=answers("", "", "", "", "", "y"))
    assert result.returncode != 0 and "shares its IOMMU group with 0000:00:14.0" in result.stderr
    assert vm.calls_of("sudo") == [] and not (vm.home / ".local/share/hyprconf-vm/omarchy").exists()


def test_start_hands_qemu_the_group_sysfs_names_only_once_it_is_on_vfio_pci(vm: Box) -> None:
    made(vm, gpu=PASSTHROUGH)
    result = vm.run(SCRIPT, "start", "dev")
    assert result.returncode != 0 and "is still the host's" in result.stderr
    assert vm.calls_of("sudo") == [] and vm.calls_of("setsid") == []
    bind(vm)
    assert vm.run(SCRIPT, "start", "dev").returncode == 0
    chown, prlimit = (c[1:] for c in vm.calls_of("sudo"))
    assert chown == ["--", "chown", "--", "testuser", f"{vm.env['_HYPRCONF_DEV']}/vfio/22"]
    assert (
        prlimit[:3] == ["--", "prlimit", "--pid"] and prlimit[-1] == f"--memlock={33792 * 1048576}"
    )
    args = qemu(vm)
    assert [
        args[i + 1] for i, a in enumerate(args) if a.startswith("-device") and "vfio" in args[i + 1]
    ] == ["vfio-pci,host=0000:04:00.0", "vfio-pci,host=0000:04:00.1"]


@pytest.mark.parametrize(
    "field",
    [
        "gpu=0000:04:00.0 -device x",
        "lan=0.0.0.0/0 to any",
        "user=root;id",
        "port=22 ",
        "os=linux",
        "cores=$(id)",
        "agent_keys=../../.aws/credentials",
    ],
)
def test_vm_conf_is_parsed_never_sourced_and_a_bad_value_stops_before_root(
    vm: Box, field: str
) -> None:
    key, value = field.split("=", 1)
    made(vm, **{key: value})
    result = vm.run(SCRIPT, "start", "dev")
    assert result.returncode != 0 and "vm.conf" in result.stderr
    assert vm.calls_of("sudo") == [] and vm.calls_of("setsid") == []


@pytest.mark.parametrize("hardened", ["0", "1"])
def test_the_lan_sees_ssh_and_moonlight_only_once_hardened_and_only_its_subnet(
    vm: Box, hardened: str
) -> None:
    made(vm, lan="192.168.13.0/24", hardened=hardened)
    assert vm.run(SCRIPT, "start", "dev").returncode == 0
    args = qemu(vm)
    net = args[args.index("-netdev") + 1]
    assert "hostfwd=tcp:127.0.0.1:47990-:47990" in net and "0.0.0.0:47990" not in net
    assert (
        args[args.index("-sandbox") + 1]
        == "on,obsolete=deny,elevateprivileges=deny,spawn=deny,resourcecontrol=deny"
    )
    binds = set(re.findall(r"hostfwd=(?:tcp|udp):([\d.]+):(?!47990)", net))
    ufw = [c[1:] for c in vm.calls_of("sudo")]
    if hardened == "0":
        assert binds == {"127.0.0.1"} and ufw == []
    else:
        assert binds == {"0.0.0.0"} and len(ufw) == 9
        assert all(
            c[:5] == ["--", "ufw", "allow", "in", "proto"] and c[6:8] == ["from", "192.168.13.0/24"]
            for c in ufw
        )


def test_aws_gets_one_hour_session_credentials_never_the_hosts_key(vm: Box) -> None:
    made(vm)
    sts = '{"Credentials":{"AccessKeyId":"ASIA","SecretAccessKey":"s","SessionToken":"t","Expiration":"soon"}}'
    vm.stub("aws", f"echo '{sts}'\n")
    vm.stub("ssh", 'cat > "$HOME/guest-aws"\n')
    assert vm.run(SCRIPT, "aws", "dev").returncode == 0
    assert vm.calls_of("aws") == [
        ["aws", "sts", "get-session-token", "--duration-seconds", "3600", "--output", "json"]
    ]
    keys = {"access_key_id": "ASIA", "secret_access_key": "s", "session_token": "t"}
    profile = (vm.home / "guest-aws").read_text().splitlines()
    assert profile == ["[default]", *(f"aws_{k} = {v}" for k, v in keys.items())]
    assert SECRET not in vm.calls_file.read_text()


def test_ssh_lends_a_chosen_key_through_a_confirm_on_use_agent_never_the_file(vm: Box) -> None:
    made(vm, agent_keys="id_ed25519")
    vm.env.pop("SSH_AUTH_SOCK", None)
    vm.stub(
        "ssh-agent",
        'while [[ $1 != -a ]]; do shift; done; python3 -c "import socket,sys; socket.socket(socket.AF_UNIX).bind(sys.argv[1])" "$2"\n',
    )
    vm.env["XDG_RUNTIME_DIR"] = str(vm.tmp)
    assert vm.run(SCRIPT, "ssh", "dev", "true").returncode == 0
    ((_, quiet, confirm, key),) = vm.calls_of("ssh-add")
    assert (quiet, confirm, key) == ("-q", "-c", str(vm.home / ".ssh/id_ed25519"))
    ((*_, opt, host, cmd),) = vm.calls_of("ssh")
    assert (opt, host, cmd) == ("-A", "testuser@127.0.0.1", "true")
    assert not list(vm.tmp.glob("hyprconf-vm-agent.*")), "the agent's socket goes with the session"


@pytest.mark.parametrize("bad", ["sha256", "signature"])
def test_an_iso_failing_its_pin_or_omarchys_signature_is_deleted_and_never_boots(
    vm: Box, bad: str
) -> None:
    vm.stub(
        "curl", 'while (($#)); do [[ $1 == -o ]] && { echo iso > "$2"; exit 0; }; shift; done\n'
    )
    if bad == "signature":
        digest = hashlib.sha256(b"iso\n").hexdigest()
        script = vm.tmp / "hyprconf-vm"
        script.write_text(
            re.sub(r"(?m)^iso_sha256=\w+$", f"iso_sha256={digest}", SCRIPT.read_text())
        )
        vm.stub("gpgv", "exit 1\n")
    else:
        script = SCRIPT
    stdin = answers("", "", "", "", "", "n", "", PW, PW, "", "", "")
    result = vm.run(script, "create", tty=True, stdin=stdin)
    assert result.returncode != 0 and f"the ISO's {bad}" in result.stderr
    cache = vm.home / ".cache/hyprconf-vm"
    assert (
        not (cache / "omarchy-4.6.0-x86.iso").exists()
        and not (cache / "omarchy-4.6.0-x86.iso.part").exists()
    )
    assert (
        not (vm.home / ".local/share/hyprconf-vm/omarchy").exists() and vm.calls_of("setsid") == []
    )


def test_install_links_the_tool_and_a_second_run_writes_nothing(box: Box) -> None:
    """~/.local/bin is on the session PATH (default/bash/env-bootstrap:80-81); a re-created link would have a new inode."""
    assert box.run(INSTALL).returncode == 0
    link = box.home / ".local/bin/hyprconf-vm"
    assert link.is_symlink() and os.readlink(link) == str(SCRIPT)
    assert box.calls == [], "installing runs no command at all"
    before = box.snapshot()
    assert box.run(INSTALL).returncode == 0
    assert box.snapshot() == before and box.calls == []


def test_undo_removes_the_link_only_and_names_gpu_release(box: Box) -> None:
    assert box.run(INSTALL).returncode == 0
    (box.home / ".local/bin/something-else").write_text("#!/bin/sh\n")
    res = box.undo("vm")
    assert res.returncode == 0 and "gpu-release" in res.stdout and box.calls == []
    assert not (box.home / ".local/bin/hyprconf-vm").exists()
    assert (box.home / ".local/bin/something-else").exists()
    assert box.undo("vm").returncode == 0 and box.calls == []
