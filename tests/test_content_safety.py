"""Inhaltsfilter beim Dateischreiben: echte Befehle blockieren, normalen Text und Code durchlassen."""
import pytest

import backend


@pytest.mark.parametrize("text", [
    "<p>Add a story</p>", "Odd results today", "<dl><dd class='x'>Wert</dd></dl>", "git add .",
    "Retrieval augmented generation", "a medieval town", "const m = re.exec(line);", "regex.exec (s)",
    "The operating system (OS) is new", "unser Betriebssystem(e)", "game.system(1)", "ecosystem(x)",
    "Analysts shred the competition", "confirm -rf", "pseudo random", "macos.system(1)",
    "window.renderFrame = (t) => { ctx.addColorStop(0, 'red'); }", "model.eval()", "def evaluate(x):",
])
def test_harmless_content_passes(text):
    assert backend._check_content_safety(text) == (True, "")


@pytest.mark.parametrize("text", [
    "rm -rf /home/x", "x; rm -fr .", "dd if=/dev/zero of=/dev/sda", "sudo dd bs=1M of=/dev/sdb",
    "dd bs=4M if=image.iso", "shred -u secret", "shred /etc/x", "shred notes.txt", "sudo apt install x",
    "chmod 777 file", 'eval "$CMD"', "eval $(ssh-agent)", "eval `cmd`", "exec(code)", "exec (open('x').read())",
    "require('child_process').exec('ls')", "child_process.execSync('ls')", 'system("ls")', "system($cmd);",
    "subprocess(['ls'])", "os.system('ls')", "import os\nos.system ('x')",
])
def test_real_commands_are_blocked(text):
    safe, reason = backend._check_content_safety(text)
    assert not safe and reason
