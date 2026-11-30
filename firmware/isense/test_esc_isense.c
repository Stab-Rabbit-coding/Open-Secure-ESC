/*
 * Host unit tests for esc_isense (plan U7 test scenarios):
 *   - an ADC count equal to 70 A trips the limit, and 69 A does not;
 *   - a shunt calibration offset is applied per phase and persisted.
 * Plus fail-safe paths: sense range, nFAULT, corrupt NVM, bad config.
 *
 * Expected thresholds are recomputed here independently in double
 * precision from the cited chain values, not copied from the module.
 */
#include "esc_isense.h"

#include <math.h>
#include <stdio.h>
#include <string.h>

static int g_fail;
static int g_checks;

#define CHECK(cond)                                                          \
    do {                                                                     \
        g_checks++;                                                          \
        if (!(cond)) {                                                       \
            g_fail++;                                                        \
            fprintf(stderr, "%s:%d: CHECK failed: %s\n", __FILE__, __LINE__, \
                    #cond);                                                  \
        }                                                                    \
    } while (0)

/* ---------------------------------------------------------------- fake HAL */

typedef struct {
    uint8_t nvm[64];
    int disable_calls;
    int read_fail;
    int write_fail;
} fake_t;

static void fake_disable(void *ctx) { ((fake_t *)ctx)->disable_calls++; }

static int fake_read(void *ctx, uint8_t *buf, size_t len)
{
    fake_t *f = ctx;
    if (f->read_fail || len > sizeof f->nvm) {
        return -1;
    }
    memcpy(buf, f->nvm, len);
    return 0;
}

static int fake_write(void *ctx, const uint8_t *buf, size_t len)
{
    fake_t *f = ctx;
    if (f->write_fail || len > sizeof f->nvm) {
        return -1;
    }
    memcpy(f->nvm, buf, len);
    return 0;
}

static fake_t g_fake;
static const esc_isense_hal_t g_hal = {fake_disable, fake_read, fake_write, &g_fake};

static void fresh(esc_isense_t *s)
{
    memset(&g_fake, 0xFF, sizeof g_fake.nvm); /* erased flash */
    g_fake.disable_calls = 0;
    g_fake.read_fail = 0;
    g_fake.write_fail = 0;
    CHECK(esc_isense_init(s, &ESC_ISENSE_CFG_70A, &g_hal) == ESC_ISENSE_E_NVM_BLANK);
}

/* Independent model: counts per amp = full_scale * gain * R / VR+. */
static double counts_per_amp(void)
{
    const double vr = 3.3, fs = 4096.0, gain = 20.0, r = 0.0005;
    return fs * gain * r / vr;
}

/* Smallest count delta whose current is >= amps. */
static int delta_for(double amps) { return (int)ceil(amps * counts_per_amp() - 1e-9); }

/* ------------------------------------------------------------------ tests */

static void test_70a_trips_69a_does_not(void)
{
    esc_isense_t s;
    const int d70 = delta_for(70.0); /* 869 */
    const int d69 = delta_for(69.0); /* 857 */
    unsigned ph;

    CHECK(d70 == 869);
    for (ph = 0; ph < ESC_ISENSE_PHASES; ph++) {
        fresh(&s);
        /* 69 A, and one count below the 70 A count: no trip */
        CHECK(esc_isense_sample(&s, ph, (uint16_t)(2048 + d69)) == ESC_TRIP_NONE);
        CHECK(esc_isense_sample(&s, ph, (uint16_t)(2048 + d70 - 1)) == ESC_TRIP_NONE);
        CHECK(esc_isense_sample(&s, ph, (uint16_t)(2048 - d70 + 1)) == ESC_TRIP_NONE);
        CHECK(g_fake.disable_calls == 0);
        /* the 70 A count trips */
        CHECK(esc_isense_sample(&s, ph, (uint16_t)(2048 + d70)) == ESC_TRIP_OVERCURRENT);
        CHECK(g_fake.disable_calls == 1);
        /* latched: an in-range sample neither clears it nor disables again */
        CHECK(esc_isense_sample(&s, ph, 2048) == ESC_TRIP_OVERCURRENT);
        CHECK(g_fake.disable_calls == 1);
        /* a further trip event disables again (driver may have been re-enabled) */
        CHECK(esc_isense_sample(&s, ph, (uint16_t)(2048 + d70)) == ESC_TRIP_OVERCURRENT);
        CHECK(g_fake.disable_calls == 2);
        /* reverse current (regeneration) trips on magnitude too */
        fresh(&s);
        CHECK(esc_isense_sample(&s, ph, (uint16_t)(2048 - d70)) == ESC_TRIP_OVERCURRENT);
    }
}

static void test_exact_threshold_is_inclusive(void)
{
    /* The 70 A config never lands a count exactly on 70.000 A (869 counts =
     * 70.012 A). Use a synthetic chain where one count is 0.1 A exactly
     * (4.096 V / 4096 / (20 * 0.5 mOhm)), so delta 700 is exactly the limit
     * and ">=" versus ">" is observable. */
    esc_isense_cfg_t c = ESC_ISENSE_CFG_70A;
    esc_isense_t s;

    c.vref_uv = 4096000u;
    memset(&g_fake, 0xFF, sizeof g_fake.nvm);
    g_fake.disable_calls = 0;
    CHECK(esc_isense_init(&s, &c, &g_hal) == ESC_ISENSE_E_NVM_BLANK);
    CHECK(esc_isense_to_ma(&s, 0, 2048 + 700) == 70000);
    CHECK(esc_isense_sample(&s, 0, 2048 + 699) == ESC_TRIP_NONE);
    CHECK(esc_isense_sample(&s, 0, 2048 + 700) == ESC_TRIP_OVERCURRENT);
}

static void test_count_to_milliamps(void)
{
    esc_isense_t s;
    fresh(&s);
    /* 869 counts * 3.3 V / 4096 / (20 * 0.0005 ohm) = 70.0122 A */
    CHECK(esc_isense_to_ma(&s, 0, 2048 + 869) == 70012);
    CHECK(esc_isense_to_ma(&s, 0, 2048 - 869) == -70012);
    CHECK(esc_isense_to_ma(&s, 0, 2048) == 0);
    /* one count: 80.566 mA ([44] 12-bit; firmware/README.md section 2.1) */
    CHECK(esc_isense_to_ma(&s, 0, 2049) == 80);
}

static void test_offset_applied_per_phase_and_persisted(void)
{
    esc_isense_t s, t;
    uint16_t a[8], b[8], c[8];
    unsigned i;
    const int d70 = delta_for(70.0);

    fresh(&s);
    for (i = 0; i < 8; i++) {
        a[i] = (uint16_t)(2040 + (i & 1u)); /* mean 2040.5 -> 2041 */
        b[i] = 2060;
        c[i] = 2048;
    }
    CHECK(esc_isense_calibrate(&s, 0, a, 8) == ESC_ISENSE_OK);
    CHECK(esc_isense_save(&s) == ESC_ISENSE_E_ARG); /* not every phase yet */
    CHECK(esc_isense_calibrate(&s, 1, b, 8) == ESC_ISENSE_OK);
    CHECK(esc_isense_calibrate(&s, 2, c, 8) == ESC_ISENSE_OK);
    CHECK(s.offset[0] == 2041 && s.offset[1] == 2060 && s.offset[2] == 2048);

    /* same raw count, different phase offsets: B sees 12 counts less current */
    CHECK(esc_isense_sample(&s, 1, (uint16_t)(2048 + d70)) == ESC_TRIP_NONE);
    CHECK(esc_isense_sample(&s, 0, (uint16_t)(2048 + d70)) == ESC_TRIP_OVERCURRENT);
    CHECK(esc_isense_to_ma(&s, 1, 2060) == 0);

    /* persisted: a new instance on the same NVM gets the same offsets */
    CHECK(esc_isense_save(&s) == ESC_ISENSE_OK);
    CHECK(esc_isense_init(&t, &ESC_ISENSE_CFG_70A, &g_hal) == ESC_ISENSE_OK);
    CHECK(t.calibrated == 0x07u);
    CHECK(memcmp(t.offset, s.offset, sizeof s.offset) == 0);
    CHECK(t.trip == ESC_TRIP_NONE); /* the trip latch is not persisted */
}

static void test_corrupt_record_falls_back_to_nominal(void)
{
    esc_isense_t s, t;
    uint16_t z[4] = {2050, 2050, 2050, 2050};
    unsigned ph, byte;

    for (byte = 0; byte < ESC_ISENSE_RECORD_LEN; byte++) {
        fresh(&s);
        for (ph = 0; ph < ESC_ISENSE_PHASES; ph++) {
            CHECK(esc_isense_calibrate(&s, ph, z, 4) == ESC_ISENSE_OK);
        }
        CHECK(esc_isense_save(&s) == ESC_ISENSE_OK);
        g_fake.nvm[byte] ^= 0x10u; /* flip one bit in each byte in turn */
        CHECK(esc_isense_init(&t, &ESC_ISENSE_CFG_70A, &g_hal) == ESC_ISENSE_E_NVM_BAD);
        CHECK(t.calibrated == 0u);
        CHECK(t.offset[0] == 2048 && t.offset[1] == 2048 && t.offset[2] == 2048);
    }
    g_fake.read_fail = 1;
    CHECK(esc_isense_init(&t, &ESC_ISENSE_CFG_70A, &g_hal) == ESC_ISENSE_E_NVM_IO);
    g_fake.read_fail = 0;
    g_fake.write_fail = 1;
    s.calibrated = 0x07u;
    CHECK(esc_isense_save(&s) == ESC_ISENSE_E_NVM_IO);
}

static void test_calibration_window(void)
{
    esc_isense_t s;
    uint16_t hi[2] = {2048 + 62, 2048 + 62};
    uint16_t over[2] = {2048 + 63, 2048 + 63};
    uint16_t under[2] = {2048 - 63, 2048 - 63};

    fresh(&s);
    CHECK(esc_isense_calibrate(&s, 0, hi, 2) == ESC_ISENSE_OK);
    CHECK(esc_isense_calibrate(&s, 1, over, 2) == ESC_ISENSE_E_WINDOW);
    CHECK(esc_isense_calibrate(&s, 2, under, 2) == ESC_ISENSE_E_WINDOW);
    CHECK(s.offset[1] == 2048 && s.offset[2] == 2048); /* unchanged */
    CHECK(s.calibrated == 0x01u);
    CHECK(esc_isense_calibrate(&s, 0, hi, 0) == ESC_ISENSE_E_ARG);
    CHECK(esc_isense_calibrate(&s, 3, hi, 2) == ESC_ISENSE_E_ARG);
    CHECK(esc_isense_calibrate(&s, 0, NULL, 2) == ESC_ISENSE_E_ARG);
}

static void test_sense_range_fails_safe(void)
{
    esc_isense_t s;
    fresh(&s);
    CHECK(esc_isense_sample(&s, 0, 63) == ESC_TRIP_OVERCURRENT); /* in band, huge reverse I */
    fresh(&s);
    CHECK(esc_isense_sample(&s, 0, 62) == ESC_TRIP_SENSE_RANGE);
    fresh(&s);
    CHECK(esc_isense_sample(&s, 0, 3848) == ESC_TRIP_SENSE_RANGE);
    fresh(&s);
    CHECK(esc_isense_sample(&s, 0, 4095) == ESC_TRIP_SENSE_RANGE);
    CHECK(g_fake.disable_calls == 1);
    fresh(&s);
    CHECK(esc_isense_sample(&s, 3, 2048) == ESC_TRIP_SENSE_RANGE); /* bad phase */
}

static void test_nfault_latches_and_disables(void)
{
    esc_isense_t s;
    fresh(&s);
    CHECK(esc_isense_nfault(&s) == ESC_TRIP_DRV_NFAULT);
    CHECK(g_fake.disable_calls == 1);
    CHECK(esc_isense_sample(&s, 0, 2048 + 869) ==
          (ESC_TRIP_DRV_NFAULT | ESC_TRIP_OVERCURRENT));
    CHECK(g_fake.disable_calls == 2);
    /* nFAULT still low: clearing keeps the latch and disables again */
    CHECK(esc_isense_clear_trip(&s, true) == ESC_ISENSE_E_FAULT_HELD);
    CHECK(s.trip == ESC_TRIP_DRV_NFAULT);
    CHECK(g_fake.disable_calls == 3);
    /* nFAULT released: clear succeeds, and a new trip disables again */
    CHECK(esc_isense_clear_trip(&s, false) == ESC_ISENSE_OK);
    CHECK(s.trip == ESC_TRIP_NONE);
    CHECK(esc_isense_sample(&s, 0, 2048) == ESC_TRIP_NONE);
    CHECK(esc_isense_sample(&s, 0, 2048 + 869) == ESC_TRIP_OVERCURRENT);
    CHECK(g_fake.disable_calls == 4);
}

static void test_config_validation(void)
{
    esc_isense_t s;
    esc_isense_cfg_t c = ESC_ISENSE_CFG_70A;

    CHECK(esc_isense_init(NULL, &c, &g_hal) == ESC_ISENSE_E_ARG);
    c.shunt_uohm = 0;
    CHECK(esc_isense_init(&s, &c, &g_hal) == ESC_ISENSE_E_CFG);
    /* a failed init fails closed: any sample trips and disables */
    g_fake.disable_calls = 0;
    CHECK(esc_isense_sample(&s, 0, 2048) == ESC_TRIP_SENSE_RANGE);
    CHECK(g_fake.disable_calls == 1);
    CHECK(esc_isense_to_ma(&s, 0, 2048 + 869) == 0);
    c = ESC_ISENSE_CFG_70A;
    c.lin_hi_count = 4096; /* not below full scale */
    CHECK(esc_isense_init(&s, &c, &g_hal) == ESC_ISENSE_E_CFG);
    c = ESC_ISENSE_CFG_70A;
    c.limit_ma = UINT32_MAX;
    c.shunt_uohm = UINT32_MAX;
    c.gain = UINT32_MAX; /* product overflows uint64 */
    CHECK(esc_isense_init(&s, &c, &g_hal) == ESC_ISENSE_E_CFG);
}

static void test_hal_is_required(void)
{
    esc_isense_t s;
    const esc_isense_hal_t no_disable = {NULL, fake_read, fake_write, &g_fake};

    CHECK(esc_isense_init(&s, &ESC_ISENSE_CFG_70A, NULL) == ESC_ISENSE_E_ARG);
    CHECK(s.trip == ESC_TRIP_SENSE_RANGE); /* latched at init, before any sample */
    CHECK(esc_isense_sample(&s, 0, 2048) == ESC_TRIP_SENSE_RANGE);
    CHECK(esc_isense_init(&s, &ESC_ISENSE_CFG_70A, &no_disable) == ESC_ISENSE_E_ARG);
    CHECK(esc_isense_sample(&s, 0, 2048) == ESC_TRIP_SENSE_RANGE);
    CHECK(esc_isense_clear_trip(&s, false) == ESC_ISENSE_E_ARG);
    CHECK(s.trip != ESC_TRIP_NONE);
}

static void test_calibration_rejects_each_bad_sample(void)
{
    esc_isense_t s;
    uint16_t rails[4] = {63, 4033, 63, 4033}; /* mean 2048, broken path */
    uint16_t one_bad[4] = {2048, 2048, 2048, 2048 + 63};

    fresh(&s);
    CHECK(esc_isense_calibrate(&s, 0, rails, 4) == ESC_ISENSE_E_WINDOW);
    CHECK(esc_isense_calibrate(&s, 1, one_bad, 4) == ESC_ISENSE_E_WINDOW);
    CHECK(s.calibrated == 0u);
}

static void test_load_rejects_out_of_window_and_blank(void)
{
    esc_isense_t s, t;
    uint16_t z[2] = {2048, 2048};
    const uint16_t bad = 2048 + 63;
    unsigned ph;

    fresh(&s);
    for (ph = 0; ph < ESC_ISENSE_PHASES; ph++) {
        CHECK(esc_isense_calibrate(&s, ph, z, 2) == ESC_ISENSE_OK);
    }
    CHECK(esc_isense_save(&s) == ESC_ISENSE_OK);
    /* consistent offset and complement, but outside the window */
    g_fake.nvm[ESC_ISENSE_REC_HDR_LEN + 0] = (uint8_t)(bad & 0xFFu);
    g_fake.nvm[ESC_ISENSE_REC_HDR_LEN + 1] = (uint8_t)(bad >> 8);
    g_fake.nvm[ESC_ISENSE_REC_HDR_LEN + 2] = (uint8_t)(~bad & 0xFFu);
    g_fake.nvm[ESC_ISENSE_REC_HDR_LEN + 3] = (uint8_t)((uint16_t)~bad >> 8);
    CHECK(esc_isense_init(&t, &ESC_ISENSE_CFG_70A, &g_hal) == ESC_ISENSE_E_NVM_BAD);
    CHECK(t.offset[0] == 2048 && t.calibrated == 0u);
    memset(g_fake.nvm, 0x00, sizeof g_fake.nvm); /* zero-filled storage */
    CHECK(esc_isense_init(&t, &ESC_ISENSE_CFG_70A, &g_hal) == ESC_ISENSE_E_NVM_BLANK);
}

static void test_upper_band_edge_is_in_range(void)
{
    esc_isense_t s;
    fresh(&s);
    /* 3847 is inside the band, about 145 A: overcurrent, not sense range */
    CHECK(esc_isense_sample(&s, 0, 3847) == ESC_TRIP_OVERCURRENT);
}

int main(void)
{
    test_70a_trips_69a_does_not();
    test_exact_threshold_is_inclusive();
    test_count_to_milliamps();
    test_offset_applied_per_phase_and_persisted();
    test_corrupt_record_falls_back_to_nominal();
    test_calibration_window();
    test_sense_range_fails_safe();
    test_nfault_latches_and_disables();
    test_config_validation();
    test_hal_is_required();
    test_calibration_rejects_each_bad_sample();
    test_load_rejects_out_of_window_and_blank();
    test_upper_band_edge_is_in_range();
    printf("%d checks, %d failed\n", g_checks, g_fail);
    return (g_fail == 0 && g_checks > 0) ? 0 : 1;
}
