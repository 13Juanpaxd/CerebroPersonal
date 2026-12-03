/* Glue local para Freekstyle PAL v1.00.
 * Las implementaciones especificas se agregan al validar cada hook.
 */
#include "hle.h"

/* Minimal PSP GE presentation backend.  It keeps the port visible while the
 * game GIF packets are progressively decoded by the Freekstyle hooks. */
void freekstyle_ge_boot_init(void);
void freekstyle_ge_vsync(void);
void freekstyle_ge_report(void);

/* libcdvd's synchronous-command server (CD_SERVER_SCMD in PS2SDK).  The
 * Freekstyle first changes an IOP worker priority (fno 34) and then asks
 * which medium is present (fno 3).  PS2RC has no matching IOP worker; the
 * staged content comes from the game's DVD, so return the libcdvd values. */
#define FREEKSTYLE_CD_SCMD 0x80000593u
#define FREEKSTYLE_CD_SET_THREAD_PRIORITY 34u
#define FREEKSTYLE_CD_GET_DISK_TYPE 3u
#define FREEKSTYLE_CD_GET_ERROR 4u
#define FREEKSTYLE_CD_PS2_DVD 0x14u
#define FREEKSTYLE_CD_SEARCH_FILE 0x80000597u
#define FREEKSTYLE_CD_DISK_READY 0x8000059au
#define FREEKSTYLE_CD_NCMD 0x80000595u
#define FREEKSTYLE_CD_NCMD_READ 1u
#define FREEKSTYLE_CD_NCMD_DISK_READY 14u
#define FREEKSTYLE_CD_COMPLETE 2u

static int freekstyle_cd_scmd(R5900Ctx *c, uint32_t fno, uint32_t mode, uint32_t send, uint32_t ssize,
                              uint32_t recv, uint32_t rsize)
{
    (void)c; (void)mode; (void)send; (void)ssize;
    if (fno == FREEKSTYLE_CD_SET_THREAD_PRIORITY) {
        if (rsize >= 4) sw_(recv, 1);
        LOG("Freekstyle CD SCMD: set IOP thread priority acknowledged\n");
        return 0;
    }
    if (fno == FREEKSTYLE_CD_GET_DISK_TYPE) {
        if (rsize >= 4) sw_(recv, FREEKSTYLE_CD_PS2_DVD);
        LOG("Freekstyle CD SCMD: PS2 DVD\n");
        return 0;
    }
    if (fno == FREEKSTYLE_CD_GET_ERROR) {
        /* sceCdGetError: zero means the preceding request completed cleanly. */
        if (rsize >= 4) sw_(recv, 0);
        LOG("Freekstyle CD SCMD: no error\n");
        return 0;
    }
    return -1;
}

/* CD_SERVER_DISKREADY has one RPC function.  The staged disc is available
 * synchronously through hle_disc_*, therefore report SCECdComplete. */
static int freekstyle_cd_disk_ready(R5900Ctx *c, uint32_t fno, uint32_t mode, uint32_t send, uint32_t ssize,
                                    uint32_t recv, uint32_t rsize)
{
    (void)c; (void)mode; (void)send; (void)ssize;
    if (fno != 0) return -1;
    if (rsize >= 4) sw_(recv, FREEKSTYLE_CD_COMPLETE);
    LOG("Freekstyle CD: disk ready\n");
    return 0;
}

/* CD_SERVER_NCMD is libcdvd's non-blocking command server.  Freekstyle
 * checks command 14 (sceCdNCmdDiskReady) before beginning its first data
 * load; the staged disc is always ready. */
static int freekstyle_cd_ncmd(R5900Ctx *c, uint32_t fno, uint32_t mode, uint32_t send, uint32_t ssize,
                              uint32_t recv, uint32_t rsize)
{
    (void)c; (void)mode;
    if (fno == FREEKSTYLE_CD_NCMD_DISK_READY) {
        if (rsize >= 4) sw_(recv, FREEKSTYLE_CD_COMPLETE);
        LOG("Freekstyle CD NCMD: disk ready\n");
        return 0;
    }
    if (fno == FREEKSTYLE_CD_NCMD_READ && ssize >= 24) {
        uint32_t lsn = gw(send), sectors = gw(send + 4), dst = gw(send + 8);
        uint32_t read_pos = gw(send + 20);
        if (!sectors || sectors > 4096 || hle_disc_read_lsn(lsn, sectors, gptr(dst, sectors * 2048)) != 0) {
            LOG("Freekstyle CD NCMD: read failed lsn %u sectors %u\n", lsn, sectors);
            return -1;
        }
        if (read_pos) sw_(read_pos, sectors);
        LOG("Freekstyle CD NCMD: read lsn %u sectors %u (%s)\n", lsn, sectors, hle_disc_name_of_lsn(lsn));
        return 0;
    }
    return -1;
}

/* CD_SERVER_SEARCHFILE receives a 296-byte request: a sceCdlFILE result at
 * +0, the ISO path at +36, and an internal pointer at +292.  The game copies
 * the result from the request buffer after its synchronous RPC completes. */
static int freekstyle_cd_search_file(R5900Ctx *c, uint32_t fno, uint32_t mode, uint32_t send, uint32_t ssize,
                                    uint32_t recv, uint32_t rsize)
{
    uint32_t lsn, size;
    const char *name;

    (void)c;
    (void)mode;
    if (fno != 0 || ssize < 292) return -1;
    name = gstr(send + 36);
    if (!hle_disc_lookup(name, &lsn, &size)) {
        LOG("Freekstyle CD: file not found: %s\n", name);
        if (rsize >= 4) sw_(recv, 0);
        return 0;
    }
    sw_(send + 0, lsn);
    sw_(send + 4, size);
    memset(gptr(send + 8, 24), 0, 24);
    if (rsize >= 4) sw_(recv, 1);
    LOG("Freekstyle CD: %s -> lsn %u, %u bytes\n", name, lsn, size);
    return 0;
}

/* AUDIO.IRX normally acknowledges this internal SIF command through command
 * slot 31.  The IOP audio module is intentionally replaced by the PSP HLE
 * layer, so synthesize its successful startup completion. */
static void freekstyle_sif_cmd(R5900Ctx *c)
{
    if (ARG(0) == 0x80000001u) {
        sw_(0x0025367cu, 1);
        LOG("Freekstyle AUDIO.IRX startup acknowledged\n");
    }
    RET(1);
}

HLE_FN(freekstyle_sceSifSendCmd) { freekstyle_sif_cmd(c); }
HLE_FN(freekstyle_isceSifSendCmd) { freekstyle_sif_cmd(c); }

/* A GIF submission descriptor has already been assembled when this helper
 * runs.  On the real EE it waits for D_STAT.CIS2 (GIF DMA complete), calls
 * the libgraph completion callback, and resets the small submission state.
 * GIF packets have no renderer on PSP yet and are consumed synchronously, so
 * preserve those observable state changes without entering the MMIO poll. */
HLE_FN(freekstyle_gif_wait)
{
    const uint32_t desc = ARG(0);
    const uint32_t packet = (gw(desc) << 4) + gw(desc + 4);
    uint64_t tag = rt_ld(c, packet - 16);

    tag &= 0xffffffff8fffffffull;
    rt_sd(c, packet - 16, tag);
    hle_call(c, 0x00109720u, 1, 0);
    sw_(0x0000a020u, 0);
    sw_(0x0000a030u, gw(desc + 4));
    sw_(0x0000e010u, 4);
    sw_(0x0000a000u, 261);
    RET(0);
}

/* The opening/menu vertex transform submits only GIF data.  It has no game
 * state result and its output is discarded until PS2 GIF commands are mapped
 * to the PSP GE, so treat it as a completed render operation for now. */
HLE_FN(freekstyle_gif_transform)
{
    static int reported;
    if (!reported++) LOG("Freekstyle GIF vertex transform skipped (no PSP renderer yet)\n");
    RET(0);
}

/* The game normalizes six (1, value, 0) vectors with COP2 VRSQRT and uses
 * their X/Y lanes as camera coefficients.  Preserve the guest's observable
 * VU0 state by using the runtime's macro helpers, including its VU clamp and
 * Q register handling. */
static void freekstyle_normalize_pair(R5900Ctx *c, uint32_t value, uint32_t dst_y, uint32_t dst_x)
{
    c->vu0.vf[9].w[0] = 0x3f800000u;
    c->vu0.vf[9].w[1] = value;
    c->vu0.vf[9].w[2] = 0;
    vu0_fmac(c, VU0_MUL, 10, 0xe, 9, 9, -1, 0, 0);
    vu0_move(c, 1, 11, 9, 0, 0);
    vu0_fmac(c, VU0_ADD, 10, 0x8, 10, 10, 1, 0, 0);
    vu0_fmac(c, VU0_ADD, 10, 0x8, 10, 10, 2, 0, 0);
    c->vu0.vi[22] = vu0_rsqrt(vu0_lane(c, 0, 3), vu0_lane(c, 10, 0));
    vu0_fmac(c, VU0_MUL, 11, 0xe, 9, VU0_QREG, 0, 0, 0);
    sw_(dst_y, c->vu0.vf[11].w[1]);
    sw_(dst_x, c->vu0.vf[11].w[0]);
}

HLE_FN(freekstyle_normalize_camera)
{
    const uint32_t a = ARG(0);
    uint32_t x = gw(a + 1208);
    uint32_t y = gw(a + 1212);

    freekstyle_normalize_pair(c, x, a + 1216, a + 1220);
    freekstyle_normalize_pair(c, y, a + 1224, a + 1228);
    freekstyle_normalize_pair(c, fpu_mul(0x40000000u, x), a + 1232, a + 1236);
    freekstyle_normalize_pair(c, fpu_mul(0x40000000u, y), a + 1240, a + 1244);
    x = fpu_mul(fpu_div(0x45800000u, gw(a + 1064)), x);
    y = fpu_mul(fpu_div(0x45800000u, gw(a + 1064)), y);
    freekstyle_normalize_pair(c, x, a + 1248, a + 1252);
    freekstyle_normalize_pair(c, y, a + 1256, a + 1260);
}

/* Generated locally from the two VIF MPG packets at ELF 0x00226f4c.  Its
 * known call entries are generated locally under {work}, alongside the
 * user's disc. */
int freekstyle_vu0(R5900Ctx *c, uint32_t addr);
extern uint64_t hle_stat_vcallms_hle;

void hle_pack_vcallms(R5900Ctx *c, uint32_t pc, uint32_t addr)
{
    if (!hle_stat_vcallms_hle++) {
        LOG("Freekstyle VU0: generated micro-program active\n");
        hle_milestone("first VCALLMS run by the Freekstyle VU0 module");
    }
    if (freekstyle_vu0(c, addr) != 0)
        hle_die(c, "VCALLMS at %08x: unknown Freekstyle VU0 entry %04x", pc, addr);
}

void hle_pack_boot_init(void)
{
    freekstyle_ge_boot_init();
}

void hle_pack_report(void)
{
    freekstyle_ge_report();
}

void hle_pack_vsync(void)
{
    freekstyle_ge_vsync();
}

void hle_pack_iop_init(void)
{
    hle_rpc_register(FREEKSTYLE_CD_SCMD, freekstyle_cd_scmd);
    hle_rpc_register(FREEKSTYLE_CD_DISK_READY, freekstyle_cd_disk_ready);
    hle_rpc_register(FREEKSTYLE_CD_SEARCH_FILE, freekstyle_cd_search_file);
    hle_rpc_register(FREEKSTYLE_CD_NCMD, freekstyle_cd_ncmd);
}

void hle_pack_iop_report(void)
{
}
