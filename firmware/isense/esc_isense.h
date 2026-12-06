/*
 * esc_isense.h - phase-current scaling, 70 A limit and per-phase shunt
 * offset calibration for the 70 A ESC builds (plan U7, requirements R1, R2;
 * TODO 8.6, 19.4.h).
 *
 * Portable C11. No RTOS, vendor SDK or floating point. The platform supplies
 * three hooks (esc_isense_hal_t): driver disable, NVM read and NVM write.
 *
 * Sense chain (builds/6s/70A/CAN_485_faraday_faceted/README.md section 1.1):
 *   phase current -> WSLP2512 0.5 mOhm shunt [23] p. 1
 *   -> INA240A1, 20 V/V [22] Table 5-1 p. 3 / section 7.5 p. 5
 *   -> MSPM0G3518-Q1 12-bit ADC, VR+ = VDD [44] section 7.12.1 p. 64.
 *
 * Citations are REFERENCES.md tags. See firmware/README.md for the
 * derivation of every constant and the items still UNVERIFIED.
 */
#ifndef ESC_ISENSE_H
#define ESC_ISENSE_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#define ESC_ISENSE_PHASES 3u

/* Trip causes, latched as a bit set. */
#define ESC_TRIP_NONE 0x00u
#define ESC_TRIP_OVERCURRENT 0x01u /* |I| >= limit on any phase */
#define ESC_TRIP_SENSE_RANGE 0x02u /* ADC count outside the INA240 linear band */
#define ESC_TRIP_DRV_NFAULT 0x04u  /* DRV8353S nFAULT asserted (U1 pin 31, PA27) */

/* Return codes. */
#define ESC_ISENSE_OK 0
#define ESC_ISENSE_E_ARG (-1)       /* bad pointer, phase or sample count */
#define ESC_ISENSE_E_CFG (-2)       /* config invalid or could overflow */
#define ESC_ISENSE_E_WINDOW (-3)    /* calibrated offset outside the window */
#define ESC_ISENSE_E_NVM_IO (-4)    /* NVM hook reported failure */
#define ESC_ISENSE_E_NVM_BLANK (-5) /* no calibration record stored */
#define ESC_ISENSE_E_NVM_BAD (-6)   /* record failed its integrity checks */
#define ESC_ISENSE_E_FAULT_HELD (-7) /* nFAULT still asserted: trip kept */

typedef struct {
    uint32_t vref_uv;        /* ADC VR+ in microvolts (VR+ = VDD = 3V3) */
    uint32_t adc_full_scale; /* codes per VR+: 2^n - 1, 4095 for 12 bits ([39] Eq. 22 p. 979) */
    uint32_t gain;           /* current-sense amplifier gain, V/V */
    uint32_t shunt_uohm;     /* shunt resistance, micro-ohms */
    uint32_t limit_ma;       /* trip when |I| >= this, milliamps */
    uint16_t lin_lo_count;   /* lowest count inside the linear band */
    uint16_t lin_hi_count;   /* highest count inside the linear band */
    uint16_t offset_nominal; /* zero-current count before calibration */
    uint16_t offset_window;  /* calibrated offset shall be nominal +/- this */
} esc_isense_cfg_t;

/* The 70 A build configuration (values and derivation: firmware/README.md). */
extern const esc_isense_cfg_t ESC_ISENSE_CFG_70A;

typedef struct {
    /* Drive DRV_ENABLE (U1 pin 11, PA7) low. Required. Called on every trip
     * event, not only the first, so it shall be idempotent (a pin write). */
    void (*driver_disable)(void *ctx);
    /* Read or write the calibration record; return 0 on success. */
    int (*nvm_read)(void *ctx, uint8_t *buf, size_t len);
    int (*nvm_write)(void *ctx, const uint8_t *buf, size_t len);
    void *ctx;
} esc_isense_hal_t;

typedef struct {
    const esc_isense_cfg_t *cfg; /* NULL after a failed init: fail closed */
    const esc_isense_hal_t *hal;
    uint64_t denom;              /* adc_full_scale * gain * shunt_uohm */
    uint16_t offset[ESC_ISENSE_PHASES];
    uint8_t calibrated; /* bit n: phase n offset is calibrated, not nominal */
    uint8_t trip;    /* latched ESC_TRIP_* bits */
} esc_isense_t;

/* Serialized calibration record: header, then one entry per phase. */
#define ESC_ISENSE_REC_HDR_LEN 6u   /* magic (4), version (1), phases (1) */
#define ESC_ISENSE_REC_PHASE_LEN 4u /* offset (u16 LE), ~offset (u16 LE) */
#define ESC_ISENSE_RECORD_LEN (ESC_ISENSE_REC_HDR_LEN + ESC_ISENSE_REC_PHASE_LEN * ESC_ISENSE_PHASES)

/*
 * Concurrency contract: esc_isense_sample, esc_isense_nfault and
 * esc_isense_clear_trip read-modify-write the trip latch. The platform shall
 * run them at one interrupt priority, or mask the others around each call,
 * so none preempts another.
 */

/*
 * Validate cfg and hal (hal->driver_disable is required), then load the
 * per-phase offsets from NVM. On a blank or corrupt record the offsets fall
 * back to cfg->offset_nominal and calibrated stays 0; the return code says
 * why. On ESC_ISENSE_E_ARG or ESC_ISENSE_E_CFG with s non-NULL, the
 * instance fails closed: trip is latched and every sample reports
 * ESC_TRIP_SENSE_RANGE.
 */
int esc_isense_init(esc_isense_t *s, const esc_isense_cfg_t *cfg,
                    const esc_isense_hal_t *hal);

/* Phase current in milliamps, signed, truncated toward zero. */
int32_t esc_isense_to_ma(const esc_isense_t *s, unsigned phase, uint16_t count);

/*
 * Check one ADC sample. Latches ESC_TRIP_SENSE_RANGE when the count is
 * outside the linear band and ESC_TRIP_OVERCURRENT when |I| >= the limit,
 * and calls hal->driver_disable on the first trip. Returns the latched bits.
 * The comparison is exact integer arithmetic: no rounding at the threshold.
 */
uint8_t esc_isense_sample(esc_isense_t *s, unsigned phase, uint16_t count);

/*
 * Latch ESC_TRIP_DRV_NFAULT and disable the driver. Call it from the nFAULT
 * (PA27) falling-edge handler, and also whenever a read of the PA27 level
 * finds it low (after init and before any re-enable), because an edge
 * handler misses a fault that is already present.
 */
uint8_t esc_isense_nfault(esc_isense_t *s);

/*
 * Clear the trip latch. nfault_asserted is the PA27 level read just before
 * the call (true = low = fault). If it is asserted the latch is kept as
 * ESC_TRIP_DRV_NFAULT, the driver is disabled again, and
 * ESC_ISENSE_E_FAULT_HELD is returned. Re-enabling the driver after
 * ESC_ISENSE_OK is the caller's decision.
 */
int esc_isense_clear_trip(esc_isense_t *s, bool nfault_asserted);

/*
 * Set one phase's offset from n zero-current samples (driver disabled, no
 * phase current). Every sample, and so the rounded mean, shall lie within
 * offset_window of offset_nominal, or the offset is left unchanged and
 * ESC_ISENSE_E_WINDOW is returned. Checking each sample rejects a broken
 * path whose rail-to-rail readings average to mid-scale.
 */
int esc_isense_calibrate(esc_isense_t *s, unsigned phase,
                         const uint16_t *samples, size_t n);

/* Write the current offsets to NVM. Requires every phase calibrated. */
int esc_isense_save(const esc_isense_t *s);

#endif /* ESC_ISENSE_H */
