# SPDX-FileCopyrightText: 2026 The LineageOS Project
# SPDX-License-Identifier: Apache-2.0
#
# Camera blob fixups for fuxi, used by extract-files.py.
#
# Ported from the nuwa camera fixups. The patch site and the CamX vtable
# offsets were verified against the official fuxi OS3.0.310.0.WMCCNXM
# camera.qcom.so (sha1 f0edc7450c3f9b2ffa2bb613a7e3b01b4763300a).

def a64_b(src: int, dst: int, op: int = 0x14000000) -> int:
    return op | (((dst - src) >> 2) & 0x3FFFFFF)


def a64_cond(src: int, dst: int, op: int) -> int:
    # b.cond / cbz / cbnz / tbnz: imm19 at bit 5, op carries cond / Rt
    return op | ((((dst - src) >> 2) & 0x7FFFF) << 5)


def elf_patch(data: bytearray, patches, extend_exec_to: int = 0):
    # patches: (vaddr, [expected words], [new words]), vaddr mapped via PT_LOAD
    import struct

    phoff = struct.unpack_from('<Q', data, 0x20)[0]
    phentsize, phnum = struct.unpack_from('<HH', data, 0x36)
    loads = []
    for i in range(phnum):
        p = phoff + i * phentsize
        p_type, p_flags, p_offset, p_vaddr = struct.unpack_from('<IIQQ', data, p)
        p_filesz = struct.unpack_from('<Q', data, p + 32)[0]
        if p_type == 1:
            loads.append((p, p_flags, p_offset, p_vaddr, p_filesz))

    if extend_exec_to:
        # grow the executable PT_LOAD over the zero padding before the next segment
        p, _, p_offset, p_vaddr, p_filesz = next(l for l in loads if l[1] & 1)
        end = p_offset + p_filesz
        assert p_vaddr + p_filesz <= extend_exec_to and \
            not any(data[end:extend_exec_to - p_vaddr + p_offset]), 'no room'
        struct.pack_into('<QQ', data, p + 32, *(extend_exec_to - p_vaddr,) * 2)
        loads = [(p, f, o, v, extend_exec_to - p_vaddr if q == p else s)
                 for (q, f, o, v, s) in loads]

    for vaddr, old, new in patches:
        off = next(o + vaddr - v for (_, _, o, v, s) in loads if v <= vaddr < v + s)
        cur = list(struct.unpack_from(f'<{len(old)}I', data, off))
        assert cur == old, f'unexpected code at {vaddr:#x}'
        struct.pack_into(f'<{len(new)}I', data, off, *new)


def blob_fixup_elf_patch(ctx, file, file_path, patches, extend_exec_to=0, **kwargs):
    with open(file_path, 'rb') as f:
        data = bytearray(f.read())
    elf_patch(data, patches, extend_exec_to)
    with open(file_path, 'wb') as f:
        f.write(data)


A64_BL = 0x94000000
# NCS sensor leak on a failed CamX::open().
# open() registers the NCS sensors (gyro etc., refcounted, a heartbeat thread
# per QSEE connection), the NCS light sensor and the shake-sensor "camera
# open" count before ProcessCameraOpen / HALDevice::Create. Both failures
# exit through 0x6f6570 without any of the teardown close() does, so the
# gyro keeps streaming from the ADSP (ISPHVX "CheckHeartbeat Gyro Timeout",
# ~200 glink IRQs/s, +15-20 mA while suspended) and lens protection believes a
# camera is still open, until the camera provider restarts.
# The cave mirrors close(): w21 == 0 only on the non-VT path that registered;
# the camera id comes from open()'s [sp, #0x18] mapped through the same
# HAL3Module hook; every callee is refcounted.
CAMX_OPEN_FAIL_CAVE = 0x17C50A0
CAMX_OPEN_FAIL_EXEC_END = 0x17C5200  # executable PT_LOAD grows over zero padding
CAMX_OPEN_FAIL_PATCHES = [
    (0x6F6570, [a64_b(0x6F6570, 0x6F66C8)], [a64_b(0x6F6570, CAMX_OPEN_FAIL_CAVE)]),
    (CAMX_OPEN_FAIL_CAVE, [0] * 44, [
        0x35000575,                                                     # cbnz w21, .+0xac
        0xA9BA7BFD,                                                     # stp x29, x30, [sp, #-0x60]!
        0xA90153F3,                                                     # stp x19, x20, [sp, #0x10]
        0x910003FD,                                                     # mov x29, sp
        a64_b(CAMX_OPEN_FAIL_CAVE + 0x10, 0x70ac90, A64_BL),            # bl CamX::HAL3Module::GetInstance()
        0xF9412C08,                                                     # ldr x8, [x0, #0x258]
        0xB9407BE0,                                                     # ldr w0, [sp, #0x78]
        0x2A1F03E1,                                                     # mov w1, wzr
        0xD63F0100,                                                     # blr x8
        0x2A0003F3,                                                     # mov w19, w0
        0xA9027FFF,                                                     # stp xzr, xzr, [sp, #0x20]
        0xA9037FFF,                                                     # stp xzr, xzr, [sp, #0x30]
        0xA9047FFF,                                                     # stp xzr, xzr, [sp, #0x40]
        a64_b(CAMX_OPEN_FAIL_CAVE + 0x34, 0x70ac90, A64_BL),            # bl CamX::HAL3Module::GetInstance()
        0xF9410C08,                                                     # ldr x8, [x0, #0x218]
        0x910083E1,                                                     # add x1, sp, #0x20
        0x2A1303E0,                                                     # mov w0, w19
        0xD63F0100,                                                     # blr x8
        0x35000100,                                                     # cbnz w0, .+0x20
        0xB94023F4,                                                     # ldr w20, [sp, #0x20]
        a64_b(CAMX_OPEN_FAIL_CAVE + 0x50, 0x15800e0, A64_BL),           # bl CamX::HwInterface::GetInstance()
        0x7100069F,                                                     # cmp w20, #0x1
        0x54000061,                                                     # b.ne .+0xc
        a64_b(CAMX_OPEN_FAIL_CAVE + 0x5c, 0x1587400, A64_BL),           # bl HwInterface::UnRegisterNCSFrontLightSensor()
        0x14000002,                                                     # b .+0x8
        a64_b(CAMX_OPEN_FAIL_CAVE + 0x64, 0x15877c0, A64_BL),           # bl HwInterface::UnRegisterNCSBackLightSensor()
        a64_b(CAMX_OPEN_FAIL_CAVE + 0x68, 0x15800e0, A64_BL),           # bl CamX::HwInterface::GetInstance()
        0x2A1303E1,                                                     # mov w1, w19
        a64_b(CAMX_OPEN_FAIL_CAVE + 0x70, 0x1587b80, A64_BL),           # bl HwInterface::UnregisterNCSSensors(id)
        a64_b(CAMX_OPEN_FAIL_CAVE + 0x74, 0x15800e0, A64_BL),           # bl CamX::HwInterface::GetInstance()
        0xF940040F,                                                     # ldr x15, [x0, #0x8]
        0xF94009F0,                                                     # ldr x16, [x15, #0x10]
        0x3940DA11,                                                     # ldrb w17, [x16, #0x36]
        0x79406A03,                                                     # ldrh w3, [x16, #0x34]
        0xB9403201,                                                     # ldr w1, [x16, #0x30]
        0x33101E23,                                                     # bfi w3, w17, #16, #8
        0xB3605C61,                                                     # bfi x1, x3, #32, #24
        0xB6380081,                                                     # tbz x1, #0x27, .+0x10
        a64_b(CAMX_OPEN_FAIL_CAVE + 0x98, 0x154bea0, A64_BL),           # bl CamX::ShakeSensor::GetInstance()
        0x52800021,                                                     # mov w1, #0x1
        a64_b(CAMX_OPEN_FAIL_CAVE + 0xa0, 0x154d050, A64_BL),           # bl ShakeSensor::SetEnabeleStatus(1)
        0xA94153F3,                                                     # ldp x19, x20, [sp, #0x10]
        0xA8C67BFD,                                                     # ldp x29, x30, [sp], #0x60
        a64_b(CAMX_OPEN_FAIL_CAVE + 0xac, 0x6f66c8),                    # b 0x6f66c8 (original target)
    ]),
]
