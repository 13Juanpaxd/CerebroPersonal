---
description: Preserve the lifetime of resident PSP PRX code and dispatch tables
applyTo: '**/*.{py,c,h}'
---

For resident PRX registration entry points, inspect the linked crt0 exit path before allowing `main` to return. In this toolchain the generated ARM7 PRX has `_main -> exit -> _exit -> sceKernelExitGame` when the self-unload hook is absent, so returning after registration can asynchronously close the entire EBOOT. After registering tables, terminate only the entry thread with `sceKernelExitDeleteThread(result)` and keep the module resident; do not unload code or data still referenced by the CPU dispatch tables. Confirm the actual linked path with `psp-objdump -d --disassemble=_exit` and validate on hardware; a successful table-registration log alone does not demonstrate that the runtime started.

## Learnings

The PSP `ConvertThreadToFiber` wrapper must mark the current thread's fiber as already started. Leaving `started=0` made every ARM7-to-ARM9 handoff try `sceKernelStartThread` on the active main thread, so the call failed before signaling ARM9's semaphore; the hardware trace showed 991 start errors and no returns from `SwitchToFiber`. Only fibers backed by newly created, dormant threads should need `sceKernelStartThread` on their first switch.
On PSP, drain already-pending IRQ sources in a bounded batch before the next wall-clock/render update, preserving the game's least-significant-bit priority. A single delivery per Halt/tick allowed renewed VBlank to starve IPC indefinitely: hardware showed six queued ARM7 words and zero FIFO reads despite thousands of IRQ entries. The bounded drain (maximum 32, stopping on an unchanged pending mask) produced 137 ARM7 FIFO reads, 39 ARM9 reads and the expected response flag; retain physical trace checks when changing this scheduling behavior.

For the experimental overlay chunk cache, pin a module for the entire dynamic dispatch call, including nested calls and fiber suspension; release it only when that call returns. Never unload a module with active references, and match both DS address and instruction signature before selecting translated code, because overlays reuse addresses. Local tests use a mocked PSP kernel to verify pinning and eviction, but real LoadModule/StartModule behavior and allocation peaks still require a hardware trace.
