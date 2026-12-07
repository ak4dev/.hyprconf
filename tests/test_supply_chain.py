"""Supply-chain pins (AGENTS.md rule 8): the artifacts strangers trust before and while
running the overlay, frozen as text so a regression cannot ship green. The model, and what
to do when one has to move: DEVELOPMENT › Security."""

from __future__ import annotations

import json
import re

from conftest import REPO_ROOT, code, shipped_bash

ONE_LINER = "bash <(curl -fsSL --proto '=https' https://hyprconf.sh)"
# The only remote URLs the page may carry: the repository, its own origin, the SVG namespace.
WEB_ALLOWED_URLS = (
    "https://github.com/ak4dev/.hyprconf",
    "https://hyprconf.sh",
    "http://www.w3.org/2000/svg",
)


def test_web_page_is_self_contained() -> None:
    """The page's whole job is to be trusted enough to pipe into bash: no script element,
    no external resource, no protocol-relative fetch, no inline handler."""
    for path in sorted((REPO_ROOT / "web").iterdir()):
        text = path.read_text(encoding="utf-8")
        assert "<script" not in text.lower(), f"{path.name}: script element"
        for url in re.findall(r"https?://[^\s\"'<>()]+", text):
            assert any(url.startswith(a) for a in WEB_ALLOWED_URLS), f"{path.name}: {url}"
        assert not re.search(r"(?:href|src)\s*=\s*[\"']//", text), f"{path.name}: //-URL"
        assert "url(//" not in text, f"{path.name}: protocol-relative CSS url"
        assert not re.search(r"\son\w+\s*=", text), f"{path.name}: inline event handler"


def test_published_one_liners_are_https_only() -> None:
    """Schemeless, curl's first request is plaintext port 80, answered by an on-path attacker —
    so every command a reader copies, the landing page's included, names https and pins it
    with --proto (a redirect cannot downgrade it)."""
    docs = (p for p in REPO_ROOT.rglob("*.md") if ".git" not in p.relative_to(REPO_ROOT).parts)
    for path in sorted(docs) + shipped_bash():
        rel = path.relative_to(REPO_ROOT)
        for m in re.finditer(r"curl [^\n]*hyprconf\.sh", path.read_text(encoding="utf-8")):
            assert "https://hyprconf.sh" in m.group(0), f"{rel}: schemeless: {m.group(0)!r}"
    web = (REPO_ROOT / "web" / "index.html").read_text(encoding="utf-8")
    assert ONE_LINER.replace("<", "&lt;") in web, "the landing page's one-liner moved"
    assert web.count("curl") == 1, "a second curl command appeared on the page"
    assert ONE_LINER in (REPO_ROOT / "README.md").read_text(encoding="utf-8")


def test_bootstrap_defaults_are_pinned_https_and_stable() -> None:
    """The first bytes strangers run; every behavioural curl-path test overrides HYPRCONF_REPO."""
    text = (REPO_ROOT / "install.sh").read_text(encoding="utf-8")
    assert ': "${HYPRCONF_REPO:=https://github.com/ak4dev/.hyprconf}"' in text
    assert ': "${HYPRCONF_BRANCH:=stable}"' in text


def test_ci_workflow_is_least_privilege() -> None:
    workflows = sorted((REPO_ROOT / ".github/workflows").glob("*.y*ml"))
    assert workflows, "no CI workflow found"
    for wf in workflows:
        text = wf.read_text(encoding="utf-8")
        assert re.search(r"^permissions:\n  contents: read$", text, re.M), f"{wf.name}: token scope"
        assert text.count("permissions:") == 1, f"{wf.name}: a second permissions block"
        assert "pull_request_target" not in text and "secrets." not in text, wf.name
        for use in re.findall(r"uses:\s*(\S+)", text):
            assert re.search(r"@[0-9a-f]{40}$", use), f"{wf.name}: mutable action pin {use!r}"


def test_claude_settings_guardrails_keep_their_entries() -> None:
    """AGENTS.md's speed bump; the rules match command text, so each AUR entry point by name."""
    settings = json.loads((REPO_ROOT / ".claude" / "settings.json").read_text())
    assert {
        "Edit(//usr/share/omarchy/**)",
        "Bash(sudo pacman:*)",
        "Bash(yay:*)",
        "Bash(sudo yay:*)",
        "Bash(paru:*)",
        "Bash(makepkg:*)",
        "Bash(omarchy-pkg-aur-add:*)",
        "Bash(omarchy-pkg-aur-install:*)",
        "Bash(omarchy-update-aur-pkgs:*)",
    } <= set(settings["permissions"]["deny"])
    assert {
        "Bash(git push:*)",
        "Bash(git -C * push:*)",
        "Bash(*scripts/publish*)",
        "Bash(aws:*)",
        "Bash(*/aws *)",
        # Rule 6's two: every root write (tests/test_scans.py::SUDO_CALLERS) and the
        # one tool that asks for it by hand.
        "Bash(sudo:*)",
        "Bash(*hyprconf-yubikey*)",
    } <= set(settings["permissions"]["ask"])


def test_every_module_clone_is_pinned_to_a_reviewed_commit() -> None:
    """Third-party code a module clones runs on the user's box, so it stays at a commit
    somebody read: every `git clone` names a `--revision=$<name>pin`, no module pulls, and
    bumping a pin is a deliberate commit through the publish gates."""
    for install in sorted((REPO_ROOT / "modules").glob("*/install")):
        name, text = install.parent.name, code(install.read_text(encoding="utf-8"))
        for clone in re.findall(r"git clone[^\n]*", text):
            assert re.search(r'--revision="?\$[a-z0-9_]*pin', clone), f"{name}: {clone}"
        assert "git pull" not in text, name
    shell = (REPO_ROOT / "modules" / "shell-zsh" / "install").read_text(encoding="utf-8")
    assert re.search(r"^p10k_url=https://", shell, re.M)
    assert re.search(r"^p10k_pin=[0-9a-f]{40}$", shell, re.M)


# The one package source outside Arch's repos (AGENTS.md rule 3), at the user's request.
FLATHUB = (
    "flatpak remote-add --user --if-not-exists flathub "
    "https://dl.flathub.org/repo/flathub.flatpakrepo"
)


def test_the_one_flatpak_source_is_flathub_over_https_per_user() -> None:
    """Only the user-run scripts/steam-flatpak calls flatpak; its one remote is Flathub's https
    .flatpakrepo, which carries the key flatpak verifies every download against; every call is
    --user, so nothing lands system-wide. Not pinned to a commit like a clone: the app is the
    Steam bootstrap, which updates the client itself, and Flathub ships its security fixes."""
    users = {
        str(p.relative_to(REPO_ROOT))
        for p in shipped_bash()
        if re.search(r"\bflatpak\b", code(p.read_text()))
    }
    assert users == {"scripts/steam-flatpak"}
    text = code((REPO_ROOT / "scripts" / "steam-flatpak").read_text())
    assert FLATHUB in text and len(re.findall(r"\bremote-add\b", text)) == 1
    calls = re.findall(
        r"\bflatpak\s+(?:remote-\w+|install|update|uninstall|override)\b[^\n]*", text
    )
    assert len(calls) >= 5 and all(" --user " in c for c in calls), calls


def test_the_reskate_download_is_one_pinned_release_checked_before_it_is_unpacked() -> None:
    """scripts/reskate fetches a third-party binary, so it is held like a clone: one release by
    version, its zip's sha256 (the digest GitHub publishes for the asset) checked before bsdtar
    reads it, https on every hop, redirects included. A bump is a deliberate commit; what the
    launcher updates itself to afterwards is the project's, run inside the game's sandbox."""
    text = code((REPO_ROOT / "scripts" / "reskate").read_text())
    assert re.search(r"^version=\d+\.\d+\.\d+(?:-\d+)?$", text, re.M)  # v2.1.4-2: a hotfix tag
    assert re.search(r"^sha256=[0-9a-f]{64}$", text, re.M)
    release = "https://github.com/Dingo-Shenanigans/ReSkate/releases/download/v$version/"
    assert f"\nurl={release}ReSkate-$version.zip\n" in text
    (fetch,) = re.findall(r"\bcurl\b[^\n]*", text)
    assert "--proto '=https' --proto-redir '=https'" in fetch
    assert text.index("sha256sum --quiet -c") < text.index("bsdtar -xf")


def test_the_vm_iso_is_omarchys_release_pinned_and_signature_checked_before_it_boots() -> None:
    """hyprconf-vm boots a downloaded installer, so it is held like reskate's zip and
    more: one release by version, its sha256 pinned here, Omarchy's own signature checked with
    gpgv against the keyring omarchy-keyring installs, https on every hop — and the file takes
    its final name, the only one QEMU is handed, only after both checks."""
    text = code((REPO_ROOT / "modules" / "vm" / "bin" / "hyprconf-vm").read_text())
    assert re.search(r"^iso_version=\d+\.\d+\.\d+$", text, re.M)
    assert re.search(r"^iso_sha256=[0-9a-f]{64}$", text, re.M)
    assert "\niso_url=https://iso.omarchy.org/omarchy-$iso_version-x86.iso\n" in text
    assert ': "${_HYPRCONF_KEYRING:=/usr/share/pacman/keyrings/omarchy.gpg}"' in text
    fetches = re.findall(r"\bcurl\b[^\n]*", text)
    assert len(fetches) == 2
    assert all("--proto '=https' --proto-redir '=https'" in f and '"$iso_url' in f for f in fetches)
    final = text.index('mv "$iso.part" "$iso"')
    assert text.index("sha256sum --quiet -c") < final
    assert text.index('gpgv --keyring "$keyring" "$iso.sig" "$iso.part"') < final
