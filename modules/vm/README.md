# vm

## What
`hyprconf-vm` on PATH (one symlink into `~/.local/bin`): a development VM under QEMU/KVM, run as you: `create` asks for Omarchy or Windows, the cores and RAM (half the host's of each by default), the disk, a GPU to pass through (asked only when there are two, never one a monitor is on, and only if its IOMMU group holds nothing else), your login and which `~/.ssh/*.pub` keys log in; then it installs the guest unattended. Omarchy comes from its release ISO, pinned by version and sha256 and checked against Omarchy's own signature before it boots, installed by the ISO's autoinstall with your user and password as the disk's encryption password: the first boot asks for that once, in the install window, before `omarchy-setup-security-passwordless-login always` (which asks for it once more), `omarchy-setup-security-sshd` (keys only), `omarchy-install-service-sunshine` and hyprconf itself, from `stable`. Windows is your own ISO (`~/Downloads/Win*.iso` by default), answered by an `autounattend.xml`: a local account, OpenSSH with your keys and no passwords, Sunshine from winget. A passed-through GPU goes to `vfio-pci` from the next boot — a reboot it asks for — through `omarchy-boot-cmdline`, an `/etc/mkinitcpio.conf.d/zz-hyprconf-vfio.conf` drop-in that loads vfio ahead of Omarchy's nvidia modules, and `omarchy-boot-rebuild`: the card is no longer the host's until `hyprconf-vm gpu-release` (and a reboot). `start NAME`, `stop NAME`, `list`, `remove NAME`; `ssh NAME` logs in on `127.0.0.1:2222` and, for a key you chose to lend, forwards an agent — your running one, or one of its own that asks on this screen at each use (`ssh-add -c`) — so a private key never leaves the host; `aws NAME` gives the guest one-hour STS session credentials, never `~/.aws/credentials`. Moonlight (`moonlight-qt`, installed) streams it with no cable: add the PC `127.0.0.1`, pair with the PIN at `https://localhost:47990`, which never leaves the host. SSH and Moonlight reach other machines only if `create` was told to open them, only once the guest takes keys alone, and only from your own subnet, through `ufw` rules commented `hyprconf-vm`.

```bash
hyprconf-vm create          # the questions, then the unattended install (or, with a GPU, the boot binding and a reboot first)
hyprconf-vm start NAME      # also runs the install, if a reboot came between
hyprconf-vm ssh NAME [CMD]  # 127.0.0.1:2222 up; an agent forwarded for a key you chose to lend
hyprconf-vm aws NAME        # one-hour STS session credentials into the guest's ~/.aws/credentials
hyprconf-vm stop NAME       # ACPI power button, through QEMU's monitor socket
hyprconf-vm list
hyprconf-vm remove NAME     # the VM and its disk
hyprconf-vm gpu-release     # the passthrough GPU back to the host, from the next boot
```

Omarchy has no VM tool for this: `omarchy-windows-vm` is Windows in a container whose compose takes fixed keys only, so no GPU can join it. Everything else is Omarchy's own — its ISO, keyring and autoinstall, its security setup and Sunshine installer inside the guest, its boot tools for the GPU; the tool's header cites each.

## Requires
Omarchy 4.6 or later (`omarchy-pkg-add`, `omarchy-boot-cmdline`, `omarchy-boot-rebuild`), KVM, `sudo` and a terminal **when you run `create`** — installing needs none of that, and no packages. `create` installs `qemu-system-x86`, `qemu-img`, `qemu-hw-display-virtio-vga`, `qemu-hw-display-virtio-gpu` (virtio-vga's inner device, which 11.1.3-1 does not pull in: QEMU segfaults without it), `qemu-ui-gtk`, `edk2-ovmf`, `swtpm`, `mtools` and `moonlight-qt` (Arch `extra`). A GPU needs the IOMMU on and a group of its own. Root writes, only when you run it: those packages; for a GPU, `/etc/mkinitcpio.conf.d/zz-hyprconf-vfio.conf` and the `zz-hyprconf-vfio` kernel-parameter drop-in (`vfio-pci.ids=`), then `omarchy-boot-rebuild`; at `start`, the GPU's `/dev/vfio/<group>` handed to you and the script's own memlock limit raised; `ufw` rules from your subnet, commented `hyprconf-vm`, once a VM opens to the LAN.

## Install alone
```bash
git clone --depth 1 --filter=blob:none --sparse -b stable https://github.com/ak4dev/.hyprconf ~/.hyprconf \
  && git -C ~/.hyprconf sparse-checkout set modules/vm && bash ~/.hyprconf/modules/vm/install
```

## Settings
None in the module: every choice is a `create` question, kept in the VM's own `~/.local/share/hyprconf-vm/<name>/vm.conf`, which is parsed and checked, never sourced. The ISO is cached in `~/.cache/hyprconf-vm/`.

## Undo
`hyprconf-vm remove NAME` for each VM and `hyprconf-vm gpu-release` **first**, while the tool is still on PATH (a reboot then gives the card back), `sudo ufw delete` each rule commented `hyprconf-vm` — then `bash ~/.hyprconf/modules/vm/install undo`, which removes the symlink and nothing else. The packages stay.

## Verified against Omarchy 4.6.0-1
QEMU 11.1.3, edk2-ovmf, swtpm; the Omarchy 4.6.0 ISO's autoinstall answers diffed against its own CI's (`test/integration.d/base-test.sh`, the timezone aside). The install, Sunshine and the GPU need hardware and are verified by hand, not in the suite. Done by hand so far: both guests' QEMU command lines boot (a blank disk, every port on 127.0.0.1), and `create` with a GPU wrote the boot binding. Not yet: a reboot onto it, the Omarchy install end to end, Sunshine and Moonlight, Windows.
