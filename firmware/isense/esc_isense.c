/*
 * esc_isense.c - see esc_isense.h and firmware/README.md.
 */
#include "esc_isense.h"

/*
 * 70 A build. Derivation in firmware/README.md section 2.
 *   vref_uv        VR+ = VDD = 3V3 nominal ([44] 7.12.1 p. 64; ESC B
 *                  README 1.1).
 *   adc_full_scale 12-bit ADC ([44] p. 1). N = (2^12 - 1) * (Vin + 0.5 LSB)
 *                  / VR+, LSB = VR+ / 2^12 ([39] 18.2.1 Eq. 22-23 p. 979),
 *                  so the scale is 4095 codes per VR+; the 0.5 LSB term is
 *                  a constant and cancels against the calibrated offset.
 *   gain           INA240A1, 20 V/V ([22] Table 5-1 p. 3, 7.5 p. 5).
 *   shunt_uohm     WSLP2512 0.5 mOhm ([23] p. 1).
 *   limit_ma       70 A firmware current limit (plan requirement R1).
 *   lin_lo/hi      INA240 gain error is specified for
 *                  GND + 50 mV <= VOUT <= VS - 200 mV ([22] 7.5 p. 5):
 *                  by [39] Eq. 23 the band edges are 62.5 and 3847.3
 *                  counts; 63 and 3847 are kept (within 0.5 count; the
 *                  band is a judgement-call fail-safe, README 2.2).
 *   offset_nominal VS / 2 -> 4095 * (0.5 + 1/8192) = 2048.0 counts
 *                  ([39] Eq. 23; ratiometric: VS = VR+ = 3V3).
 *   offset_window  62 counts, about 5.0 A: judgement call, README 2.3.
 */
const esc_isense_cfg_t ESC_ISENSE_CFG_70A = {
    .vref_uv = 3300000u,
    .adc_full_scale = 4095u,
    .gain = 20u,
    .shunt_uohm = 500u,
    .limit_ma = 70000u,
    .lin_lo_count = 63u,
    .lin_hi_count = 3847u,
    .offset_nominal = 2048u,
    .offset_window = 62u,
};

static const uint8_t k_magic[4] = {'I', 'S', 'N', 'S'};
#define RECORD_VERSION 1u
#define ALL_PHASES ((uint8_t)((1u << ESC_ISENSE_PHASES) - 1u))

/* a * b, or false on uint64 overflow. */
static bool mul_u64(uint64_t a, uint64_t b, uint64_t *out)
{
    if (a != 0u && b > UINT64_MAX / a) {
        return false;
    }
    *out = a * b;
    return true;
}

/* Denominator of the count -> mA conversion: full_scale * gain * shunt. */
static bool denom(const esc_isense_cfg_t *c, uint64_t *out)
{
    uint64_t t;
    return mul_u64(c->adc_full_scale, c->gain, &t) && mul_u64(t, c->shunt_uohm, out);
}

static int check_cfg(const esc_isense_cfg_t *c)
{
    uint64_t d, lim, num;
    if (c->vref_uv == 0u || c->adc_full_scale == 0u || c->gain == 0u ||
        c->shunt_uohm == 0u || c->limit_ma == 0u ||
        c->adc_full_scale > 65536u ||
        c->lin_lo_count >= c->lin_hi_count ||
        c->lin_hi_count >= c->adc_full_scale ||
        c->offset_nominal <= c->lin_lo_count ||
        c->offset_nominal >= c->lin_hi_count) {
        return ESC_ISENSE_E_CFG;
    }
    /* Both sides of the trip comparison, at the largest possible delta,
     * shall fit in int64 range so signed conversion is also exact. */
    if (!denom(c, &d) || !mul_u64(c->limit_ma, d, &lim) ||
        !mul_u64((uint64_t)c->adc_full_scale * 1000u, c->vref_uv, &num) ||
        lim > (uint64_t)INT64_MAX || num > (uint64_t)INT64_MAX) {
        return ESC_ISENSE_E_CFG;
    }
    return ESC_ISENSE_OK;
}

static void put_u16(uint8_t *p, uint16_t v)
{
    p[0] = (uint8_t)(v & 0xFFu);
    p[1] = (uint8_t)(v >> 8);
}

static uint16_t get_u16(const uint8_t *p)
{
    return (uint16_t)(p[0] | ((uint16_t)p[1] << 8));
}

static bool in_window(const esc_isense_cfg_t *c, uint32_t off)
{
    uint32_t lo = (uint32_t)c->offset_nominal - c->offset_window;
    uint32_t hi = (uint32_t)c->offset_nominal + c->offset_window;
    if (c->offset_window > c->offset_nominal) {
        lo = 0u;
    }
    return off >= lo && off <= hi;
}

/*
 * Record layout, little-endian:
 *   0..3  magic "ISNS"; 4 version; 5 phase count;
 *   then per phase: offset (u16), bitwise complement of offset (u16).
 * The complement copy detects a corrupted or half-written record without
 * depending on a CRC polynomial (judgement call, README 2.4).
 */
static int load(esc_isense_t *s)
{
    uint8_t rec[ESC_ISENSE_RECORD_LEN];
    uint16_t off[ESC_ISENSE_PHASES];
    unsigned i;
    bool blank = true;

    if (s->hal == NULL || s->hal->nvm_read == NULL) {
        return ESC_ISENSE_E_NVM_IO;
    }
    if (s->hal->nvm_read(s->hal->ctx, rec, sizeof rec) != 0) {
        return ESC_ISENSE_E_NVM_IO;
    }
    for (i = 0; i < sizeof rec; i++) {
        if (rec[i] != 0xFFu && rec[i] != 0x00u) {
            blank = false;
        }
    }
    if (blank) {
        return ESC_ISENSE_E_NVM_BLANK;
    }
    for (i = 0; i < 4u; i++) {
        if (rec[i] != k_magic[i]) {
            return ESC_ISENSE_E_NVM_BAD;
        }
    }
    if (rec[4] != RECORD_VERSION || rec[5] != ESC_ISENSE_PHASES) {
        return ESC_ISENSE_E_NVM_BAD;
    }
    for (i = 0; i < ESC_ISENSE_PHASES; i++) {
        uint16_t v = get_u16(&rec[ESC_ISENSE_REC_HDR_LEN + ESC_ISENSE_REC_PHASE_LEN * i]);
        uint16_t inv = get_u16(&rec[ESC_ISENSE_REC_HDR_LEN + ESC_ISENSE_REC_PHASE_LEN * i + 2u]);
        if ((uint16_t)~v != inv || !in_window(s->cfg, v)) {
            return ESC_ISENSE_E_NVM_BAD;
        }
        off[i] = v;
    }
    for (i = 0; i < ESC_ISENSE_PHASES; i++) {
        s->offset[i] = off[i];
    }
    s->calibrated = ALL_PHASES;
    return ESC_ISENSE_OK;
}

int esc_isense_init(esc_isense_t *s, const esc_isense_cfg_t *cfg,
                    const esc_isense_hal_t *hal)
{
    unsigned i;
    int rc;

    if (s == NULL) {
        return ESC_ISENSE_E_ARG;
    }
    /* Fail closed until validation passes: a sample on this instance trips. */
    s->cfg = NULL;
    s->hal = hal;
    s->denom = 0u;
    s->trip = ESC_TRIP_SENSE_RANGE;
    s->calibrated = 0u;
    if (cfg == NULL || hal == NULL || hal->driver_disable == NULL) {
        return ESC_ISENSE_E_ARG; /* no way to disable the driver: refuse */
    }
    rc = check_cfg(cfg);
    if (rc != ESC_ISENSE_OK) {
        return rc;
    }
    (void)denom(cfg, &s->denom); /* cannot overflow: check_cfg passed */
    s->cfg = cfg;
    s->trip = ESC_TRIP_NONE;
    s->calibrated = 0u;
    for (i = 0; i < ESC_ISENSE_PHASES; i++) {
        s->offset[i] = cfg->offset_nominal;
    }
    return load(s);
}

int32_t esc_isense_to_ma(const esc_isense_t *s, unsigned phase, uint16_t count)
{
    int64_t delta, num;

    if (s == NULL || s->cfg == NULL || phase >= ESC_ISENSE_PHASES) {
        return 0;
    }
    delta = (int64_t)count - (int64_t)s->offset[phase];
    num = delta * (int64_t)s->cfg->vref_uv * 1000;
    return (int32_t)(num / (int64_t)s->denom); /* C11 truncates toward 0 */
}

/*
 * Latch bits and disable the driver on every trip event, not only the first:
 * if the caller re-enabled the driver while the latch was still set, a later
 * trip shall still disable it.
 */
static uint8_t latch(esc_isense_t *s, uint8_t bits)
{
    s->trip = (uint8_t)(s->trip | bits);
    if (s->hal != NULL && s->hal->driver_disable != NULL) {
        s->hal->driver_disable(s->hal->ctx);
    }
    return s->trip;
}

uint8_t esc_isense_sample(esc_isense_t *s, unsigned phase, uint16_t count)
{
    const esc_isense_cfg_t *c;
    uint64_t mag, lhs, rhs;
    int64_t delta;

    if (s == NULL) {
        return ESC_TRIP_NONE;
    }
    if (s->cfg == NULL || phase >= ESC_ISENSE_PHASES) {
        /* Failed init, or an out-of-range phase index: fail safe. */
        return latch(s, ESC_TRIP_SENSE_RANGE);
    }
    c = s->cfg;
    if (count < c->lin_lo_count || count > c->lin_hi_count) {
        /* Outside the band the INA240 output is not specified linear
         * ([22] 7.5 p. 5): the current is unknown, so fail safe. */
        return latch(s, ESC_TRIP_SENSE_RANGE);
    }
    delta = (int64_t)count - (int64_t)s->offset[phase];
    mag = (uint64_t)(delta < 0 ? -delta : delta);
    /* |I| >= limit  <=>  |delta| * vref_uv * 1000 >= limit_ma * fs * gain * shunt */
    lhs = mag * c->vref_uv * 1000u;   /* fits: check_cfg bounds fs * 1000 * vref */
    rhs = (uint64_t)c->limit_ma * s->denom; /* fits: check_cfg bounds it */
    if (lhs >= rhs) {
        return latch(s, ESC_TRIP_OVERCURRENT);
    }
    return s->trip;
}

uint8_t esc_isense_nfault(esc_isense_t *s)
{
    if (s == NULL) {
        return ESC_TRIP_NONE;
    }
    return latch(s, ESC_TRIP_DRV_NFAULT);
}

int esc_isense_clear_trip(esc_isense_t *s, bool nfault_asserted)
{
    if (s == NULL || s->cfg == NULL) {
        return ESC_ISENSE_E_ARG;
    }
    if (nfault_asserted) {
        s->trip = ESC_TRIP_NONE;
        (void)latch(s, ESC_TRIP_DRV_NFAULT);
        return ESC_ISENSE_E_FAULT_HELD;
    }
    s->trip = ESC_TRIP_NONE;
    return ESC_ISENSE_OK;
}

int esc_isense_calibrate(esc_isense_t *s, unsigned phase,
                         const uint16_t *samples, size_t n)
{
    uint64_t sum = 0u;
    uint32_t mean;
    size_t i;

    if (s == NULL || s->cfg == NULL || samples == NULL || n == 0u ||
        phase >= ESC_ISENSE_PHASES || n > (SIZE_MAX / 2u)) {
        return ESC_ISENSE_E_ARG;
    }
    for (i = 0; i < n; i++) {
        if (!in_window(s->cfg, samples[i])) {
            return ESC_ISENSE_E_WINDOW;
        }
        sum += samples[i];
    }
    mean = (uint32_t)((sum + n / 2u) / n); /* round half up */
    if (!in_window(s->cfg, mean)) {
        return ESC_ISENSE_E_WINDOW;
    }
    s->offset[phase] = (uint16_t)mean;
    s->calibrated = (uint8_t)(s->calibrated | (1u << phase));
    return ESC_ISENSE_OK;
}

int esc_isense_save(const esc_isense_t *s)
{
    uint8_t rec[ESC_ISENSE_RECORD_LEN];
    unsigned i;

    if (s == NULL || s->cfg == NULL || s->calibrated != ALL_PHASES) {
        return ESC_ISENSE_E_ARG;
    }
    if (s->hal == NULL || s->hal->nvm_write == NULL) {
        return ESC_ISENSE_E_NVM_IO;
    }
    for (i = 0; i < 4u; i++) {
        rec[i] = k_magic[i];
    }
    rec[4] = RECORD_VERSION;
    rec[5] = ESC_ISENSE_PHASES;
    for (i = 0; i < ESC_ISENSE_PHASES; i++) {
        put_u16(&rec[ESC_ISENSE_REC_HDR_LEN + ESC_ISENSE_REC_PHASE_LEN * i], s->offset[i]);
        put_u16(&rec[ESC_ISENSE_REC_HDR_LEN + ESC_ISENSE_REC_PHASE_LEN * i + 2u],
                (uint16_t)~s->offset[i]);
    }
    return s->hal->nvm_write(s->hal->ctx, rec, sizeof rec) == 0 ? ESC_ISENSE_OK
                                                                 : ESC_ISENSE_E_NVM_IO;
}
