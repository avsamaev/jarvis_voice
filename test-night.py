from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0, "jarvis_code")
from tv import normalize, routes

commands = routes(Path("station-intents.yaml"))
assert "не включай ночные часы" not in commands
with tempfile.TemporaryDirectory() as root:
    def run(phrase, light, level, muted, panel):
        command = commands[normalize(phrase)][1]["data"]["command"]
        fake = f"""
getprop() {{ echo MiTV-MSSP1; }}
pm() {{ echo package:clock; }}
settings() {{
  if [ "$1" = put ]; then echo "$3=$4"
  elif [ "$3" = picture_backlight ]; then echo {light}
  else echo {panel}; fi
}}
dumpsys() {{
  echo '- STREAM_MUSIC:'
  echo '   Muted: {muted}'
  echo '   Current: 2 (speaker): {level}, 80 (bt_a2dp): 45'
}}
media() {{ echo "$@"; }}
am() {{ echo 'Status: ok'; }}
"""
        return subprocess.check_output(["sh", "-c", fake + command.replace(
            "/data/local/tmp/ha_mitv_panel", root)], text=True)

    for muted, panel in [("false", 1), ("true", 0)]:
        if not panel:
            Path(root, "unmute").touch()
        out = run("Джарвис, покажи ночные часы", 40, 10, muted, panel)
        assert "picture_backlight=1" in out and "--set 1" in out
        run("Включи ночные часы", 1, 1, "false", 1)
        out = run("Убери часы", 1, 1, "false", 1)
        assert "picture_backlight=40" in out and f"power_picture_off={panel}" in out
        if not panel:
            assert "--set 0" in out
            out = run("Включи телевизор", 40, 0, "true", 0)
        assert "--set 10" in out
        assert not Path(root, "night").exists()

# Actual Whisper transcripts, including punctuation and infinitive.
for transcript in ("Убери часы.", "выключить часы", "Джарвис, убери часы"):
    assert commands[normalize(transcript)][1]["data"]["command"].startswith("mode=stop\n")
