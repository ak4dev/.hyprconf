"""modules/boot-text — three kernel parameters through omarchy-boot-cmdline, the rebuild
after them through omarchy-boot-rebuild, the gates, the undo."""

from pathlib import Path

import pytest

from conftest import BOOT_CMDLINE_FAKE, SUDO_RUNS, Box

INSTALL = Path(__file__).parent / "install"
NAME = "00-hyprconf-boot-text"
# The whole of the root surface's content, rule 8's pin: a new parameter moves it here.
PARAMS = "splash=verbose loglevel=4 systemd.show_status=true"
NO_SUDO = {"HYPRCONF_NO_SUDO": "1"}
GATES = [({"tty": False}, "no terminal for sudo"), ({"env": NO_SUDO}, "--no-packages")]


@pytest.fixture
def limine(box: Box) -> Box:
    box.stub("omarchy-boot-backend", "echo limine\n")
    box.stub("omarchy-boot-cmdline", BOOT_CMDLINE_FAKE)
    box.stub("sudo", SUDO_RUNS)
    return box


def dropin(box: Box) -> Path:
    return box.etc / "limine-entry-tool.d" / f"{NAME}.conf"


def run(box: Box, *args: str, tty: bool = True, env: dict | None = None):
    proc = box.run(INSTALL, *args, tty=tty, env=env)
    assert proc.returncode == 0, proc.stderr
    return proc


def test_the_parameters_go_on_through_omarchy_and_the_boot_images_are_rebuilt(limine: Box) -> None:
    out = run(limine).stdout
    assert ["sudo", "--", "omarchy-boot-cmdline", "set", NAME, *PARAMS.split()] in limine.calls_of(
        "sudo"
    )
    assert dropin(limine).read_text() == f'KERNEL_CMDLINE[default]+=" {PARAMS}"\n'
    assert limine.calls_of("omarchy-boot-rebuild") == [["omarchy-boot-rebuild"]]
    assert "boot images rebuilt" in out


def test_a_second_run_writes_nothing_and_asks_for_no_sudo(limine: Box) -> None:
    run(limine)
    before = limine.snapshot()
    limine.reset()
    run(limine)
    assert limine.commands == ["omarchy-boot-cmdline"], limine.calls
    assert limine.snapshot() == before
    assert limine.files() == set(), "the module writes nothing into $HOME"


def test_a_hand_edited_group_is_repaired_and_rebuilt(limine: Box) -> None:
    run(limine)
    dropin(limine).write_text('KERNEL_CMDLINE[default]+=" loglevel=7"\n')
    limine.reset()
    run(limine)
    assert dropin(limine).read_text() == f'KERNEL_CMDLINE[default]+=" {PARAMS}"\n'
    assert limine.calls_of("omarchy-boot-rebuild") == [["omarchy-boot-rebuild"]]


@pytest.mark.parametrize(("kw", "pointer"), GATES)
def test_without_a_password_prompt_it_says_so_and_touches_nothing(limine, kw, pointer) -> None:
    assert pointer in run(limine, **kw).stdout
    assert "sudo" not in limine.commands, limine.calls
    assert not dropin(limine).exists()


@pytest.mark.parametrize("backend", ["none", ""])
def test_a_box_whose_boot_loader_omarchy_does_not_manage_is_skipped(
    limine: Box, backend: str
) -> None:
    limine.stub("omarchy-boot-backend", f"echo '{backend}'\n")
    assert "manages no boot loader" in run(limine).stdout
    assert "sudo" not in limine.commands, limine.calls
    assert not dropin(limine).exists()


def test_a_refused_sudo_is_a_warning_not_a_failure(limine: Box) -> None:
    limine.stub("sudo", "exit 1\n")
    assert "could not set" in run(limine).stdout
    assert not dropin(limine).exists()
    assert limine.calls_of("omarchy-boot-rebuild") == []


def test_a_failed_rebuild_says_how_to_finish_it(limine: Box) -> None:
    # omarchy-boot-rebuild fails non-zero on a kernel it could not build (bin/omarchy-boot-rebuild:66-75).
    limine.stub("omarchy-boot-rebuild", "exit 1\n")
    out = run(limine).stdout
    assert "not rebuilt" in out and "sudo omarchy-boot-rebuild" in out
    assert "boot images rebuilt" not in out


def test_undo_unsets_the_group_and_rebuilds_then_is_a_silent_no_op(limine: Box) -> None:
    run(limine)
    limine.reset()
    run(limine, "undo")
    assert not dropin(limine).exists()
    assert ["sudo", "--", "omarchy-boot-cmdline", "unset", NAME] in limine.calls_of("sudo")
    assert limine.calls_of("omarchy-boot-rebuild") == [["omarchy-boot-rebuild"]]
    limine.reset()
    run(limine, "undo")
    assert "sudo" not in limine.commands, limine.calls


@pytest.mark.parametrize(("kw", "pointer"), GATES)
def test_undo_behind_a_gate_points_at_undo_and_leaves_the_parameters(limine, kw, pointer) -> None:
    run(limine)
    limine.reset()
    out = run(limine, "undo", **kw).stdout
    assert pointer in out and "install undo`" in out
    assert "sudo" not in limine.commands, limine.calls
    assert dropin(limine).exists()


def test_a_drop_in_written_by_hand_before_is_taken_as_is(limine: Box) -> None:
    """Earlier releases wrote the same file themselves, under a comment header: the same group
    to omarchy-boot-cmdline, whose `get` reads only the += lines, so nothing is rewritten."""
    dropin(limine).parent.mkdir(parents=True)
    dropin(limine).write_text(f'# hyprconf/boot-text: why\nKERNEL_CMDLINE[default]+=" {PARAMS}"\n')
    run(limine)
    assert "sudo" not in limine.commands, limine.calls


def test_the_group_sorts_before_omarchys_defaults() -> None:
    # limine-entry-tool puts the file it reads first last on the cmdline (read back from
    # the boot menu limine-mkinitcpio-hook built): sorting first is landing last.
    assert f"{NAME}.conf" < "omarchy-defaults.conf", "an earlier file's value is the later one"
    assert f"params=({PARAMS})" in (INSTALL).read_text()
