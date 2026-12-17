"""玩家入口。安装器在游戏目录内运行一次，游戏不加载它。"""

import ctypes
from pathlib import Path
import sys

from Skylight import main


def dialog(message, flags):
    return ctypes.windll.user32.MessageBoxW(None, message, "DS2 Skylight", flags)


def install():
    game = Path(sys.executable).parent
    if not (game / "DarkSoulsII.exe").is_file():
        dialog(
            "请先将 DS2Skylight.exe 放在 DarkSoulsII.exe 旁边。\nPlace DS2Skylight.exe next to DarkSoulsII.exe.",
            16,
        )
        return 1
    choice = dialog(
        "请先退出游戏。Close the game first.\n\n是 / Yes    安装补光 Install (0.0015, distance 6)\n否 / No     还原原版 Restore original shaders\n取消 / Cancel    退出 Exit",
        0x223,
    )
    if choice not in (6, 7):
        return 0
    sys.argv = [sys.argv[0], str(game), "0.0015" if choice == 6 else "0"]
    try:
        main()
    except (OSError, ValueError) as error:
        dialog(f"操作失败 / Operation failed\n{error}", 16)
        return 1
    result = "安装成功 / Installed" if choice == 6 else "已还原 / Restored"
    dialog(result + "\n照常启动游戏即可。Launch the game normally.", 64)
    return 0


if __name__ == "__main__":
    sys.exit(install())
