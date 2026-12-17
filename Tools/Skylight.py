"""为 DS2LE 的两个路径追踪合成变体增加漫反射天光。"""

import argparse
import ctypes as c
from hashlib import sha256
from pathlib import Path
import struct

# 指纹限定指令位置和寄存器分配，禁止套用到不同版本。
variants = {
    "gi_resolve_path_tracer.cpo": (
        "5e26be88a029c2f1289155890a9413fb007c92bd46b9eba808fda5f657256c60",
        6349,
        6588,
        20,
        8,
        9,
    ),
    "gi_resolve_half_res_path_tracer.cpo": (
        "87f12a8bcaecf30908e685109ff264b1f7992b374eb816548242a098455f668b",
        6834,
        7097,
        18,
        3,
        2,
    ),
}


def rebuild(data):
    # DXBC 的末块在头尾分别记录位数和带标记的长度，使用系统 MD5 分块接口。
    body = data[20:]
    bits = len(body) * 8
    whole = len(body) & ~63
    tail = body[whole:] + b"\x80"
    if len(tail) > 56:
        body = body[:whole] + tail.ljust(64, b"\0")
        tail = b""
    else:
        body = body[:whole]
    body += struct.pack("<I", bits) + tail.ljust(56, b"\0") + struct.pack("<I", (bits >> 2) | 1)
    ctx = c.create_string_buffer(104)
    api = c.WinDLL("advapi32")
    api.MD5Init(ctx)
    api.MD5Update(ctx, body, len(body))
    return data[:4] + ctx.raw[8:24] + data[20:]


def literal(value):
    return [0x4001, struct.unpack('<I', struct.pack('<f', value))[0]]


def patch(data, variant, strength, distance, a=3.0, b=0.1):
    digest, start, sample, material, ao, output = variant
    if sha256(data).hexdigest() != digest:
        raise ValueError("着色器版本不匹配")
    if strength == 0:
        return data
    words = list(struct.unpack(f"<{len(data) // 4}I", data))
    base = words[11] // 4 + 2
    temp = words[base + 109]
    words[base + 109] += 2
    # 在寄存器复用前保存中心线性深度。全尺寸来自 t5，半尺寸来自 cb13[82].x / depth。
    depth_at, depth = (669, [0x10002A, 2]) if output == 9 else (540, [0x10000A, 1])
    dst = [0x100012, temp + 1]
    x = [0x10000A, temp + 1]
    y = [0x10001A, temp + 1]
    save = [0x05000036, *dst, *depth]
    # 复制原有沿表面法线采样天空的 sample_l，固定使用低频 mip 6。
    code = words[base + sample : base + sample + 13]
    code[4] = temp
    code[-2:] = [0x4001, 0x40C00000]
    gain = struct.unpack("<I", struct.pack("<f", strength))[0]
    rgb = [0x100072, temp]
    src = [0x100246, temp]
    # 为无天空的洞穴保留最低辐照度，使用稳定的法线半球权重。
    code += [0x07000034, *rgb, *src, 0x4001, 0x3F800000]
    code += [0x07000033, *rgb, *src, 0x4001, 0x40000000]
    normal_y = [0x10002A, 3] if output == 9 else [0x10001A, 16]
    code += [0x09002032, 0x100082, temp, *normal_y, 0x4001, 0x3E800000, 0x4001, 0x3F400000]
    # 漫反射响应已包含非金属权重。单独叠加到漫反射 RGB，保留 alpha。
    # REBLUR 漫反射距离已截断并滤波，只能估算。用原 AO 限制平滑曲线，避免重复相乘。
    visibility = [0x10003A, ao]
    code += [0x09000032, *dst, *x, *literal(b / distance), *literal(a / distance)]
    code += [0x07002038, *dst, *x, *visibility]
    code += [0x09000032, 0x100022, temp + 1, *x, *literal(-2), *literal(3)]
    code += [0x07000038, *dst, *x, *x]
    code += [0x07000038, *dst, *x, *y]
    code += [0x07000033, *dst, *x, *visibility]
    code += [0x07002038, 0x100082, temp, 0x10003A, temp, *x]
    code += [0x07000038, *rgb, *src, 0x100246, material]
    code += [0x07000038, *rgb, *src, 0x100FF6, temp]
    code += [0x09000032, 0x100072, output, *src, 0x4001, gain, 0x100246, output]
    added = len(code) + len(save)
    for index in (6, 12, base - 1):
        words[index] += added * 4
    words[base + 1] += added
    words[base + start : base + start] = code
    words[base + depth_at : base + depth_at] = save
    return rebuild(struct.pack(f"<{len(words)}I", *words))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game", type=Path)
    parser.add_argument("strength", type=float, help="天光增益，0 恢复原版")
    parser.add_argument('--distance', type=float, default=6.0, help='补光距离，使用场景单位，默认 6')
    args = parser.parse_args()
    if not 0.1 <= args.distance <= 1000:
        parser.error('距离范围 0.1 到 1000')
    params = {}
    settings = args.game / 'ds2le_user_settings.ini'
    if args.strength and settings.exists():
        for line in settings.read_text(encoding='utf-8-sig').splitlines():
            key, _, value = line.partition('=')
            if key.strip() in ('hit_dist_params_a', 'hit_dist_params_b'):
                params[key.strip()[-1]] = float(value)
    if not 0 <= args.strength <= 1:
        parser.error("增益范围 0 到 1")
    folder = args.game / "shader" / "addon_shaders"
    backup = args.game / "Skylight" / "Original"
    backup.mkdir(parents=True, exist_ok=True)
    changes = []
    for name, variant in variants.items():
        target = folder / name
        saved = backup / name
        current = target.read_bytes()
        original = saved.read_bytes() if saved.exists() else current
        updated = patch(original, variant, args.strength, args.distance, **params)
        stamp = backup / (name + ".sha256")
        if current != original and (
            not stamp.exists() or sha256(current).hexdigest() != stamp.read_text()
        ):
            raise ValueError(f"发现其他修改，保留 {target}")
        changes.append((target, saved, stamp, original, updated))
    for target, saved, stamp, original, updated in changes:
        if not saved.exists():
            saved.write_bytes(original)
        stage = target.with_suffix(".sky.tmp")
        stage.write_bytes(updated)
        stage.replace(target)
        stamp.write_text(sha256(updated).hexdigest())
        print(target.name, args.strength)


if __name__ == "__main__":
    main()
